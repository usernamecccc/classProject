from __future__ import annotations

import json
from typing import Dict, List, Optional

from llm.client import QwenLLMClient
from llm.prompts import build_oracle_prompt
from parser.validator import validate_oracles_payload
from schemas import OracleQuality, RequirementItem, TestCase


# ---------------------------------------------------------------------------
# Rule-based fallback oracle generator
# ---------------------------------------------------------------------------

def _generate_rule_based_oracle(requirement: RequirementItem, case: TestCase) -> Dict:
    """
    Generate a deterministic oracle without calling the LLM.
    Uses simple heuristics based on the requirement's constraints and
    the request payload to produce expected_http / expected_status / rules.
    """
    expected_http = 200
    expected_status = "success"
    data_rules: Dict = {}
    basis_parts: List[str] = []

    method = (case.method or "GET").upper()
    req = requirement.to_dict()
    constraints = [str(c).lower() for c in req.get("constraints", [])]

    # --- Detect invalid-input patterns from request payload ---
    has_invalid_param = False
    invalid_reason = ""

    # Check query_params for empty/zero/negative values on required fields
    for inp in req.get("inputs", []):
        name = inp.get("name", "")
        if inp.get("in") == "query":
            val = case.query_params.get(name)
            if val is None and inp.get("required", False):
                has_invalid_param = True
                invalid_reason = f"missing required param '{name}'"
                break
            if val is not None:
                tp = inp.get("type", "string")
                if tp in ("integer", "number"):
                    try:
                        num = float(val)
                        if num <= 0:
                            has_invalid_param = True
                            invalid_reason = f"param '{name}' value {val} is not positive"
                            break
                    except (ValueError, TypeError):
                        has_invalid_param = True
                        invalid_reason = f"param '{name}' value '{val}' is not a valid {tp}"
                        break
                elif tp == "string":
                    if str(val).strip() == "":
                        has_invalid_param = True
                        invalid_reason = f"param '{name}' is empty string"
                        break

    # Check body params for missing required fields
    if method in ("POST", "PUT"):
        for inp in req.get("inputs", []):
            name = inp.get("name", "")
            if inp.get("in") == "body":
                val = case.body.get(name)
                if val is None and inp.get("required", False):
                    has_invalid_param = True
                    invalid_reason = f"missing required body field '{name}'"
                    break
                if val is not None:
                    if isinstance(val, str) and val.strip() == "":
                        has_invalid_param = True
                        invalid_reason = f"body field '{name}' is empty string"
                        break

    # Check path_params for non-positive IDs
    for key, val in case.path_params.items():
        if val is not None:
            try:
                num = int(val)
                if num <= 0:
                    has_invalid_param = True
                    invalid_reason = f"path param '{key}' value {val} is not positive"
                    break
            except (ValueError, TypeError):
                if not isinstance(val, str) or not val.strip():
                    has_invalid_param = True
                    invalid_reason = f"path param '{key}' is invalid"
                    break

    if has_invalid_param:
        expected_http = 400
        expected_status = "error"
        basis_parts.append(f"rule: invalid input detected ({invalid_reason})")
    else:
        basis_parts.append("rule: valid input, expect success")

    # --- Detect special endpoints ---
    endpoint = (case.endpoint_template or "").lower()

    if "health" in endpoint:
        expected_status = "healthy"
        basis_parts.append("rule: health endpoint returns 'healthy'")

    if "/hello/" in endpoint and "/status" not in endpoint:
        expected_status = "success"
    elif "/hello/status" in endpoint:
        expected_status = "running"
        basis_parts.append("rule: hello/status returns 'running'")

    # --- Data rules for common response patterns ---
    if not has_invalid_param:
        if "/list" in endpoint or "/papers/list" in endpoint:
            data_rules["exists:data"] = True
            basis_parts.append("rule: list endpoint has data field")
        if "/search" in endpoint:
            data_rules["exists:data"] = True
            basis_parts.append("rule: search endpoint has data field")
        if "/recommendation" in endpoint:
            data_rules["exists:data"] = True
            basis_parts.append("rule: recommendation endpoint has data field")

    return {
        "expected_http": expected_http,
        "expected_status": expected_status,
        "expected_data_rules": data_rules,
        "oracle_basis": "; ".join(basis_parts),
    }


# ---------------------------------------------------------------------------
# Fine-grained error categorization for oracle mismatches
# ---------------------------------------------------------------------------

def classify_error(mismatch_reason: str) -> str:
    """Classify a mismatch reason into a fine-grained error category."""
    reason = (mismatch_reason or "").lower()
    if "字段不存在" in reason or "field" in reason:
        return "field_missing"
    if "请求异常" in reason:
        return "request_error"
    if "类型" in reason or "type" in reason:
        return "type_mismatch"
    # Check http/status BEFORE the generic 期望= pattern
    if "http期望" in reason:
        return "http_code"
    if "status期望" in reason:
        return "status_field"
    if "值不匹配" in reason or "value" in reason or "期望=" in reason:
        return "value_mismatch"
    return "other"


# ---------------------------------------------------------------------------
# Oracle quality statistics
# ---------------------------------------------------------------------------

def compute_oracle_quality(
    cases: List[TestCase],
    results: List,
) -> List[OracleQuality]:
    """
    Compare oracle predictions with actual results and produce quality metrics.
    """
    result_map = {r.case_id: r for r in results}
    qualities: List[OracleQuality] = []

    for case in cases:
        r = result_map.get(case.case_id)
        q = OracleQuality(
            case_id=case.case_id,
            oracle_source=case.oracle_source or "llm",
            oracle_basis=case.oracle_basis or "",
        )
        if r is None:
            q.error_category = "not_executed"
            qualities.append(q)
            continue

        actual_http = r.actual_http
        actual_body = r.actual_body if isinstance(r.actual_body, dict) else {}

        # Check HTTP prediction
        q.http_correct = (case.expected_http is None or actual_http == case.expected_http)

        # Check status prediction
        actual_status = actual_body.get("status", "") if isinstance(actual_body, dict) else ""
        q.status_correct = (case.expected_status is None or actual_status == case.expected_status)

        # Check data rules (simplified — if pass_fail is True, rules were satisfied)
        q.data_rules_correct = r.pass_fail or (q.http_correct and q.status_correct)

        if not r.pass_fail:
            q.error_category = classify_error(r.mismatch_reason)

        qualities.append(q)

    return qualities


def summarize_oracle_quality(qualities: List[OracleQuality]) -> Dict:
    """Produce summary statistics for oracle quality."""
    if not qualities:
        return {}
    total = len(qualities)
    http_hit = sum(1 for q in qualities if q.http_correct)
    status_hit = sum(1 for q in qualities if q.status_correct)
    data_hit = sum(1 for q in qualities if q.data_rules_correct)

    by_source: Dict[str, Dict] = {}
    for q in qualities:
        src = q.oracle_source
        if src not in by_source:
            by_source[src] = {"count": 0, "http_correct": 0, "status_correct": 0, "data_correct": 0}
        by_source[src]["count"] += 1
        if q.http_correct:
            by_source[src]["http_correct"] += 1
        if q.status_correct:
            by_source[src]["status_correct"] += 1
        if q.data_rules_correct:
            by_source[src]["data_correct"] += 1

    error_cats: Dict[str, int] = {}
    for q in qualities:
        if q.error_category:
            error_cats[q.error_category] = error_cats.get(q.error_category, 0) + 1

    return {
        "total_oracles": total,
        "http_hit_rate": round(http_hit / total, 4) if total else 0.0,
        "status_hit_rate": round(status_hit / total, 4) if total else 0.0,
        "data_rules_hit_rate": round(data_hit / total, 4) if total else 0.0,
        "overall_hit_rate": round(sum(1 for q in qualities if q.http_correct and q.status_correct and q.data_rules_correct) / total, 4) if total else 0.0,
        "by_source": by_source,
        "error_categories": error_cats,
    }


# ---------------------------------------------------------------------------
# Main oracle application pipeline
# ---------------------------------------------------------------------------

def apply_reco_search_oracles(
    requirement: RequirementItem,
    cases: List[TestCase],
    llm_client: QwenLLMClient,
) -> List[TestCase]:
    """
    Generate oracles via LLM with rule-based fallback.
    For each case, try LLM first. If the oracle for a case is obviously
    incomplete or the LLM fails, fall back to rule-based generation.
    """
    # --- Step 1: LLM-based oracle generation ---
    llm_oracle_map: Dict[str, Dict] = {}
    try:
        prompt = build_oracle_prompt(
            requirement=requirement.to_dict(),
            cases=[
                {
                    "case_id": c.case_id,
                    "name": c.name,
                    "technique": c.technique,
                    "method": c.method,
                    "endpoint_template": c.endpoint_template,
                    "request": {
                        "path_params": c.path_params,
                        "query_params": c.query_params,
                        "body": c.body,
                        "headers": c.headers,
                    },
                }
                for c in cases
            ],
        )
        llm_result = llm_client.chat_json(prompt)
        payload = llm_result.parsed_json
        llm_oracle_map = validate_oracles_payload(payload, expected_case_ids=[c.case_id for c in cases])
    except Exception:
        # LLM failed entirely — will use rule-based for all
        pass

    enriched: List[TestCase] = []
    for case in cases:
        oracle = llm_oracle_map.get(case.case_id)

        # --- Step 2: Validate LLM oracle quality; fallback if needed ---
        if oracle and _is_oracle_sane(oracle, case):
            case.expected_http = oracle["expected_http"]
            case.expected_status = oracle["expected_status"]
            case.expected_data_rules = oracle["expected_data_rules"]
            case.oracle_basis = oracle.get("oracle_basis", "")
            case.oracle_source = "llm"
            suffix = f"{llm_result.trace_id}:ORACLE"
            case.llm_trace_id = f"{case.llm_trace_id}|{suffix}" if case.llm_trace_id else suffix
        else:
            # Rule-based fallback
            rule_oracle = _generate_rule_based_oracle(requirement, case)
            case.expected_http = rule_oracle["expected_http"]
            case.expected_status = rule_oracle["expected_status"]
            case.expected_data_rules = rule_oracle["expected_data_rules"]
            case.oracle_basis = rule_oracle["oracle_basis"]
            case.oracle_source = "rule_fallback"

        enriched.append(case)

    return enriched


def _is_oracle_sane(oracle: Dict, case: TestCase) -> bool:
    """Quick sanity check: LLM oracle must have reasonable values."""
    http = oracle.get("expected_http")
    status = oracle.get("expected_status")
    rules = oracle.get("expected_data_rules")
    if not isinstance(http, int) or http < 100 or http >= 600:
        return False
    if not isinstance(status, str) or not status.strip():
        return False
    if not isinstance(rules, dict):
        return False
    return True
