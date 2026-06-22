from __future__ import annotations

import os
from typing import List, Tuple

# 跳过系统代理，避免 Windows 代理（Clash）拦截 localhost 请求
os.environ["no_proxy"] = "localhost,127.0.0.1,::1"

import requests

from oracle.oracle_generator import classify_error
from schemas import ExecutionResult, TestCase


def _create_http_session() -> requests.Session:
    session = requests.Session()
    # Some environments export global proxies that can hijack localhost traffic.
    # Explicitly ignore proxy env vars for test target requests.
    session.trust_env = False
    return session


def check_environment_ready(base_url: str, timeout_sec: int = 5) -> Tuple[bool, str]:
    health_url = f"{base_url.rstrip('/')}/health"
    session = _create_http_session()
    try:
        resp = session.get(health_url, timeout=timeout_sec)
        if resp.status_code == 200:
            return True, ""
        return False, f"/health 状态码异常: {resp.status_code}"
    except Exception as exc:
        return False, f"/health 不可达: {exc}"


def _assert_case(case: TestCase, http_code: int, body: object) -> Tuple[bool, str]:
    mismatches: List[str] = []
    if case.expected_http is not None and http_code != case.expected_http:
        mismatches.append(f"http期望={case.expected_http}, 实际={http_code}")

    if not isinstance(body, dict):
        mismatches.append("响应体不是 JSON 对象")
        return False, "; ".join(mismatches)

    status = body.get("status")
    if case.expected_status is not None and status != case.expected_status:
        mismatches.append(f"status期望={case.expected_status}, 实际={status}")

    rules = case.expected_data_rules or {}
    data = body.get("data")

    if rules.get("data_is_none") and data is not None:
        mismatches.append("期望 data=None")

    if rules.get("data_has_results"):
        if not isinstance(data, dict):
            mismatches.append("期望 data 为对象")
        else:
            if not isinstance(data.get("results"), list):
                mismatches.append("期望 data.results 为数组")

    if "data_topk_equals" in rules:
        expect_topk = rules["data_topk_equals"]
        if not isinstance(data, dict) or data.get("topk") != expect_topk:
            got = None if not isinstance(data, dict) else data.get("topk")
            mismatches.append(f"topk期望={expect_topk}, 实际={got}")

    if rules.get("data_query_equals_trimmed_input"):
        expect_query = str(case.query_params.get("query", "")).strip()
        if not isinstance(data, dict) or data.get("query") != expect_query:
            got = None if not isinstance(data, dict) else data.get("query")
            mismatches.append(f"query回显期望={expect_query}, 实际={got}")

    # Generic assertions:
    #   - exists:data.results
    #   - equals:data.topk
    for key, value in rules.items():
        if not isinstance(key, str):
            continue
        if key.startswith("exists:"):
            path = key.split(":", 1)[1]
            exists, _ = _json_path_lookup(body, path)
            if not exists:
                mismatches.append(f"字段不存在: {path}")
        elif key.startswith("equals:"):
            path = key.split(":", 1)[1]
            exists, got = _json_path_lookup(body, path)
            if not exists or got != value:
                mismatches.append(f"字段值不匹配 {path}: 期望={value}, 实际={got}")
        elif key.startswith("contains:"):
            path = key.split(":", 1)[1]
            exists, got = _json_path_lookup(body, path)
            if not exists or value not in str(got):
                mismatches.append(f"字段不包含期望内容 {path}: 期望包含={value}, 实际={got}")

    return len(mismatches) == 0, "; ".join(mismatches)


def run_cases(base_url: str, endpoint: str, cases: List[TestCase], timeout_sec: int = 15) -> List[ExecutionResult]:
    results: List[ExecutionResult] = []
    session = _create_http_session()

    # 每次执行前重置 Mock 后端状态（清空已注册邮箱）
    try:
        reset_url = "http://localhost:3001/reset"
        resp = requests.post(reset_url, timeout=5)
        if resp.status_code == 200:
            print("[api_runner] Mock 后端状态已重置")
        else:
            print(f"[api_runner] Mock 后端重置失败: {resp.status_code}")
    except Exception as e:
        print(f"[api_runner] 无法连接 Mock 后端: {e}")

    for idx, case in enumerate(cases):
        # 优先用用例级 path 覆盖，否则用 endpoint_template 渲染
        if case.path:
            path = case.path
        else:
            path = _render_endpoint(case.endpoint_template or endpoint, case.path_params)
        url = f"{base_url.rstrip('/')}{path}"
        params = dict(case.query_params)
        headers = {"Content-Type": "application/json", **(case.headers or {})}

        # 避免邮箱冲突：为每个用例生成唯一邮箱
        if case.body and "email" in case.body:
            original_email = case.body["email"]
            # 提取邮箱前缀，加上用例索引避免冲突
            prefix = original_email.split("@")[0]
            domain = original_email.split("@")[1]
            case.body["email"] = f"{prefix}_{idx}@{domain}"
        try:
            method = (case.method or "GET").upper()
            if method == "GET":
                resp = session.get(url, params=params, headers=headers, timeout=timeout_sec)
            elif method == "POST":
                resp = session.post(url, params=params, json=case.body, headers=headers, timeout=timeout_sec)
            elif method == "PUT":
                resp = session.put(url, params=params, json=case.body, headers=headers, timeout=timeout_sec)
            elif method == "DELETE":
                resp = session.delete(url, params=params, json=case.body, headers=headers, timeout=timeout_sec)
            else:
                raise ValueError(f"Unsupported method in case {case.case_id}: {method}")
            try:
                body = resp.json()
            except Exception:
                body = resp.text

            passed, reason = _assert_case(case, resp.status_code, body)
            error_cat = "" if passed else classify_error(reason)
            results.append(
                ExecutionResult(
                    case_id=case.case_id,
                    request_url=url,
                    request_params={
                        "method": method,
                        "path_params": case.path_params,
                        "query_params": params,
                        "body": case.body,
                        "headers": case.headers,
                    },
                    actual_http=resp.status_code,
                    actual_body=body,
                    pass_fail=passed,
                    mismatch_reason=reason,
                    error_category=error_cat,
                )
            )
        except Exception as exc:
            results.append(
                ExecutionResult(
                    case_id=case.case_id,
                    request_url=url,
                    request_params={
                        "method": case.method,
                        "path_params": case.path_params,
                        "query_params": params,
                        "body": case.body,
                        "headers": case.headers,
                    },
                    actual_http=0,
                    actual_body={"error": str(exc)},
                    pass_fail=False,
                    mismatch_reason=f"请求异常: {exc}",
                    error_category="request_error",
                )
            )

    return results


def _render_endpoint(template: str, path_params: dict) -> str:
    endpoint = template
    for key, val in (path_params or {}).items():
        endpoint = endpoint.replace(f"{{{key}}}", str(val))
    return endpoint


def _json_path_lookup(payload: object, path: str) -> Tuple[bool, object]:
    if not isinstance(payload, (dict, list)):
        return False, None
    cur: object = payload
    for part in path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
            continue
        if isinstance(cur, list):
            try:
                idx = int(part)
            except Exception:
                return False, None
            if idx < 0 or idx >= len(cur):
                return False, None
            cur = cur[idx]
            continue
        return False, None
    return True, cur

