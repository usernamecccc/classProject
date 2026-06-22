"""coverage_policy.py – FR 4.0 覆盖准则层

支持三种覆盖准则：
  1. state_coverage   ：全状态覆盖（每个状态至少访问一次）
  2. transition_coverage：全迁移覆盖（每条迁移至少触发一次）
  3. critical_path    ：关键路径覆盖（所有条件成立路径优先）

返回：CoverageRequirement { criterion, target_states, target_transitions }
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Set

from .model_builder import WhiteboxModel


@dataclass
class CoverageRequirement:
    criterion: str              # state_coverage | transition_coverage | critical_path
    target_states: Set[str] = field(default_factory=set)   # 必须覆盖的状态ID
    target_transitions: Set[str] = field(default_factory=set)  # 必须覆盖的迁移ID
    description: str = ""


# ---------------------------------------------------------------------------
# Policy implementations
# ---------------------------------------------------------------------------

def state_coverage_policy(model: WhiteboxModel) -> CoverageRequirement:
    """全状态覆盖：要求覆盖所有非孤立状态。"""
    reachable = set()
    for t in model.transitions:
        reachable.add(t.from_state)
        reachable.add(t.to_state)

    return CoverageRequirement(
        criterion="state_coverage",
        target_states=reachable,
        target_transitions=set(),
        description=f"覆盖全部 {len(reachable)} 个可达状态",
    )


def transition_coverage_policy(model: WhiteboxModel) -> CoverageRequirement:
    """全迁移覆盖：要求触发每条迁移至少一次。"""
    target_trans = {t.id for t in model.transitions}
    reachable_states = set()
    for t in model.transitions:
        reachable_states.add(t.from_state)
        reachable_states.add(t.to_state)

    return CoverageRequirement(
        criterion="transition_coverage",
        target_states=reachable_states,
        target_transitions=target_trans,
        description=f"覆盖全部 {len(target_trans)} 条迁移",
    )


def critical_path_policy(model: WhiteboxModel) -> CoverageRequirement:
    """关键路径覆盖：优先覆盖"条件成立"（success）分支路径。"""
    # 收集所有 success 路径的状态
    success_states: Set[str] = set()
    success_trans: Set[str] = set()

    for s in model.states:
        if "SUCCESS" in s.id:
            success_states.add(s.id)
    for t in model.transitions:
        if t.action and t.action != "HTTP 4xx 错误":
            success_trans.add(t.id)

    # 包含成功路径的起点
    success_from: Set[str] = {t.from_state for t in model.transitions if t.id in success_trans}
    success_states |= success_from

    return CoverageRequirement(
        criterion="critical_path",
        target_states=success_states,
        target_transitions=success_trans,
        description=f"覆盖关键路径（条件成立分支），优先 {len(success_trans)} 条迁移",
    )


# ---------------------------------------------------------------------------
# Public dispatcher
# ---------------------------------------------------------------------------

SUPPORTED_CRITERIA = {
    "state_coverage": state_coverage_policy,
    "transition_coverage": transition_coverage_policy,
    "critical_path": critical_path_policy,
}


def get_coverage_requirement(
    model: WhiteboxModel,
    criterion: str = "state_coverage",
) -> CoverageRequirement:
    if criterion not in SUPPORTED_CRITERIA:
        raise ValueError(
            f"Unsupported criterion '{criterion}'. "
            f"Available: {list(SUPPORTED_CRITERIA.keys())}"
        )
    return SUPPORTED_CRITERIA[criterion](model)
