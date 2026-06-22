from parser.validator import requirement_from_payload
from risk.risk_engine import assess_requirement_risk


def _build_requirement(payload):
    base = {
        "req_id": "R-BASE-REQ",
        "title": "Base requirement",
        "endpoint": "/health",
        "method": "GET",
        "description": "base",
        "inputs": [{"name": "ping", "in": "query", "required": True, "type": "string", "desc": "ping"}],
        "constraints": ["ping required"],
        "expected_observable": ["http 200 on success"],
    }
    base.update(payload)
    return requirement_from_payload(base)


def test_risk_engine_high_priority_for_core_multi_branch_requirement():
    req = _build_requirement(
        {
            "req_id": "R-USER-LOGIN",
            "title": "User login and token issue",
            "endpoint": "/users/login",
            "method": "POST",
            "description": "login endpoint with password check and token return",
            "inputs": [
                {"name": "username", "in": "body", "required": True, "type": "string", "desc": "user"},
                {"name": "password", "in": "body", "required": True, "type": "string", "desc": "pass"},
                {"name": "otp", "in": "body", "required": False, "type": "string", "desc": "2fa"},
            ],
            "constraints": [
                "if username missing then HTTP 400",
                "if password wrong then HTTP 401",
                "if otp invalid then HTTP 401",
            ],
            "expected_observable": [
                "HTTP 200 success token on valid login",
                "HTTP 401 error on auth failure",
            ],
            "structured_fields": {
                "input_fields": [
                    {"name": "username", "in": "body", "type": "string", "required": True},
                    {"name": "password", "in": "body", "type": "string", "required": True},
                    {"name": "otp", "in": "body", "type": "string", "required": False},
                ],
                "data_ranges": [],
                "conditions": [
                    {"if": "username missing", "then": "400"},
                    {"if": "password wrong", "then": "401"},
                    {"if": "otp invalid", "then": "401"},
                ],
                "expected_operations": [{"on_success": "issue token"}],
            },
        }
    )

    risk = assess_requirement_risk(req)
    assert risk.priority == "high"
    assert 10 <= risk.score <= 15
    assert len(risk.rationale) >= 3


def test_risk_engine_low_priority_for_simple_read_requirement():
    req = _build_requirement(
        {
            "req_id": "R-SERVICE-HEALTH",
            "title": "Service health ping",
            "endpoint": "/health",
            "method": "GET",
            "description": "health endpoint only checks service alive",
            "inputs": [{"name": "verbose", "in": "query", "required": False, "type": "boolean", "desc": "verbose"}],
            "constraints": ["verbose optional"],
            "expected_observable": ["HTTP 200 success"],
            "structured_fields": {
                "input_fields": [{"name": "verbose", "in": "query", "type": "boolean", "required": False}],
                "data_ranges": [],
                "conditions": [],
                "expected_operations": [{"on_success": "return ok"}],
            },
        }
    )

    risk = assess_requirement_risk(req)
    assert risk.priority in {"low", "medium"}
    assert 3 <= risk.score <= 9
    assert risk.score == risk.likelihood + risk.impact + risk.complexity
