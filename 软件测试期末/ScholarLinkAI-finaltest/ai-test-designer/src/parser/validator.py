from __future__ import annotations

import re
from typing import Any, Dict, List

from schemas import RequirementItem, TestCase

ALLOWED_METHODS = {"GET", "POST", "PUT", "DELETE"}
ALLOWED_TECHNIQUES = {"ECP", "BVA", "DecisionTable"}


def validate_requirement_payload(payload: Dict[str, Any]) -> None:
    required_fields = ["req_id", "title", "method", "description", "inputs", "constraints", "expected_observable"]
    for key in required_fields:
        if key not in payload:
            raise ValueError(f"Requirement schema invalid: missing field '{key}'")

    if not isinstance(payload["req_id"], str) or not payload["req_id"].strip():
        raise ValueError("Requirement schema invalid: req_id must be non-empty string")
    if not re.match(r"^R-[A-Z0-9-]+$", payload["req_id"].strip()):
        raise ValueError("Requirement schema invalid: req_id must match pattern R-XXX")

    endpoint = payload.get("endpoint_template", payload.get("endpoint"))
    if not isinstance(endpoint, str) or not endpoint.startswith("/"):
        raise ValueError("Requirement schema invalid: endpoint_template (or endpoint) must start with '/'")
    if payload["method"] not in ALLOWED_METHODS:
        raise ValueError(f"Requirement schema invalid: method must be one of {sorted(ALLOWED_METHODS)}")

    inputs = payload["inputs"]
    if not isinstance(inputs, list) or len(inputs) == 0:
        raise ValueError("Requirement schema invalid: inputs must be a non-empty list")
    for i, item in enumerate(inputs):
        if not isinstance(item, dict):
            raise ValueError(f"Requirement schema invalid: inputs[{i}] must be object")
        for key in ["name", "in", "required", "type", "desc"]:
            if key not in item:
                raise ValueError(f"Requirement schema invalid: inputs[{i}] missing '{key}'")

    # 宽容处理：LLM 可能返回字符串而非列表，或列表中含有非字符串
    for key in ["constraints", "expected_observable"]:
        val = payload[key]
        if isinstance(val, str):
            # 如果是字符串，按行分割转为列表
            payload[key] = [v.strip() for v in val.split("\n") if v.strip()] or [val]
            val = payload[key]
        elif isinstance(val, list):
            # 如果列表中有非字符串，尝试转换为字符串
            payload[key] = [str(x) if not isinstance(x, str) else x for x in val]
            val = payload[key]
        else:
            # 其他类型，包装为列表
            payload[key] = [str(val)]
            val = payload[key]
        if not isinstance(val, list) or any(not isinstance(x, str) for x in val):
            raise ValueError(f"Requirement schema invalid: {key} must be list[str]")

    structured_fields = payload.get("structured_fields")
    if structured_fields is not None:
        _validate_structured_fields(structured_fields)


def requirement_from_payload(payload: Dict[str, Any], llm_raw: str = "", llm_usage: Dict[str, Any] | None = None) -> RequirementItem:
    validate_requirement_payload(payload)
    endpoint_template = payload.get("endpoint_template", payload.get("endpoint"))
    structured_fields = _normalize_structured_fields(payload)
    return RequirementItem(
        req_id=payload["req_id"],
        title=payload["title"],
        endpoint=endpoint_template,
        method=payload["method"],
        description=payload["description"],
        endpoint_template=endpoint_template,
        inputs=payload["inputs"],
        constraints=payload["constraints"],
        expected_observable=payload["expected_observable"],
        structured_fields=structured_fields,
        llm_raw=llm_raw,
        llm_usage=llm_usage or {},
    )


def _validate_structured_fields(structured_fields: Any) -> None:
    if not isinstance(structured_fields, dict):
        raise ValueError("Requirement schema invalid: structured_fields must be object")
    for key in ["input_fields", "data_ranges", "conditions", "expected_operations"]:
        value = structured_fields.get(key)
        if not isinstance(value, list):
            raise ValueError(f"Requirement schema invalid: structured_fields.{key} must be list")
        if any(not isinstance(item, dict) for item in value):
            raise ValueError(f"Requirement schema invalid: structured_fields.{key} must be list[object]")


def _normalize_structured_fields(payload: Dict[str, Any]) -> Dict[str, List[Dict[str, Any]]]:
    raw = payload.get("structured_fields")
    if isinstance(raw, dict):
        input_fields = _normalize_input_fields(raw.get("input_fields"), payload["inputs"])
        data_ranges = _normalize_data_ranges(raw.get("data_ranges"), payload["constraints"], input_fields)
        conditions = _normalize_conditions(raw.get("conditions"), payload["constraints"], input_fields)
        expected_ops = _normalize_expected_operations(raw.get("expected_operations"), payload["expected_observable"])
    else:
        input_fields = _normalize_input_fields(None, payload["inputs"])
        data_ranges = _normalize_data_ranges(None, payload["constraints"], input_fields)
        conditions = _normalize_conditions(None, payload["constraints"], input_fields)
        expected_ops = _normalize_expected_operations(None, payload["expected_observable"])
    return {
        "input_fields": input_fields,
        "data_ranges": data_ranges,
        "conditions": conditions,
        "expected_operations": expected_ops,
    }


def _normalize_input_fields(raw_input_fields: Any, inputs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    if isinstance(raw_input_fields, list) and all(isinstance(item, dict) for item in raw_input_fields):
        normalized = []
        for item in raw_input_fields:
            if "name" not in item:
                continue
            normalized.append(
                {
                    "name": str(item.get("name", "")),
                    "in": str(item.get("in", "query")),
                    "type": str(item.get("type", "string")),
                    "required": bool(item.get("required", False)),
                }
            )
        if normalized:
            return normalized

    fallback = []
    for item in inputs:
        fallback.append(
            {
                "name": str(item.get("name", "")),
                "in": str(item.get("in", "query")),
                "type": str(item.get("type", "string")),
                "required": bool(item.get("required", False)),
            }
        )
    return fallback


def _normalize_data_ranges(
    raw_data_ranges: Any,
    constraints: List[str],
    input_fields: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    if isinstance(raw_data_ranges, list) and all(isinstance(item, dict) for item in raw_data_ranges):
        normalized = []
        for item in raw_data_ranges:
            field = str(item.get("field", "")).strip()
            rule = str(item.get("rule", "")).strip()
            if field and rule:
                normalized.append({"field": field, "rule": rule})
        if normalized:
            return normalized

    ranges: List[Dict[str, Any]] = []
    constraint_text = " ".join(constraints)
    for field in input_fields:
        name = str(field.get("name", "")).strip()
        if not name:
            continue
        lowered = constraint_text.lower()
        if f"{name} must be positive" in lowered or "正整数" in constraint_text:
            ranges.append({"field": name, "rule": ">0"})
        elif f"{name} must be non-negative" in lowered:
            ranges.append({"field": name, "rule": ">=0"})
        elif "不超过" in constraint_text:
            ranges.append({"field": name, "rule": "<=upper_bound"})

    if not ranges and input_fields:
        for field in input_fields:
            name = str(field.get("name", "")).strip()
            if not name:
                continue
            field_type = str(field.get("type", "string")).lower()
            if field_type in {"integer", "number"}:
                ranges.append({"field": name, "rule": ">=0"})
    return ranges


def _normalize_conditions(
    raw_conditions: Any,
    constraints: List[str],
    input_fields: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    if isinstance(raw_conditions, list) and all(isinstance(item, dict) for item in raw_conditions):
        normalized = []
        for item in raw_conditions:
            cond_if = str(item.get("if", "")).strip()
            cond_then = str(item.get("then", "")).strip()
            if cond_if and cond_then:
                normalized.append({"if": cond_if, "then": cond_then})
        if normalized:
            return normalized

    normalized_constraints = [x.strip() for x in constraints if isinstance(x, str) and x.strip()]
    if_then_constraints = [x for x in normalized_constraints if x.lower().startswith("if ")]
    fallback: List[Dict[str, Any]] = []
    for text in if_then_constraints:
        parts = re.split(r"\bthen\b", text, flags=re.IGNORECASE)
        if len(parts) == 2:
            cond_if = parts[0].strip()
            cond_then = parts[1].strip()
            fallback.append({"if": cond_if, "then": cond_then})
    if fallback:
        return fallback

    required_names = [f.get("name") for f in input_fields if f.get("required")]
    if required_names:
        joined = " and ".join(f"{name} is valid" for name in required_names)
        return [{"if": joined, "then": "HTTP 200 + status=success"}]
    return [{"if": "request is valid", "then": "HTTP 200 + status=success"}]


def _normalize_expected_operations(raw_expected_operations: Any, expected_observable: List[str]) -> List[Dict[str, Any]]:
    if isinstance(raw_expected_operations, list) and all(isinstance(item, dict) for item in raw_expected_operations):
        normalized = []
        for item in raw_expected_operations:
            if "on_success" in item:
                normalized.append({"on_success": str(item["on_success"])})
            elif "operation" in item:
                normalized.append({"on_success": str(item["operation"])})
        if normalized:
            return normalized

    fallback = []
    for text in expected_observable:
        if isinstance(text, str) and text.strip():
            fallback.append({"on_success": text.strip()})
    return fallback


def validate_case_payload(payload: Dict[str, Any], technique: str, min_cases: int) -> List[Dict[str, Any]]:
    if technique not in ALLOWED_TECHNIQUES:
        raise ValueError(f"Case schema invalid: unsupported technique '{technique}'")
    if "test_cases" not in payload or not isinstance(payload["test_cases"], list):
        raise ValueError("Case schema invalid: missing 'test_cases' list")

    cases = payload["test_cases"]
    if len(cases) < min_cases:
        raise ValueError(f"Case schema invalid: {technique} needs at least {min_cases} cases")

    for i, item in enumerate(cases):
        if not isinstance(item, dict):
            raise ValueError(f"Case schema invalid: test_cases[{i}] must be object")
        if not isinstance(item.get("name"), str) or not item["name"].strip():
            raise ValueError(f"Case schema invalid: test_cases[{i}].name must be non-empty string")
        request = item.get("request")
        if not isinstance(request, dict):
            raise ValueError(f"Case schema invalid: test_cases[{i}].request must be object")
        for req_key in ["path_params", "query_params", "body", "headers"]:
            val = request.get(req_key, {})
            if not isinstance(val, dict):
                raise ValueError(f"Case schema invalid: test_cases[{i}].request.{req_key} must be object")

        method = item.get("method")
        if not isinstance(method, str) or method not in ALLOWED_METHODS:
            raise ValueError(f"Case schema invalid: test_cases[{i}].method must be one of {sorted(ALLOWED_METHODS)}")
        endpoint_template = item.get("endpoint_template")
        if not isinstance(endpoint_template, str) or not endpoint_template.startswith("/"):
            raise ValueError(f"Case schema invalid: test_cases[{i}].endpoint_template must start with '/'")

        tags = item.get("tags", [])
        if not isinstance(tags, list) or any(not isinstance(t, str) for t in tags):
            raise ValueError(f"Case schema invalid: test_cases[{i}].tags must be list[str]")
    return cases


def validate_oracles_payload(payload: Dict[str, Any], expected_case_ids: List[str]) -> Dict[str, Dict[str, Any]]:
    if "oracles" not in payload or not isinstance(payload["oracles"], list):
        raise ValueError("Oracle schema invalid: missing 'oracles' list")
    oracle_map: Dict[str, Dict[str, Any]] = {}
    for i, item in enumerate(payload["oracles"]):
        if not isinstance(item, dict):
            raise ValueError(f"Oracle schema invalid: oracles[{i}] must be object")
        case_id = item.get("case_id")
        if case_id not in expected_case_ids:
            raise ValueError(f"Oracle schema invalid: unknown case_id '{case_id}'")
        if not isinstance(item.get("expected_http"), int):
            raise ValueError(f"Oracle schema invalid: case '{case_id}' expected_http must be int")
        if not isinstance(item.get("expected_status"), str):
            raise ValueError(f"Oracle schema invalid: case '{case_id}' expected_status must be string")
        if not isinstance(item.get("expected_data_rules"), dict):
            raise ValueError(f"Oracle schema invalid: case '{case_id}' expected_data_rules must be object")
        # oracle_basis is optional but if present must be string
        basis = item.get("oracle_basis", "")
        if not isinstance(basis, str):
            raise ValueError(f"Oracle schema invalid: case '{case_id}' oracle_basis must be string")
        oracle_map[case_id] = item

    missing = [cid for cid in expected_case_ids if cid not in oracle_map]
    if missing:
        raise ValueError(f"Oracle schema invalid: missing oracle for cases {missing}")

    return oracle_map

