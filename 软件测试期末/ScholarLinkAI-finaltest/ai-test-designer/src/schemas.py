from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class TestSuite:
    suite_id: str
    suite_name: str
    req_id: str
    case_ids: List[str] = field(default_factory=list)
    case_count: int = 0
    execution_order: int = 0
    priority: str = "medium"
    description: str = ""
    created_at: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class RequirementItem:
    req_id: str
    title: str
    endpoint: str
    method: str
    description: str
    endpoint_template: str = ""
    inputs: List[Dict[str, Any]] = field(default_factory=list)
    constraints: List[str] = field(default_factory=list)
    expected_observable: List[str] = field(default_factory=list)
    structured_fields: Dict[str, List[Dict[str, Any]]] = field(default_factory=dict)
    llm_raw: str = ""
    llm_usage: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # Keep backward compatibility with existing "endpoint" field.
        if not self.endpoint_template:
            self.endpoint_template = self.endpoint
        if not self.endpoint:
            self.endpoint = self.endpoint_template

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class RiskAssessment:
    req_id: str
    likelihood: int
    impact: int
    complexity: int
    score: int
    priority: str
    rationale: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class TestCase:
    case_id: str
    req_id: str
    technique: str
    name: str
    method: str = "GET"
    endpoint_template: str = ""
    path: str = ""  # 用例级路径覆盖，非空时优先于 endpoint_template
    path_params: Dict[str, Any] = field(default_factory=dict)
    query_params: Dict[str, Any] = field(default_factory=dict)
    body: Dict[str, Any] = field(default_factory=dict)
    headers: Dict[str, Any] = field(default_factory=dict)
    input_params: Dict[str, Any] = field(default_factory=dict)
    expected_http: Optional[int] = None
    expected_status: Optional[str] = None
    expected_data_rules: Dict[str, Any] = field(default_factory=dict)
    oracle_basis: str = ""              # which constraint/condition the oracle is based on
    oracle_source: str = "llm"          # "llm" | "rule_fallback"
    priority: str = "medium"
    tags: List[str] = field(default_factory=list)
    generation_source: str = "llm"
    llm_trace_id: str = ""

    def __post_init__(self) -> None:
        # Backward compatibility for older payloads using only input_params.
        if self.query_params == {} and self.input_params:
            self.query_params = dict(self.input_params)
        if not self.input_params and self.query_params:
            self.input_params = dict(self.query_params)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class OracleQuality:
    """Tracks oracle prediction accuracy per case."""
    case_id: str
    oracle_source: str = "llm"          # "llm" | "rule_fallback"
    oracle_basis: str = ""               # which constraint/condition the oracle is based on
    http_correct: bool = False
    status_correct: bool = False
    data_rules_correct: bool = False
    error_category: str = ""             # "" | "field_missing" | "value_mismatch" | "type_mismatch" | "http_code" | "status_field" | "other"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ExecutionResult:
    case_id: str
    request_url: str
    request_params: Dict[str, Any]
    actual_http: int
    actual_body: Any
    pass_fail: bool
    mismatch_reason: str = ""
    error_category: str = ""             # fine-grained failure category

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

