from parser.validator import requirement_from_payload
from risk.risk_engine import assess_requirement_risk
from optimizer.suite_optimizer import (
    optimize_test_suite,
    sort_by_priority,
    deduplicate_cases,
    export_optimization_results,
)
from oracle.oracle_generator import (
    _generate_rule_based_oracle,
    classify_error,
    compute_oracle_quality,
    summarize_oracle_quality,
)
from schemas import TestCase, OracleQuality


def test_parser_and_risk_smoke():
    requirement = requirement_from_payload(
        {
            "req_id": "R-RECO-SEARCH",
            "title": "Semantic search",
            "endpoint": "/recommendationOrchestrator/search",
            "method": "GET",
            "description": "search endpoint",
            "inputs": [
                {"name": "query", "in": "query", "required": True, "type": "string", "desc": "required"},
            ],
            "constraints": ["query required"],
            "expected_observable": ["http 200 on valid query"],
        }
    )
    risk = assess_requirement_risk(requirement)
    assert requirement.req_id == "R-RECO-SEARCH"
    assert "structured_fields" in requirement.to_dict()
    assert requirement.structured_fields["input_fields"]
    assert requirement.structured_fields["conditions"]
    assert risk.priority in {"high", "medium", "low"}
    assert risk.score == risk.likelihood + risk.impact + risk.complexity


def test_oracle_rule_based_fallback():
    requirement = requirement_from_payload(
        {
            "req_id": "R-USER-LOGIN",
            "title": "User login",
            "endpoint": "/users/login",
            "method": "POST",
            "description": "login",
            "inputs": [
                {"name": "username", "in": "body", "required": True, "type": "string", "desc": "username"},
                {"name": "password", "in": "body", "required": True, "type": "string", "desc": "password"},
            ],
            "constraints": ["username and password required"],
            "expected_observable": ["200 on success", "401 on failure"],
        }
    )
    # Valid case
    valid_case = TestCase(
        case_id="TC-ECP-01",
        req_id="R-USER-LOGIN",
        technique="ECP",
        name="valid login",
        method="POST",
        endpoint_template="/users/login",
        body={"username": "testuser", "password": "123456"},
    )
    oracle = _generate_rule_based_oracle(requirement, valid_case)
    assert oracle["expected_http"] == 200
    assert oracle["expected_status"] == "success"

    # Invalid case — missing required body field
    invalid_case = TestCase(
        case_id="TC-ECP-02",
        req_id="R-USER-LOGIN",
        technique="ECP",
        name="empty username",
        method="POST",
        endpoint_template="/users/login",
        body={"username": "", "password": "123456"},
    )
    oracle = _generate_rule_based_oracle(requirement, invalid_case)
    assert oracle["expected_http"] == 400
    assert oracle["expected_status"] == "error"


def test_classify_error():
    assert classify_error("字段不存在: data.results") == "field_missing"
    assert classify_error("http期望=200, 实际=400") == "http_code"
    assert classify_error("status期望=success, 实际=error") == "status_field"
    assert classify_error("some random reason") == "other"
    assert classify_error("请求异常: timeout") == "request_error"


def test_oracle_quality_summary():
    qualities = [
        OracleQuality(case_id="TC-01", oracle_source="llm", http_correct=True, status_correct=True, data_rules_correct=True),
        OracleQuality(case_id="TC-02", oracle_source="rule_fallback", http_correct=False, status_correct=True, data_rules_correct=False, error_category="http_code"),
    ]
    summary = summarize_oracle_quality(qualities)
    assert summary["total_oracles"] == 2
    assert summary["http_hit_rate"] == 0.5
    assert summary["status_hit_rate"] == 1.0
    assert "llm" in summary["by_source"]
    assert "rule_fallback" in summary["by_source"]
    assert summary["error_categories"]["http_code"] == 1


def test_suite_optimizer_sort():
    cases = [
        TestCase(case_id="TC-01", req_id="R-1", technique="ECP", name="low", priority="low"),
        TestCase(case_id="TC-02", req_id="R-1", technique="ECP", name="high", priority="high"),
        TestCase(case_id="TC-03", req_id="R-1", technique="BVA", name="medium", priority="medium"),
    ]
    sorted_cases = sort_by_priority(cases)
    assert sorted_cases[0].case_id == "TC-02"
    assert sorted_cases[1].case_id == "TC-03"
    assert sorted_cases[2].case_id == "TC-01"


def test_suite_optimizer_dedup():
    cases = [
        TestCase(
            case_id="TC-01", req_id="R-1", technique="ECP", name="dup1",
            method="GET", endpoint_template="/papers/list",
            query_params={"page": 1, "page_size": 10},
            expected_http=200, expected_status="success",
        ),
        TestCase(
            case_id="TC-02", req_id="R-1", technique="ECP", name="dup2",
            method="GET", endpoint_template="/papers/list",
            query_params={"page": 1, "page_size": 10},
            expected_http=200, expected_status="success",
        ),
        TestCase(
            case_id="TC-03", req_id="R-1", technique="BVA", name="unique",
            method="GET", endpoint_template="/papers/list",
            query_params={"page": 0, "page_size": 10},
            expected_http=400, expected_status="error",
        ),
    ]
    deduped, records = deduplicate_cases(cases)
    assert len(deduped) == 2
    assert len(records) == 1
    assert records[0].kept_case_id == "TC-01"
    assert "TC-02" in records[0].removed_case_ids


def test_suite_optimizer_full():
    cases = [
        TestCase(case_id="TC-01", req_id="R-1", technique="ECP", name="a", priority="low"),
        TestCase(case_id="TC-02", req_id="R-1", technique="ECP", name="b", priority="high"),
        TestCase(case_id="TC-03", req_id="R-1", technique="BVA", name="c", priority="medium"),
    ]
    optimized, report = optimize_test_suite(cases)
    assert report.original_count == 3
    # Two ECP cases have same default params → one is deduped
    assert report.optimized_count == 2  # 1 ECP + 1 BVA
    assert report.removed_count == 1
    # Verify sorted order: high first
    assert optimized[0].case_id == "TC-02"
