from __future__ import annotations

from typing import Any, Dict, List

from llm.client import QwenLLMClient
from llm.prompts import build_case_prompt
from parser.validator import validate_case_payload
from schemas import RequirementItem, TestCase


def generate_bva_cases(
    requirement: RequirementItem,
    llm_client: QwenLLMClient,
    coverage_items: List[Dict[str, Any]] | None = None,
) -> List[TestCase]:
    prompt = build_case_prompt(requirement.to_dict(), technique="BVA", min_cases=6,
                               coverage_items=coverage_items)
    llm_result = llm_client.chat_json(prompt)
    payload = llm_result.parsed_json
    rows = validate_case_payload(payload, technique="BVA", min_cases=6)

    cases: List[TestCase] = []
    for idx, item in enumerate(rows, start=1):
        cases.append(
            TestCase(
                case_id=f"TC-BVA-{idx:02d}",
                req_id=requirement.req_id,
                technique="BVA",
                name=item["name"],
                method=item["method"],
                endpoint_template=item["endpoint_template"],
                path_params=item["request"].get("path_params", {}),
                query_params=item["request"].get("query_params", {}),
                body=item["request"].get("body", {}),
                headers=item["request"].get("headers", {}),
                tags=item.get("tags", []),
                llm_trace_id=f"{llm_result.trace_id}:BVA:{idx}",
            )
        )
    return cases

