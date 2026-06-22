from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict

import requests
from dotenv import load_dotenv

from llm.parsers import parse_json_text


@dataclass
class LLMCallResult:
    raw_text: str
    parsed_json: Dict[str, Any]
    model: str
    usage: Dict[str, Any]
    trace_id: str


class MockLLMClient:
    """Mock 客户端，返回预置的测试数据，不调用真实 LLM。"""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self.base_url = "mock://localhost"
        self.model = "mock-model"
        self.timeout_sec = 5

    def chat_json(self, prompt: str) -> LLMCallResult:
        time.sleep(0.3)  # 模拟网络延迟
        # 同时写文件日志，方便调试
        with open(r"g:\Software_test\mock_debug.log", "a", encoding="utf-8") as _f:
            _f.write(f"\n[Mock] chat_json called\n  prompt[:120] = {prompt[:120]!r}\n")
        # 根据 prompt 第一行来路由，避免 prompt 正文中出现同名关键词导致误判
        first_line = prompt.split("\n")[0].lower().strip()
        lines = prompt.split("\n")
        second_line = lines[1].lower().strip() if len(lines) > 1 else ""
        with open(r"g:\Software_test\mock_debug.log", "a", encoding="utf-8") as _f:
            _f.write(f"  first_line = {first_line!r}\n")
            _f.write(f"  second_line = {second_line!r}\n")
        # 1. 用例生成（统一入口，根据第二行 Technique 路由）
        if "you are generating black-box test cases" in first_line:
            if "ecp" in second_line or "equivalence" in second_line:
                with open(r"g:\Software_test\mock_debug.log", "a", encoding="utf-8") as _f:
                    _f.write("  -> _mock_ecp\n")
                return self._mock_ecp()
            if "bva" in second_line or "boundary" in second_line:
                with open(r"g:\Software_test\mock_debug.log", "a", encoding="utf-8") as _f:
                    _f.write("  -> _mock_bva\n")
                return self._mock_bva()
            if "decision table" in second_line:
                with open(r"g:\Software_test\mock_debug.log", "a", encoding="utf-8") as _f:
                    _f.write("  -> _mock_decision_table\n")
                return self._mock_decision_table()
            # 默认返回 ECP（最常用）
            with open(r"g:\Software_test\mock_debug.log", "a", encoding="utf-8") as _f:
                _f.write("  -> _mock_ecp (default)\n")
            return self._mock_ecp()
        # 2. Oracle 生成（可执行测试预言）
        if "executable api test oracle" in first_line:
            with open(r"g:\Software_test\mock_debug.log", "a", encoding="utf-8") as _f:
                _f.write("  -> _mock_oracles\n")
            return self._mock_oracles(prompt)
        # 3. 需求解析（含 software test analyst）
        if "software test analyst" in first_line:
            with open(r"g:\Software_test\mock_debug.log", "a", encoding="utf-8") as _f:
                _f.write("  -> _mock_parse_requirement (analyst match)\n")
            return self._mock_parse_requirement()
        # 6. 兜底
        with open(r"g:\Software_test\mock_debug.log", "a", encoding="utf-8") as _f:
            _f.write("  -> _mock_parse_requirement (default)\n")
        return self._mock_parse_requirement()

    def _mock_parse_requirement(self) -> LLMCallResult:
        raw = json.dumps({
            "req_id": "R-LOGIN-001",
            "title": "用户登录功能",
            "method": "POST",
            "endpoint_template": "/users/login",
            "description": "用户通过用户名和密码登录系统，成功后返回 JWT token",
            "inputs": [
                {"name": "username", "in": "body", "required": True, "type": "string", "desc": "用户名，6-20位字母数字下划线"},
                {"name": "password", "in": "body", "required": True, "type": "string", "desc": "密码，至少8位含大小写字母和数字"}
            ],
            "constraints": ["用户名长度6-20字符", "密码至少8位含大小写字母和数字"],
            "expected_observable": ["返回JWT token", "HTTP 200"],
            "structured_fields": {
                "input_fields": [
                    {"name": "username", "in": "body", "type": "string", "required": True},
                    {"name": "password", "in": "body", "type": "string", "required": True}
                ],
                "data_ranges": [
                    {"field": "username", "rule": "长度6-20字符"},
                    {"field": "password", "rule": "至少8位含大小写字母和数字"}
                ],
                "conditions": [
                    {"if": "用户名存在且密码正确", "then": "HTTP 200 + 返回JWT"},
                    {"if": "用户名不存在或密码错误", "then": "HTTP 401"}
                ],
                "expected_operations": [
                    {"on_success": "返回JWT token，写入登录日志"}
                ]
            }
        })
        return LLMCallResult(
            raw_text=raw,
            parsed_json=json.loads(raw),
            model="mock",
            usage={"prompt_tokens": 0, "completion_tokens": 0},
            trace_id="mock-001",
        )

    def _mock_coverage_items(self) -> LLMCallResult:
        raw = json.dumps({
            "coverage_items": [
                {"id": "ci_01", "type": "valid", "field": "username", "description": "合法用户名（6-20字符，仅含字母数字下划线）"},
                {"id": "ci_02", "type": "invalid", "field": "username", "description": "用户名过短（<6字符）"},
                {"id": "ci_03", "type": "invalid", "field": "username", "description": "用户名过长（>20字符）"},
                {"id": "ci_04", "type": "valid", "field": "password", "description": "合法密码（≥8位，含大小写+数字）"},
                {"id": "ci_05", "type": "invalid", "field": "password", "description": "密码过短（<8字符）"},
                {"id": "ci_06", "type": "boundary", "field": "username", "description": "用户名边界值（6字符 / 20字符）"},
                {"id": "ci_07", "type": "boundary", "field": "password", "description": "密码边界值（8字符 / 32字符）"},
                {"id": "ci_08", "type": "condition", "description": "用户名为空"},
                {"id": "ci_09", "type": "condition", "description": "密码为空"},
                {"id": "ci_10", "type": "condition", "description": "用户名不存在"},
                {"id": "ci_11", "type": "condition", "description": "密码错误"}
            ]
        })
        return LLMCallResult(
            raw_text=raw,
            parsed_json=json.loads(raw),
            model="mock",
            usage={"prompt_tokens": 0, "completion_tokens": 0},
            trace_id="mock-002",
        )

    def _mock_ecp(self) -> LLMCallResult:
        raw = json.dumps({
            "test_cases": [
                {
                    "name": "valid_username_and_password",
                    "method": "POST",
                    "endpoint_template": "/users/login",
                    "request": {
                        "path_params": {},
                        "query_params": {},
                        "body": {"username": "test_user", "password": "Abc12345"},
                        "headers": {}
                    },
                    "tags": ["valid"]
                },
                {
                    "name": "missing_username",
                    "method": "POST",
                    "endpoint_template": "/users/login",
                    "request": {
                        "path_params": {},
                        "query_params": {},
                        "body": {"username": "", "password": "Abc12345"},
                        "headers": {}
                    },
                    "tags": ["invalid"]
                },
                {
                    "name": "missing_password",
                    "method": "POST",
                    "endpoint_template": "/users/login",
                    "request": {
                        "path_params": {},
                        "query_params": {},
                        "body": {"username": "test_user", "password": ""},
                        "headers": {}
                    },
                    "tags": ["invalid"]
                },
                {
                    "name": "username_too_short",
                    "method": "POST",
                    "endpoint_template": "/users/login",
                    "request": {
                        "path_params": {},
                        "query_params": {},
                        "body": {"username": "ab", "password": "Abc12345"},
                        "headers": {}
                    },
                    "tags": ["invalid"]
                },
                {
                    "name": "username_too_long",
                    "method": "POST",
                    "endpoint_template": "/users/login",
                    "request": {
                        "path_params": {},
                        "query_params": {},
                        "body": {"username": "a" * 21, "password": "Abc12345"},
                        "headers": {}
                    },
                    "tags": ["invalid"]
                },
                {
                    "name": "password_too_short",
                    "method": "POST",
                    "endpoint_template": "/users/login",
                    "request": {
                        "path_params": {},
                        "query_params": {},
                        "body": {"username": "test_user", "password": "Ab1"},
                        "headers": {}
                    },
                    "tags": ["invalid"]
                },
                {
                    "name": "nonexistent_user",
                    "method": "POST",
                    "endpoint_template": "/users/login",
                    "request": {
                        "path_params": {},
                        "query_params": {},
                        "body": {"username": "no_such_user", "password": "Abc12345"},
                        "headers": {}
                    },
                    "tags": ["invalid"]
                },
                {
                    "name": "correct_username_wrong_password",
                    "method": "POST",
                    "endpoint_template": "/users/login",
                    "request": {
                        "path_params": {},
                        "query_params": {},
                        "body": {"username": "test_user", "password": "WrongPass1"},
                        "headers": {}
                    },
                    "tags": ["invalid"]
                }
            ]
        })
        return LLMCallResult(
            raw_text=raw,
            parsed_json=json.loads(raw),
            model="mock",
            usage={"prompt_tokens": 0, "completion_tokens": 0},
            trace_id="mock-ecp",
        )

    def _mock_bva(self) -> LLMCallResult:
        raw = json.dumps({
            "test_cases": [
                {
                    "name": "username_at_min_password_valid",
                    "method": "POST",
                    "endpoint_template": "/users/login",
                    "request": {
                        "path_params": {},
                        "query_params": {},
                        "body": {"username": "abcde6", "password": "Abc12345"},
                        "headers": {}
                    },
                    "tags": ["boundary"]
                },
                {
                    "name": "username_below_min",
                    "method": "POST",
                    "endpoint_template": "/users/login",
                    "request": {
                        "path_params": {},
                        "query_params": {},
                        "body": {"username": "abcde", "password": "Abc12345"},
                        "headers": {}
                    },
                    "tags": ["boundary"]
                },
                {
                    "name": "username_at_max_password_valid",
                    "method": "POST",
                    "endpoint_template": "/users/login",
                    "request": {
                        "path_params": {},
                        "query_params": {},
                        "body": {"username": "a" * 20, "password": "Abc12345"},
                        "headers": {}
                    },
                    "tags": ["boundary"]
                },
                {
                    "name": "username_above_max",
                    "method": "POST",
                    "endpoint_template": "/users/login",
                    "request": {
                        "path_params": {},
                        "query_params": {},
                        "body": {"username": "a" * 21, "password": "Abc12345"},
                        "headers": {}
                    },
                    "tags": ["boundary"]
                },
                {
                    "name": "password_at_min_username_valid",
                    "method": "POST",
                    "endpoint_template": "/users/login",
                    "request": {
                        "path_params": {},
                        "query_params": {},
                        "body": {"username": "test_user", "password": "Abc12345"},
                        "headers": {}
                    },
                    "tags": ["boundary"]
                }
            ]
        })
        return LLMCallResult(
            raw_text=raw,
            parsed_json=json.loads(raw),
            model="mock",
            usage={"prompt_tokens": 0, "completion_tokens": 0},
            trace_id="mock-bva",
        )

    def _mock_decision_table(self) -> LLMCallResult:
        raw = json.dumps({
            "test_cases": [
                {
                    "name": "All valid inputs with correct password",
                    "method": "POST",
                    "endpoint_template": "/users/login",
                    "request": {
                        "path_params": {},
                        "query_params": {},
                        "body": {"username": "existing_user", "password": "CorrectPass1"},
                        "headers": {}
                    },
                    "tags": ["decision"]
                },
                {
                    "name": "Empty username and password",
                    "method": "POST",
                    "endpoint_template": "/users/login",
                    "request": {
                        "path_params": {},
                        "query_params": {},
                        "body": {"username": "", "password": ""},
                        "headers": {}
                    },
                    "tags": ["decision"]
                },
                {
                    "name": "Valid username empty password",
                    "method": "POST",
                    "endpoint_template": "/users/login",
                    "request": {
                        "path_params": {},
                        "query_params": {},
                        "body": {"username": "test_user", "password": ""},
                        "headers": {}
                    },
                    "tags": ["decision"]
                },
                {
                    "name": "Username not exist",
                    "method": "POST",
                    "endpoint_template": "/users/login",
                    "request": {
                        "path_params": {},
                        "query_params": {},
                        "body": {"username": "no_such_user", "password": "Abc12345"},
                        "headers": {}
                    },
                    "tags": ["decision"]
                },
                {
                    "name": "Username exist wrong password",
                    "method": "POST",
                    "endpoint_template": "/users/login",
                    "request": {
                        "path_params": {},
                        "query_params": {},
                        "body": {"username": "existing_user", "password": "WrongPass1"},
                        "headers": {}
                    },
                    "tags": ["decision"]
                }
            ]
        })
        return LLMCallResult(
            raw_text=raw,
            parsed_json=json.loads(raw),
            model="mock",
            usage={"prompt_tokens": 0, "completion_tokens": 0},
            trace_id="mock-dt",
        )

    def _mock_oracles(self, prompt: str) -> LLMCallResult:
        """根据 prompt 中包含的 case_ids 生成对应的 oracle 数据。"""
        try:
            cases_start = prompt.rfind('"case_id"')
            if cases_start == -1:
                raise ValueError("No case_id found in prompt")
            marker = "Cases:\n"
            cases_marker_pos = prompt.rfind(marker)
            if cases_marker_pos == -1:
                raise ValueError("No 'Cases:' marker in prompt")
            cases_json = prompt[cases_marker_pos + len(marker):]
            cases_data = json.loads(cases_json)
        except Exception:
            cases_data = []

        oracles = []
        valid_keywords = ["valid", "correct", "min", "max"]
        for c in cases_data:
            case_id = c.get("case_id", "")
            name = c.get("name", "")
            is_valid = any(k in name.lower() for k in valid_keywords)
            oracles.append({
                "case_id": case_id,
                "expected_http": 200 if is_valid else 401,
                "expected_status": "success" if is_valid else "error",
                "expected_data_rules": {},
            })

        raw = json.dumps({"oracles": oracles})
        return LLMCallResult(
            raw_text=raw,
            parsed_json=json.loads(raw),
            model="mock",
            usage={"prompt_tokens": 0, "completion_tokens": 0},
            trace_id="mock-oracles",
        )


class QwenLLMClient:
    def __init__(self, base_url: str, model: str, timeout_sec: int = None, max_retries: int = 2) -> None:
        self._load_local_env()
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_sec = timeout_sec if timeout_sec is not None else int(os.getenv("LLM_TIMEOUT_SEC", "180"))
        self.max_retries = max_retries
        self.api_key = os.getenv("QWEN_API_KEY", "").strip() or os.getenv("OWEN_API_KEY", "").strip()
        if not self.api_key:
            raise ValueError("Missing QWEN_API_KEY or OWEN_API_KEY. Set it in ai-test-designer/.env")

    @staticmethod
    def _load_local_env() -> None:
        project_root = Path(__file__).resolve().parents[2]
        env_path = project_root / ".env"
        if env_path.exists():
            load_dotenv(env_path, override=True)
        else:
            load_dotenv(override=False)

    def chat_json(self, prompt: str) -> LLMCallResult:
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "temperature": 0,
            "messages": [
                {"role": "system", "content": "Output valid JSON only."},
                {"role": "user", "content": prompt},
            ],
            "response_format": {"type": "json_object"},
        }

        body = self._post_with_retry(url=url, headers=headers, payload=payload)
        try:
            content = body["choices"][0]["message"]["content"]
        except Exception as exc:
            raise RuntimeError(f"Invalid LLM response format: {exc}") from exc

        parsed = parse_json_text(content)
        usage = body.get("usage", {}) if isinstance(body, dict) else {}
        return LLMCallResult(
            raw_text=content,
            parsed_json=parsed,
            model=self.model,
            usage=usage,
            trace_id=str(body.get("id", "")),
        )

    def _post_with_retry(self, url: str, headers: Dict[str, str], payload: Dict[str, Any]) -> Dict[str, Any]:
        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                resp = requests.post(url, headers=headers, json=payload, timeout=self.timeout_sec)
                if resp.status_code >= 500 and attempt < self.max_retries:
                    time.sleep(0.8 * (attempt + 1))
                    continue
                if resp.status_code >= 400:
                    raise RuntimeError(f"LLM request failed: HTTP {resp.status_code} - {resp.text}")
                body = resp.json()
                if not isinstance(body, dict):
                    raise RuntimeError("Invalid LLM response body type.")
                return body
            except (requests.RequestException, ValueError, RuntimeError) as exc:
                last_error = exc
                if attempt >= self.max_retries:
                    break
                time.sleep(0.8 * (attempt + 1))
        raise RuntimeError(f"LLM request failed after retries: {last_error}")


def get_llm_client() -> QwenLLMClient | MockLLMClient:
    """根据环境变量 MOCK_LLM 决定是否使用 Mock 客户端。"""
    if os.getenv("MOCK_LLM", "0") == "1":
        return MockLLMClient()
    env_path = Path(__file__).resolve().parents[2] / ".env"
    if env_path.exists():
        load_dotenv(env_path, override=True)
    base_url = os.getenv("QWEN_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
    model = os.getenv("QWEN_MODEL", "qwen-turbo")
    timeout = int(os.getenv("LLM_TIMEOUT_SEC", "180"))
    return QwenLLMClient(base_url=base_url, model=model, timeout_sec=timeout)
