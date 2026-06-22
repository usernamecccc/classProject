from __future__ import annotations

import re
from typing import Dict, List, Tuple

from schemas import RequirementItem, RiskAssessment


def assess_requirement_risk(requirement: RequirementItem) -> RiskAssessment:
    """
    Dynamic risk model (1-5 per dimension):
    - likelihood: probability of defect escape / runtime failure
    - impact: business and user impact if defect occurs
    - complexity: implementation and validation complexity
    """
    likelihood, likelihood_notes = _score_likelihood(requirement)
    impact, impact_notes = _score_impact(requirement)
    complexity, complexity_notes = _score_complexity(requirement)

    score = likelihood + impact + complexity
    if score >= 10:
        priority = "high"
    elif score >= 7:
        priority = "medium"
    else:
        priority = "low"

    rationale = _build_rationale(
        likelihood=likelihood,
        impact=impact,
        complexity=complexity,
        score=score,
        priority=priority,
        likelihood_notes=likelihood_notes,
        impact_notes=impact_notes,
        complexity_notes=complexity_notes,
    )

    return RiskAssessment(
        req_id=requirement.req_id,
        likelihood=likelihood,
        impact=impact,
        complexity=complexity,
        score=score,
        priority=priority,
        rationale=rationale,
    )


def _score_likelihood(requirement: RequirementItem) -> Tuple[int, List[str]]:
    score = 1.0
    notes: List[str] = []

    input_count = len(requirement.inputs)
    condition_count = len(_get_conditions(requirement))
    optional_count = sum(1 for i in requirement.inputs if not bool(i.get("required", False)))

    if input_count >= 2:
        score += 0.8
        notes.append(f"输入参数较多({input_count})增加失效概率")
    if input_count >= 5:
        score += 0.6
    if optional_count >= 1:
        score += 0.4
        notes.append(f"存在可选参数({optional_count})引入组合分支")
    if condition_count >= 2:
        score += 0.7
        notes.append(f"存在多条件分支({condition_count})")
    if condition_count >= 4:
        score += 0.5

    method = (requirement.method or "").upper()
    if method in {"POST", "PUT", "DELETE", "PATCH"}:
        score += 0.4
        notes.append(f"{method} 写操作链路更易触发缺陷")

    text = _requirement_text(requirement).lower()
    env_keywords = ["timeout", "retry", "database", "db", "embedding", "queue", "第三方", "外部"]
    if any(k in text for k in env_keywords):
        score += 0.6
        notes.append("依赖外部环境或组件，运行波动风险更高")

    return _clamp_to_1_5(score), notes or ["输入规模与分支复杂度处于低风险水平"]


def _score_impact(requirement: RequirementItem) -> Tuple[int, List[str]]:
    score = 1.0
    notes: List[str] = []
    text = _requirement_text(requirement).lower()

    high_impact_keywords = {
        "auth", "login", "password", "token", "permission",
        "payment", "order", "checkout",
        "user", "profile", "recommend", "search",
        "security", "隐私", "权限", "支付", "登录", "用户",
    }
    keyword_hits = sum(1 for k in high_impact_keywords if k in text)
    if keyword_hits >= 1:
        score += 1.2
        notes.append("涉及用户主路径/身份或核心业务语义")
    if keyword_hits >= 3:
        score += 0.6

    method = (requirement.method or "").upper()
    if method in {"POST", "PUT", "DELETE", "PATCH"}:
        score += 0.8
        notes.append(f"{method} 写操作对数据一致性影响更大")
    else:
        score += 0.3

    observable = " ".join(requirement.expected_observable).lower()
    if "500" in observable or "error" in observable:
        score += 0.3
    if "200" in observable and "success" in observable:
        score += 0.2

    return _clamp_to_1_5(score), notes or ["需求主要为非关键读路径，影响相对有限"]


def _score_complexity(requirement: RequirementItem) -> Tuple[int, List[str]]:
    score = 1.0
    notes: List[str] = []

    constraints_count = len(requirement.constraints)
    condition_count = len(_get_conditions(requirement))
    range_count = len(_get_data_ranges(requirement))
    numeric_inputs = sum(
        1 for i in requirement.inputs if str(i.get("type", "")).lower() in {"integer", "number", "float"}
    )

    if constraints_count >= 2:
        score += 0.8
        notes.append(f"约束规则较多({constraints_count})")
    if constraints_count >= 5:
        score += 0.6
    if condition_count >= 2:
        score += 0.8
        notes.append(f"条件组合较多({condition_count})")
    if range_count >= 2:
        score += 0.6
        notes.append(f"范围规则较多({range_count})")
    if numeric_inputs >= 1:
        score += 0.4
        notes.append(f"数值型参数({numeric_inputs})需要边界分析")
    if numeric_inputs >= 3:
        score += 0.4

    return _clamp_to_1_5(score), notes or ["规则简单、结构平坦，复杂度较低"]


def _build_rationale(
    likelihood: int,
    impact: int,
    complexity: int,
    score: int,
    priority: str,
    likelihood_notes: List[str],
    impact_notes: List[str],
    complexity_notes: List[str],
) -> List[str]:
    return [
        f"发生概率 Likelihood={likelihood}（" + "；".join(likelihood_notes[:2]) + "）",
        f"影响程度 Impact={impact}（" + "；".join(impact_notes[:2]) + "）",
        f"实现复杂度 Complexity={complexity}（" + "；".join(complexity_notes[:2]) + "）",
        f"综合评分 Score={likelihood}+{impact}+{complexity}={score}，映射优先级={priority}",
    ]

def _get_conditions(requirement: RequirementItem) -> List[Dict[str, str]]:
    sf = requirement.structured_fields or {}
    conditions = sf.get("conditions")
    if isinstance(conditions, list):
        return [c for c in conditions if isinstance(c, dict)]
    # fallback: parse constraints with "if ... then ..."
    parsed = []
    for c in requirement.constraints:
        if not isinstance(c, str):
            continue
        if re.search(r"\bif\b", c, flags=re.IGNORECASE) and re.search(r"\bthen\b", c, flags=re.IGNORECASE):
            parts = re.split(r"\bthen\b", c, flags=re.IGNORECASE, maxsplit=1)
            parsed.append({"if": parts[0].strip(), "then": parts[1].strip() if len(parts) > 1 else ""})
    return parsed


def _get_data_ranges(requirement: RequirementItem) -> List[Dict[str, str]]:
    sf = requirement.structured_fields or {}
    ranges = sf.get("data_ranges")
    if isinstance(ranges, list):
        return [r for r in ranges if isinstance(r, dict)]
    return []


def _requirement_text(requirement: RequirementItem) -> str:
    corpus = [
        requirement.req_id,
        requirement.title,
        requirement.description,
        " ".join(requirement.constraints),
        " ".join(requirement.expected_observable),
    ]
    return " ".join(x for x in corpus if isinstance(x, str))


def _clamp_to_1_5(score: float) -> int:
    rounded = int(round(score))
    if rounded < 1:
        return 1
    if rounded > 5:
        return 5
    return rounded

