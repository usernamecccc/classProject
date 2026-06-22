from __future__ import annotations

import json
from typing import Any, Dict, List


def build_requirement_prompt(raw_requirement_text: str) -> str:
    return (
        "You are a software test analyst. "
        "Read the requirement text and return JSON only.\n"
        "Identify one requirement item from the provided text.\n"
        "\n"
        "Output schema:\n"
        "{"
        '"req_id":"R-XXX",'
        '"title":"string",'
        '"endpoint_template":"string (MUST be exact path from requirement text, or empty string if not mentioned)",'
        '"method":"GET|POST|PUT|DELETE",'
        '"description":"string",'
        '"inputs":[{"name":"string","in":"query|path|body","required":true,"type":"string|integer|number|boolean","desc":"string"}],'
        '"constraints":["string"],'
        '"expected_observable":["string"],'
        '"structured_fields":{'
        '  "input_fields":[{"name":"string","in":"body","type":"string","required":true}],'
        '  "data_ranges":[{"field":"string","rule":"string"}],'
        '  "conditions":[{"if":"string","then":"string"}]'
        '}'
        "}\n"
        "\n"
        "CRITICAL format rules:\n"
        "- constraints MUST be a JSON array of strings, e.g. [\"password length >= 8\", \"username is unique\"]\n"
        "- expected_observable MUST be a JSON array of strings, e.g. [\"returns 200 on success\", \"returns 400 on invalid input\"]\n"
        "- DO NOT use string for constraints or expected_observable, MUST use array format\n"
        "\n"
        "CRITICAL rules for endpoint_template (read carefully):\n"
        "1. You MUST ONLY use the API path that appears literally in the requirement text.\n"
        "2. If the text says 'POST /auth/register', endpoint_template MUST be '/auth/register' — nothing else.\n"
        "3. If the text says 'endpoint is /api/v1/login', endpoint_template MUST be '/api/v1/login'.\n"
        "4. If the requirement text does NOT mention any API path at all, set endpoint_template to an EMPTY STRING ''.\n"
        "5. DO NOT infer, guess, or make up any endpoint path. Only use what is explicitly written in the text.\n"
        "6. method: use the HTTP method explicitly written in the requirement text. If not mentioned, infer from action (login/register→POST, get→GET, update→PUT, delete→DELETE).\n"
        "7. inputs: extract ALL input field names mentioned in the requirement text. Use the exact field names from the text.\n"
        "8. expected_observable: describe expected HTTP status codes and response body based on the requirement.\n"
        "\n"
        "No markdown. No explanation.\n"
        f"Requirement text:\n{raw_requirement_text}"
    )


def build_case_prompt(
    requirement: Dict[str, Any],
    technique: str,
    min_cases: int,
    coverage_items: List[Dict[str, Any]] | None = None,
) -> str:
    req_json = json.dumps(requirement, ensure_ascii=False)
    cov_note = ""
    if coverage_items:
        cov_json = json.dumps(coverage_items, ensure_ascii=False)
        cov_note = (
            f"\nIMPORTANT – Coverage Items (user confirmed, MUST be reflected in test cases):\n"
            f"{cov_json}\n"
        )

    # 根据测试技术不同，给出不同的指导
    technique_guide = ""
    if technique == "ECP":
        technique_guide = (
            "Technique Guide for ECP (Equivalence Class Partitioning):\n"
            "- Focus on VALID vs INVALID equivalence classes.\n"
            "- Valid class: all inputs are valid, expect success (200).\n"
            "- Invalid class: one input is invalid (missing/wrong-type), expect error (400).\n"
            "- Examples: missing email, password too short, invite code has special chars.\n"
        )
    elif technique == "BVA":
        technique_guide = (
            "Technique Guide for BVA (Boundary Value Analysis):\n"
            "- Focus on BOUNDARY VALUES only (ON/OFF boundaries).\n"
            "- For each numeric/length constraint, test: boundary-1, boundary, boundary+1.\n"
            "- CRITICAL: The VALUE in the request body MUST match the boundary number in the case name.\n"
            "- Example: if password constraint is 'length >= 8', then:\n"
            "  * password_boundary_lower(7): password MUST be exactly 7 chars, e.g. 'Abc1234' (7 chars)\n"
            "  * password_boundary_exact(8): password MUST be exactly 8 chars, e.g. 'Abc12345' (8 chars)\n"
            "  * password_boundary_upper(9): password MUST be exactly 9 chars, e.g. 'Abc123456' (9 chars)\n"
            "- Example: if invite_code constraint is 'length == 6', then:\n"
            "  * invite_code_boundary_lower(5): invite_code MUST be exactly 5 chars, e.g. 'Abc12' (5 chars)\n"
            "  * invite_code_boundary_exact(6): invite_code MUST be exactly 6 chars, e.g. 'Abc123' (6 chars)\n"
            "  * invite_code_boundary_upper(7): invite_code MUST be exactly 7 chars, e.g. 'Abc1234' (7 chars)\n"
            "- DO NOT test missing fields or format errors (those belong to ECP, not BVA).\n"
            "- BVA case names MUST follow format: '<field>_boundary_lower(<value>)', '<field>_boundary_exact(<value>)', '<field>_boundary_upper(<value>)'.\n"
            "- EACH case name's (<value>) indicates the EXACT length your request body MUST use.\n"
        )
    elif technique == "DecisionTable":
        technique_guide = (
            "Technique Guide for Decision Table:\n"
            "- Cover ALL combinations of conditions (password valid/invalid, invite_code valid/invalid, server error).\n"
            "- Each combination = one test case.\n"
            "- Include edge cases like 'server error' (use password='simulate_server_error' to trigger 500).\n"
        )

    return (
        "You are generating black-box test cases.\n"
        f"Technique: {technique}. Return at least {min_cases} cases.\n"
        f"{technique_guide}\n"
        "Return JSON only with schema:\n"
        "{"
        '"test_cases":[{"name":"string","method":"GET|POST|PUT|DELETE","endpoint_template":"string",'
        '"request":{"path_params":{},"query_params":{},"body":{},"headers":{}},"tags":["string"]}]'
        "}\n"
        "Rules:\n"
        "- Use realistic dynamic values, do not repeat canned examples.\n"
        "- Ensure request fields align with the requirement method and endpoint.\n"
        "- Keep fields concise and executable.\n"
        f"Requirement:\n{req_json}"
        f"{cov_note}"
    )


def build_oracle_prompt(requirement: Dict[str, Any], cases: List[Dict[str, Any]]) -> str:
    req_json = json.dumps(requirement, ensure_ascii=False)
    case_json = json.dumps(cases, ensure_ascii=False)
    return (
        "You are generating executable API test oracles.\n"
        "Return JSON only with schema:\n"
        "{"
        '"oracles":[{"case_id":"string","expected_http":200,"expected_status":"success|error","expected_data_rules":{},"oracle_basis":"string"}]'
        "}\n"
        "Rules:\n"
        "- expected_http must be integer.\n"
        "- expected_status must be string.\n"
        "- expected_data_rules must be object.\n"
        "- oracle_basis must be a short string explaining WHICH constraint or condition from the requirement "
        "this oracle is derived from (e.g. 'constraint: page must be positive' or 'condition: valid query returns 200').\n"
        "- Use backend behavior described by requirement constraints.\n"
        '- Use generic expected_data_rules keys, e.g. "json_path:data.topk" or "exists:data.results".\n'
        "- For invalid/error inputs, expected_http should be 4xx, expected_status should be 'error'.\n"
        "- For valid inputs, expected_http should be 200, expected_status should be 'success' (unless requirement says otherwise).\n"
        f"Requirement:\n{req_json}\n"
        f"Cases:\n{case_json}"
    )

