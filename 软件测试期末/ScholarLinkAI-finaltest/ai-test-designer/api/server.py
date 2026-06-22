from __future__ import annotations

import json
import os
import re
import sys
import traceback
from datetime import datetime
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

# FR 3.0 交互模块
from interaction.interaction_store import (
    add_case,
    add_coverage_item,
    confirm_session,
    create_session,
    delete_case,
    delete_coverage_item,
    get_session,
    session_to_dict,
    set_cases,
    set_coverage_items,
    update_case,
    update_coverage_item,
    update_requirement,
)
from interaction.coverage_extractor import extract_coverage_items
from parser.requirement_parser import parse_requirement
from design.ecp import generate_ecp_cases
from design.bva import generate_bva_cases
from design.decision_table import generate_decision_table_cases
from oracle.oracle_generator import apply_reco_search_oracles
from execution.api_runner import run_cases
from export.exporter import export_artifacts
from risk.risk_engine import assess_requirement_risk
from llm.client import get_llm_client
import os, sys

from whitebox.whitebox_runner import run_whitebox


app = Flask(__name__, static_folder=str(ROOT_DIR / "web"))


# ---------------------------------------------------------------------------
# 测试数据后处理：替换占位符用户名为真实用户名
# ---------------------------------------------------------------------------

def _fix_case_test_data(cases, requirement):
    """
    后处理 LLM 生成的测试用例，将占位符用户名/密码替换为后端实际存在的。
    优先从环境变量读取 TEST_USERNAME / TEST_PASSWORD，否则尝试常见测试账号。
    """
    import requests as _req
    import sys as _sys

    _dbg = open(r"g:\Software_test\debug_fix.txt", "a", encoding="utf-8")
    print(f"\n[FIX] called, {len(cases)} cases", file=_dbg)
    if cases:
        c0 = cases[0]
        print(f"[FIX] first case type={type(c0)}, has_body={hasattr(c0,'body') if not isinstance(c0,dict) else 'dict'}", file=_dbg)
        if isinstance(c0, dict):
            print(f"[FIX] first case keys={list(c0.keys())}", file=_dbg)
        elif hasattr(c0, 'body'):
            print(f"[FIX] first case body={c0.body}", file=_dbg)

    base_url = os.getenv("BACKEND_BASE_URL", "http://127.0.0.1:3001")
    print(f"[DEBUG] _fix_case_test_data called, {len(cases)} cases", file=_sys.stderr)
    print(f"[FIX] BACKEND_BASE_URL={base_url}", file=_dbg)
    test_username = os.getenv("TEST_USERNAME", "")
    test_password = os.getenv("TEST_PASSWORD", "")
    print(f"[FIX] TEST_USERNAME={test_username!r}", file=_dbg)
    print(f"[FIX] TEST_PASSWORD={test_password!r}", file=_dbg)

    # 1. 获取有效测试账号
    test_username = os.getenv("TEST_USERNAME", "")
    test_password = os.getenv("TEST_PASSWORD", "")

    if not test_username:
        # 尝试登录常见测试账号，找到第一个能登录的
        candidates = [
            ("test_user", "Abc12345"),
            ("admin", "admin"),
            ("user", "user"),
            ("test", "test"),
        ]
        for uname, pwd in candidates:
            try:
                resp = _req.post(
                    f"{base_url}/users/login",
                    json={"username": uname, "password": pwd},
                    timeout=3,
                )
                print(f"[DEBUG] Trying {uname}:{resp.status_code}", file=_sys.stderr)
                if resp.status_code == 200:
                    test_username = uname
                    test_password = pwd
                    break
            except Exception as e:
                print(f"[DEBUG] Error trying {uname}: {e}", file=_sys.stderr)
                continue

    if not test_username:
        print("[DEBUG] No valid test user found, skipping replacement", file=_sys.stderr)
        return cases

    print(f"[DEBUG] Using test_user={test_username}, pwd={test_password}", file=_sys.stderr)

    # 2. 占位符关键词列表（大小写不敏感匹配）
    valid_user_patterns = [
        "valid_user", "existing_user", "correct_username",
        "testuser", "existinguser", "validuser",
    ]
    valid_pass_patterns = [
        "correct_password", "valid_password", "correctpassword",
        "validpassword", "testpass",
    ]

    replaced = 0
    for case in cases:
        body = case.body if hasattr(case, "body") else case.get("body", {})
        if not body:
            continue
        uname = body.get("username", "")
        pwd = body.get("password", "")

        uname_lower = uname.lower().strip()
        pwd_lower = pwd.lower().strip()

        # 替换用户名为有效用户名
        if any(p in uname_lower for p in valid_user_patterns):
            print(f"[DEBUG] Replacing username: {uname!r} -> {test_username!r}", file=_sys.stderr)
            body["username"] = test_username
            replaced += 1
        # 替换密码为有效密码
        if any(p in pwd_lower for p in valid_pass_patterns):
            print(f"[DEBUG] Replacing password: {pwd!r} -> {test_password!r}", file=_sys.stderr)
            body["password"] = test_password
            replaced += 1

        # 更新 case 对象
        if hasattr(case, "body"):
            case.body = body
        elif isinstance(case, dict):
            case["body"] = body

    print(f"[DEBUG] Replaced {replaced} fields in {len(cases)} cases", file=_sys.stderr)
    return cases


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_llm_client(form=None):
    """获取 LLM 客户端，支持从 form 覆盖参数。"""
    src = form or request.form
    if os.getenv("MOCK_LLM", "0") == "1" or (os.getenv("DASHSCOPE_API_KEY", "") == "" and os.getenv("QWEN_API_KEY", "") == ""):
        from llm.client import MockLLMClient
        return MockLLMClient()
    base_url = src.get("llm_base_url", os.getenv("QWEN_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"))
    model = src.get("llm_model", os.getenv("QWEN_MODEL", "qwen-turbo"))
    timeout = int(src.get("llm_timeout", os.getenv("LLM_TIMEOUT_SEC", "180")))
    from llm.client import QwenLLMClient
    return QwenLLMClient(base_url=base_url, model=model, timeout_sec=timeout)


def _default_output_dir():
    return str(ROOT_DIR / "data" / "outputs")


def _build_input_chunks():
    """从 request 构建 chunks（与 list_package_items_as_chunks 输出格式一致）。"""
    source_type = request.form.get("source_type", "").strip().lower()
    uploaded_by = request.form.get("uploaded_by", "user")
    if source_type == "csv":
        file = request.files.get("file")
        if not file:
            raise ValueError("file is required for csv input")
        content = file.read().decode("utf-8")
        source_name = file.filename or "upload.csv"
    elif source_type == "text":
        # 优先读表单中的 manual_text（前端直接粘贴文本）
        content = request.form.get("manual_text", "")
        if content.strip():
            source_name = "manual_input.txt"
        else:
            # 如果没有 manual_text，再尝试读上传的文件
            file = request.files.get("file")
            if not file:
                raise ValueError("file is required for text input when manual_text is empty")
            content = file.read().decode("utf-8")
            source_name = file.filename or "upload.txt"
    else:
        content = request.form.get("manual_text", "")
        source_name = "manual_input.txt"
    return [{"content": content, "source": source_name, "uploaded_by": uploaded_by}]


# ---------------------------------------------------------------------------
# Static / health
# ---------------------------------------------------------------------------

@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.get("/api/debug/env")
def debug_env():
    import os
    return jsonify({
        "mock_llm": os.getenv("MOCK_LLM", "0"),
        "dashscope_key": "SET" if os.getenv("DASHSCOPE_API_KEY") else "NOT SET",
        "server_pid": os.getpid(),
    })


@app.get("/app.js")
def app_js():
    return send_from_directory(app.static_folder, "app.js")


@app.get("/styles.css")
def styles_css():
    return send_from_directory(app.static_folder, "styles.css")


@app.get("/fr3.html")
def fr3_page():
    return send_from_directory(app.static_folder, "fr3.html")


@app.get("/fr4.html")
def fr4_page():
    return send_from_directory(app.static_folder, "fr4.html")


@app.get("/fr6.html")
def fr6_page():
    return send_from_directory(app.static_folder, "fr6.html")


# ---------------------------------------------------------------------------
# FR 3.0 交互式路由
# ---------------------------------------------------------------------------

@app.post("/api/fr3/session/init")
def fr3_init_session():
    try:
        chunks = _build_input_chunks()
        if not chunks or not chunks[0]["content"].strip():
            return jsonify({"ok": False, "error": "No requirement content found"}), 400

        llm_client = _get_llm_client()
        requirement = parse_requirement(chunks[0]["content"], llm_client=llm_client)

        sid = create_session(requirement)
        items = extract_coverage_items(requirement)
        set_coverage_items(sid, items)

        return jsonify({
            "ok": True,
            "session_id": sid,
            "requirement": requirement.to_dict(),
            "coverage_items": items,
        })
    except Exception as exc:
        tb = traceback.format_exc()
        app.logger.error("fr3_init_session error:\n%s", tb)
        return jsonify({"ok": False, "error": str(exc), "detail": tb.splitlines()[-3:]}), 400



# Step 2b: 更新需求字段（如 endpoint_template / method）
# 用 POST 而非 PATCH，避免 Flask 方法兼容性问题
@app.post("/api/fr3/session/<session_id>/requirement/update")
def fr3_update_requirement(session_id):
    try:
        patch = request.get_json(force=True)
        req = update_requirement(session_id, patch)
        return jsonify({"ok": True, "requirement": req.to_dict()})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


# Step 2: 覆盖项 CRUD

@app.get("/api/fr3/session/<session_id>/coverage")
def fr3_get_coverage(session_id):
    try:
        sess = get_session(session_id)
        return jsonify({"ok": True, "coverage_items": sess.coverage_items})
    except KeyError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 404


@app.post("/api/fr3/session/<session_id>/coverage")
def fr3_add_coverage(session_id):
    try:
        data = request.get_json(force=True)
        item = add_coverage_item(session_id, data)
        return jsonify({"ok": True, "item": item})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.put("/api/fr3/session/<session_id>/coverage/<item_id>")
def fr3_update_coverage(session_id, item_id):
    try:
        patch = request.get_json(force=True)
        item = update_coverage_item(session_id, item_id, patch)
        return jsonify({"ok": True, "item": item})
    except KeyError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 404


@app.delete("/api/fr3/session/<session_id>/coverage/<item_id>")
def fr3_delete_coverage(session_id, item_id):
    try:
        delete_coverage_item(session_id, item_id)
        return jsonify({"ok": True})
    except KeyError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 404


# Step 3: 生成测试用例

@app.post("/api/fr3/session/<session_id>/generate")
def fr3_generate_cases(session_id):
    try:
        sess = get_session(session_id)
        llm_client = _get_llm_client()

        # 将用户编辑后的覆盖项传给生成函数，确保 prompt 反映最新覆盖项
        coverage_items = sess.coverage_items

        cases = []
        cases.extend(generate_ecp_cases(sess.requirement, llm_client, coverage_items=coverage_items))
        cases.extend(generate_bva_cases(sess.requirement, llm_client, coverage_items=coverage_items))
        cases.extend(generate_decision_table_cases(sess.requirement, llm_client, coverage_items=coverage_items))

        # 后处理：替换占位符用户名为真实用户名（内联，避免函数调用问题）
        _TEST_USER = os.getenv("TEST_USERNAME", "test_user@example.com")
        _TEST_PASS = os.getenv("TEST_PASSWORD", "Abc12345")
        _VALID_U = ["valid_user","existing_user","correct_username","testuser","validuser","valid_username","valid_email","testemail"]
        _VALID_P = ["correct_password","valid_password","correctpassword","validpassword","testpass"]
        for _c in cases:
            _body = _c.body if hasattr(_c, "body") else (_c.get("body", {}) if isinstance(_c, dict) else {})
            if not _body: continue
            _u = str(_body.get("username","")).lower().strip() or str(_body.get("email","")).lower().strip()
            _p = str(_body.get("password","")).lower().strip()
            if any(v in _u for v in _VALID_U):
                if "username" in _body:
                    _body["username"] = _TEST_USER
                elif "email" in _body:
                    _body["email"] = _TEST_USER
            if any(v in _p for v in _VALID_P):
                _body["password"] = _TEST_PASS
            if hasattr(_c, "body"):
                _c.body = _body
            elif isinstance(_c, dict):
                _c["body"] = _body

        # 回填 endpoint_template 到每个用例的 path，确保执行时能正确发请求
        _ep = sess.requirement.endpoint_template or ""
        for _c in cases:
            if hasattr(_c, "path"):
                _c.path = _ep
            elif isinstance(_c, dict):
                _c["path"] = _ep

        # merge=True：保留用户手动用例，只替换 LLM 生成用例
        set_cases(session_id, cases, merge=True)
        # 取合并后的完整列表返回给前端
        updated = get_session(session_id)

        return jsonify({
            "ok": True,
            "total_cases": len(updated.cases),
            "cases": updated.cases,
        })
    except KeyError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 404
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


# Step 4: 用例 CRUD

@app.get("/api/fr3/session/<session_id>/cases")
def fr3_get_cases(session_id):
    try:
        sess = get_session(session_id)
        return jsonify({"ok": True, "cases": sess.cases})
    except KeyError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 404


@app.post("/api/fr3/session/<session_id>/cases")
def fr3_add_case(session_id):
    try:
        data = request.get_json(force=True)
        case = add_case(session_id, data)
        return jsonify({"ok": True, "case": case})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.put("/api/fr3/session/<session_id>/cases/<case_id>")
def fr3_update_case(session_id, case_id):
    try:
        patch = request.get_json(force=True)
        case = update_case(session_id, case_id, patch)
        return jsonify({"ok": True, "case": case})
    except KeyError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 404


@app.delete("/api/fr3/session/<session_id>/cases/<case_id>")
def fr3_delete_case(session_id, case_id):
    try:
        delete_case(session_id, case_id)
        return jsonify({"ok": True})
    except KeyError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 404


# Step 5: 确认提交 → 执行 → 导出

@app.post("/api/fr3/session/<session_id>/confirm")
def fr3_confirm(session_id):
    try:
        sess = confirm_session(session_id)
        llm_client = _get_llm_client()
        base_url = request.form.get("base_url", "http://127.0.0.1:3001")
        output_dir = request.form.get("output_dir", _default_output_dir())

        from schemas import TestCase as TC
        cases = [TC(**{k: v for k, v in c.items() if k in TC.__dataclass_fields__})
                 for c in sess.cases]

        requirement = sess.requirement
        risk = assess_requirement_risk(requirement)

        cases = apply_reco_search_oracles(requirement, cases, llm_client=llm_client)
        results = run_cases(base_url=base_url, endpoint=requirement.endpoint_template, cases=cases)

        req_dir = Path(output_dir) / "requirements" / re.sub(r"[^A-Za-z0-9_.-]", "_", requirement.req_id)
        req_dir.mkdir(parents=True, exist_ok=True)
        export_paths = export_artifacts(
            str(req_dir), requirement, risk, cases, results,
            llm_summary={"model": llm_client.model, "base_url": llm_client.base_url},
        )

        coverage_path = req_dir / "coverage_items.json"
        coverage_path.write_text(
            json.dumps({
                "req_id": requirement.req_id,
                "coverage_items": sess.coverage_items,
                "edit_stats": {
                    "coverage_edit_count": sess.coverage_edit_count,
                    "case_edit_count": sess.case_edit_count,
                },
            }, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        export_paths["coverage_items_json"] = str(coverage_path)

        passed = sum(1 for r in results if r.pass_fail)
        total = len(results)

        return jsonify({
            "ok": True,
            "session_id": session_id,
            "req_id": requirement.req_id,
            "total_cases": len(cases),
            "passed": passed,
            "failed": total - passed,
            "pass_rate": (passed / total) if total else 0.0,
            "exports": export_paths,
            "edit_stats": {
                "coverage_edit_count": sess.coverage_edit_count,
                "case_edit_count": sess.case_edit_count,
            },
        })
    except KeyError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 404
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


# Step 6: 查看会话

@app.get("/api/fr3/session/<session_id>")
def fr3_get_session(session_id):
    try:
        return jsonify({"ok": True, "session": session_to_dict(session_id)})
    except KeyError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 404


# ---------------------------------------------------------------------------
# 调试接口：绕过 session，直接从文件执行确认测试
# 用于 session 过期后重新运行测试

@app.post("/api/confirm-direct")
def confirm_direct():
    try:
        data = request.get_json() or {}
        req_id = data.get("req_id", "R-001")
        base_url = data.get("base_url", "http://127.0.0.1:3001")

        # 从文件加载 requirement 和 cases
        output_dir = _default_output_dir()
        req_dir = Path(output_dir) / "requirements" / re.sub(r"[^A-Za-z0-9_.-]", "_", req_id)
        cases_file = req_dir / "test_cases.json"

        if not cases_file.exists():
            return jsonify({"ok": False, "error": f"文件不存在: {cases_file}"}), 404

        with open(cases_file, "r", encoding="utf-8") as f:
            saved = json.load(f)

        requirement_raw = saved.get("requirement", {})
        from schemas import RequirementItem
        requirement = RequirementItem(**requirement_raw)
        raw_cases = saved.get("test_cases", [])

        from schemas import TestCase as TC
        cases = [TC(**{k: v for k, v in c.items() if k in TC.__dataclass_fields__})
                 for c in raw_cases]

        # 跳过 oracle 生成（已由 LLM 生成并保存在文件中）
        results = run_cases(base_url=base_url, endpoint=requirement.endpoint_template, cases=cases)

        # 重新导出结果
        risk = assess_requirement_risk(requirement)
        export_paths = export_artifacts(
            str(req_dir), requirement, risk, cases, results,
            llm_summary={"source": "file"},
        )

        passed = sum(1 for r in results if r.pass_fail)
        total = len(results)

        return jsonify({
            "ok": True,
            "req_id": req_id,
            "total_cases": total,
            "passed": passed,
            "failed": total - passed,
            "pass_rate": (passed / total) if total else 0.0,
            "exports": export_paths,
        })
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


# ---------------------------------------------------------------------------
# FR 4.0 白盒测试建模 API
# ---------------------------------------------------------------------------

@app.post("/api/fr4/run")
def fr4_run():
    try:
        chunks = _build_input_chunks()
        if not chunks or not chunks[0]["content"].strip():
            return jsonify({"ok": False, "error": "No requirement content found"}), 400

        criterion = request.form.get("criterion", "state_coverage")
        output_dir = request.form.get(
            "output_dir",
            str(ROOT_DIR / "data" / "outputs" / "requirements")
        )
        optimize_flag = request.form.get("optimize", "1") != "0"

        llm_client = _get_llm_client()
        requirement = parse_requirement(chunks[0]["content"], llm_client=llm_client)

        req_dir = Path(output_dir) / re.sub(r"[^A-Za-z0-9_.-]", "_", requirement.req_id)
        req_dir.mkdir(parents=True, exist_ok=True)

        result = run_whitebox(
            requirement=requirement,
            criterion=criterion,
            output_dir=str(req_dir),
            optimize=optimize_flag,
        )

        # 提取 transitions / sequences / model 用于前端（直接从 run_whitebox 结果取，避免二次 fetch）
        model_dict = result.get("_model_dict", {})
        sequences = result.get("sequences", [])  # whitebox_runner 存的是 "sequences"，不是 "_sequences"
        transitions = [
            {"id": t["id"], "from_state": t["from_state"], "to_state": t["to_state"], "event_id": t.get("event_id", "")}
            for t in model_dict.get("transitions", [])
        ]

        return jsonify({
            "ok": True,
            "req_id": requirement.req_id,
            "criterion": criterion,
            "coverage_stats": result.get("coverage_stats", {}),
            "optimization_report": result.get("optimization_report", {}),
            "exports": {k: v for k, v in result.items() if k.startswith("whitebox_") and not k.startswith("_")},
            "transitions": transitions,
            "sequences": sequences,
            "model": model_dict,  # 直接嵌入模型数据，避免前端 fetch 绝对路径
        })
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.get("/api/fr4/criteria")
def fr4_criteria():
    from whitebox.coverage_policy import SUPPORTED_CRITERIA
    return jsonify({
        "ok": True,
        "criteria": [
            {"id": k, "description": _criterion_description(k)}
            for k in SUPPORTED_CRITERIA
        ],
    })


def _criterion_description(criterion):
    return {
        "state_coverage": "全状态覆盖：每个可达状态至少被访问一次",
        "transition_coverage": "全迁移覆盖：每条迁移路径至少触发一次",
        "critical_path": "关键路径覆盖：优先覆盖条件成立（success）分支",
    }.get(criterion, criterion)


# ---------------------------------------------------------------------------
# FR 6.0 输出与导出 API
# ---------------------------------------------------------------------------

@app.get("/api/fr6/artifacts")
def fr6_list_artifacts():
    """列出所有已生成的测试产物（按需求分组）"""
    try:
        output_dir = _default_output_dir()
        req_dir = Path(output_dir) / "requirements"
        
        if not req_dir.exists():
            return jsonify({"ok": True, "artifacts": [], "total_requirements": 0})
        
        artifacts = []
        for req_folder in req_dir.iterdir():
            if not req_folder.is_dir():
                continue
            
            req_id = req_folder.name
            req_data = {
                "req_id": req_id,
                "has_cases": (req_folder / "test_cases.json").exists(),
                "has_suite": (req_folder / "test_suite.json").exists(),
                "has_risk": (req_folder / "risk_report.json").exists(),
                "has_summary": (req_folder / "summary.json").exists(),
                "files": [],
            }
            
            for f in req_folder.iterdir():
                if f.is_file():
                    req_data["files"].append({
                        "name": f.name,
                        "path": str(f),
                        "size": f.stat().st_size,
                        "modified": datetime.fromtimestamp(f.stat().st_mtime).isoformat(),
                    })
            
            artifacts.append(req_data)
        
        return jsonify({
            "ok": True,
            "artifacts": artifacts,
            "total_requirements": len(artifacts),
            "output_dir": output_dir,
        })
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.get("/api/fr6/artifact/<req_id>/<artifact_type>")
def fr6_get_artifact(req_id, artifact_type):
    """获取指定需求的指定类型产物，支持 all 导出所有需求"""
    try:
        output_dir = _default_output_dir()
        req_dir = Path(output_dir) / "requirements"
        
        file_map = {
            "cases": "test_cases.json",
            "suite": "test_suite.json",
            "risk": "risk_report.json",
            "summary": "summary.json",
            "results": "test_results.csv",
            "cases_csv": "test_cases_import.csv",
            "suite_csv": "test_suite_import.csv",
            "risk_csv": "risk_import.csv",
        }
        
        if artifact_type not in file_map:
            return jsonify({"ok": False, "error": f"不支持的产物类型: {artifact_type}"}), 400
        
        file_name = file_map[artifact_type]
        
        if req_id == "all":
            # 导出所有需求的数据
            if not req_dir.exists():
                return jsonify({"ok": False, "error": "没有找到需求数据"}), 404
            
            all_data = []
            for req_folder in req_dir.iterdir():
                if not req_folder.is_dir():
                    continue
                
                file_path = req_folder / file_name
                if file_path.exists():
                    content = file_path.read_text(encoding="utf-8")
                    if file_name.endswith(".json"):
                        all_data.append({
                            "req_id": req_folder.name,
                            "data": json.loads(content)
                        })
                    else:
                        all_data.append({
                            "req_id": req_folder.name,
                            "data": content
                        })
            
            if len(all_data) == 0:
                return jsonify({"ok": False, "error": "没有找到相关数据"}), 404
            
            if file_name.endswith(".json"):
                return jsonify({"ok": True, "data": all_data})
            else:
                # CSV格式，合并所有数据
                csv_content = ""
                for idx, item in enumerate(all_data):
                    if idx == 0:
                        csv_content = item["data"]
                    else:
                        # 跳过后续文件的表头
                        lines = item["data"].split("\n")
                        if len(lines) > 1:
                            csv_content += "\n" + "\n".join(lines[1:])
                return jsonify({"ok": True, "data": csv_content, "format": "csv"})
        
        # 导出单个需求的数据
        req_folder = req_dir / req_id
        if not req_folder.exists():
            return jsonify({"ok": False, "error": f"需求 {req_id} 不存在"}), 404
        
        file_path = req_folder / file_name
        if not file_path.exists():
            return jsonify({"ok": False, "error": f"文件不存在: {file_path.name}"}), 404
        
        content = file_path.read_text(encoding="utf-8")
        
        if file_path.suffix == ".json":
            return jsonify({"ok": True, "data": json.loads(content)})
        else:
            return jsonify({"ok": True, "data": content, "format": "csv"})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.get("/api/fr6/search")
def fr6_search():
    """搜索测试产物，支持按req_id/priority过滤"""
    try:
        req_id_filter = request.args.get("req_id", "").strip()
        priority_filter = request.args.get("priority", "").strip().lower()
        
        output_dir = _default_output_dir()
        req_dir = Path(output_dir) / "requirements"
        
        if not req_dir.exists():
            return jsonify({"ok": True, "results": []})
        
        results = []
        for req_folder in req_dir.iterdir():
            if not req_folder.is_dir():
                continue
            
            req_id = req_folder.name
            
            # 按req_id过滤
            if req_id_filter and req_id_filter not in req_id:
                continue
            
            # 读取风险报告获取priority
            risk_path = req_folder / "risk_report.json"
            risk_data = None
            if risk_path.exists():
                risk_content = json.loads(risk_path.read_text(encoding="utf-8"))
                # 处理嵌套结构 {risk: {...}} 或直接结构 {...}
                risk_data = risk_content.get("risk", risk_content)
            
            # 按priority过滤
            if priority_filter and risk_data:
                if risk_data.get("priority", "").lower() != priority_filter:
                    continue
            
            # 读取测试用例
            cases_path = req_folder / "test_cases.json"
            cases_data = []
            if cases_path.exists():
                cases_data = json.loads(cases_path.read_text(encoding="utf-8")).get("test_cases", [])
            
            # 读取套件
            suite_path = req_folder / "test_suite.json"
            suite_data = None
            if suite_path.exists():
                suite_data = json.loads(suite_path.read_text(encoding="utf-8")).get("suite", {})
            
            results.append({
                "req_id": req_id,
                "risk": risk_data,
                "suite": suite_data,
                "cases_count": len(cases_data),
            })
        
        return jsonify({"ok": True, "results": results})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.get("/api/fr6/batch-summary")
def fr6_get_batch_summary():
    """获取批次汇总信息"""
    try:
        output_dir = _default_output_dir()
        batch_file = Path(output_dir) / "batch_summary.json"
        
        if not batch_file.exists():
            return jsonify({"ok": False, "error": "批次汇总文件不存在"}), 404
        
        content = json.loads(batch_file.read_text(encoding="utf-8"))
        return jsonify({"ok": True, "data": content})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.get("/api/fr6/export-options")
def fr6_get_export_options():
    """获取支持的导出格式选项"""
    return jsonify({
        "ok": True,
        "formats": [
            {"id": "json", "name": "JSON", "description": "系统对接格式"},
            {"id": "csv", "name": "CSV", "description": "Excel导入模板"},
        ],
        "artifact_types": [
            {"id": "cases", "name": "测试用例"},
            {"id": "suite", "name": "测试套件"},
            {"id": "risk", "name": "风险评分"},
        ],
        "priorities": ["high", "medium", "low"],
    })


@app.get("/api/debug/routes")
def debug_routes():
    """调试接口：列出所有注册的路由"""
    routes = []
    for rule in app.url_map.iter_rules():
        routes.append({
            "rule": str(rule),
            "methods": list(rule.methods),
        })
    return jsonify({"ok": True, "routes": routes})


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8765, debug=False)
