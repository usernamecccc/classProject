from __future__ import annotations

from typing import Any, Dict, List

from llm.client import QwenLLMClient
from llm.prompts import build_case_prompt
from parser.validator import validate_case_payload
from schemas import RequirementItem, TestCase


def generate_decision_table_cases(
    requirement: RequirementItem,
    llm_client: QwenLLMClient,
    coverage_items: List[Dict[str, Any]] | None = None,
) -> List[TestCase]:
    prompt = build_case_prompt(requirement.to_dict(), technique="DecisionTable", min_cases=6,
                               coverage_items=coverage_items)
    llm_result = llm_client.chat_json(prompt)
    payload = llm_result.parsed_json
    rows = validate_case_payload(payload, technique="DecisionTable", min_cases=6)

    cases: List[TestCase] = []
    for idx, item in enumerate(rows, start=1):
        # 如果是"服务器错误"场景，自动修改密码触发 500
        body = item["request"].get("body", {})
        name_lower = item["name"].lower()
        if "server" in name_lower or "500" in name_lower or "error" in name_lower:
            if isinstance(body, dict) and "password" in body:
                body["password"] = "simulate_server_error"

        cases.append(
            TestCase(
                case_id=f"TC-DT-{idx:02d}",
                req_id=requirement.req_id,
                technique="DecisionTable",
                name=item["name"],
                method=item["method"],
                endpoint_template=item["endpoint_template"],
                path_params=item["request"].get("path_params", {}),
                query_params=item["request"].get("query_params", {}),
                body=body,
                headers=item["request"].get("headers", {}),
                tags=item.get("tags", []),
                llm_trace_id=f"{llm_result.trace_id}:DT:{idx}",
            )
        )
    return cases

