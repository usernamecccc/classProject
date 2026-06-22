"""model_builder.py – FR 4.0 状态机建模

输入：RequirementItem（含 structured_fields）
输出：WhiteboxModel {
    states: List[State],
    transitions: List[Transition],
    events: List[Event],
    coverage_hints: Dict  (每个字段的取值空间)
}
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class State:
    id: str
    name: str
    description: str
    is_initial: bool = False
    is_final: bool = False


@dataclass
class Event:
    id: str
    name: str          # 如 "page<=0"
    field: str         # 触发字段
    condition: str     # 原始条件表达式


@dataclass
class Transition:
    id: str
    from_state: str
    to_state: str
    event_id: str
    guard: str = ""    # guard condition
    action: str = ""   # side-effect / observable


@dataclass
class WhiteboxModel:
    req_id: str
    states: List[State] = field(default_factory=list)
    transitions: List[Transition] = field(default_factory=list)
    events: List[Event] = field(default_factory=list)
    coverage_hints: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "req_id": self.req_id,
            "states": [{"id": s.id, "name": s.name, "description": s.description,
                       "is_initial": s.is_initial, "is_final": s.is_final} for s in self.states],
            "events": [{"id": e.id, "name": e.name, "field": e.field, "condition": e.condition} for e in self.events],
            "transitions": [{"id": t.id, "from_state": t.from_state, "to_state": t.to_state,
                            "event_id": t.event_id, "guard": t.guard, "action": t.action} for t in self.transitions],
            "coverage_hints": self.coverage_hints,
        }


def _range_short(rule: str) -> str:
    if not rule:
        return ""
    for prefix in (">=", "<=", ">", "<", "==", "!="):
        if rule.startswith(prefix):
            return f"{prefix}{rule[len(prefix):]}"
    return rule[:12]


def build_model(requirement: Any) -> WhiteboxModel:
    """
    从 RequirementItem.structured_fields 构建状态机模型。

    状态机结构（顺序拼接）：
    S_INIT
      → 第1个 input_field 的 VALID / INVALID
         → 第2个 input_field 的 VALID / INVALID（从第1个 VALID 出发）
            → data_ranges 的 OK / VIOLATE（从对应字段的 VALID 出发）
               → conditions 的 SUCCESS / FAIL（从前一个 FAIL/VIOLATE 出发，链式）
                  → FINAL_SUCCESS / FINAL_FAIL
    """
    req_id = requirement.req_id
    sf = requirement.structured_fields or {}

    states: List[State] = []
    events: List[Event] = []
    transitions: List[Transition] = []

    # 初始状态
    init_state = State(id="S_INIT", name="初始状态", description="请求未发起", is_initial=True)
    states.append(init_state)

    # ---- 按 input_fields 建模 ----
    # 每个字段从"前一个字段的 VALID 状态"出发；第一个从 S_INIT 出发
    # 关键修复：在 extend 之前确定 prev_src，避免自环 bug
    field_valid_state_map: Dict[str, str] = {}
    prev_src = init_state.id  # 链式起点

    for f in sf.get("input_fields", []):
        fname = f.get("name", "unknown")
        ftype = f.get("type", "string")

        valid_state = State(
            id=f"S_{fname.upper()}_VALID",
            name=f"{fname}有效",
            description=f"字段 {fname} 输入合法（类型={ftype}）",
        )
        invalid_state = State(
            id=f"S_{fname.upper()}_INVALID",
            name=f"{fname}无效",
            description=f"字段 {fname} 输入非法（缺失或类型错误）",
        )

        valid_event = Event(id=f"E_{fname.upper()}_VALID", name="输入合法", field=fname,
                            condition=f"type({fname}) == {ftype}")
        invalid_event = Event(id=f"E_{fname.upper()}_INVALID", name="输入非法", field=fname,
                              condition=f"type({fname}) != {ftype} or missing")
        events.extend([valid_event, invalid_event])

        # 先确定源，再把状态加进列表（防止 _last_valid_state 找到自己）
        current_src = prev_src
        states.extend([valid_state, invalid_state])
        field_valid_state_map[fname] = valid_state.id

        transitions.extend([
            Transition(id=str(uuid.uuid4()), from_state=current_src, to_state=valid_state.id,
                       event_id=valid_event.id, guard=f"type({fname}) == {ftype}"),
            Transition(id=str(uuid.uuid4()), from_state=current_src, to_state=invalid_state.id,
                       event_id=invalid_event.id, guard=f"not type({fname}) == {ftype}"),
        ])

        # 下一个字段从当前字段的 VALID 状态出发（链式）
        prev_src = valid_state.id

    # ---- 按 data_ranges 建模边界状态 ----
    for r in sf.get("data_ranges", []):
        fname = r.get("field", "")
        rule = r.get("rule", "")
        valid_src = field_valid_state_map.get(fname, init_state.id)

        ok_state = State(id=f"S_{fname.upper()}_OK", name=f"{fname}在边界内",
                          description=f"字段 {fname} 满足规则 {rule}")
        violate_state = State(id=f"S_{fname.upper()}_VIOLATE", name=f"{fname}越界",
                               description=f"字段 {fname} 违反规则 {rule}")
        states.extend([ok_state, violate_state])

        ok_event = Event(id=f"E_{fname.upper()}_OK", name=f"满足{_range_short(rule)}",
                          field=fname, condition=rule)
        violate_event = Event(id=f"E_{fname.upper()}_VIOLATE", name=f"违反{_range_short(rule)}",
                               field=fname, condition=f"not ({rule})")
        events.extend([ok_event, violate_event])

        transitions.extend([
            Transition(id=str(uuid.uuid4()), from_state=valid_src, to_state=ok_state.id,
                       event_id=ok_event.id, guard=rule),
            Transition(id=str(uuid.uuid4()), from_state=valid_src, to_state=violate_state.id,
                       event_id=violate_event.id, guard=f"not ({rule})"),
        ])

    # ---- 按 conditions 建模条件分支 ----
    # 条件链式依赖：条件1的 FAIL 出发 → 条件2；条件2的 FAIL 出发 → 条件3
    # 起点：用最后一个 data_range 的 VIOLATE 状态（代表"字段有异常"触发条件检查）
    #       如果没有 data_ranges，则用最后一个字段的 INVALID 状态
    conditions = sf.get("conditions", [])
    if conditions:
        # 找 conditions 的起点
        cond_src = _find_conditions_start(states, sf)

        for idx, c in enumerate(conditions, start=1):
            if_part = c.get("if", "")
            then_part = c.get("then", "")

            cond_event = Event(id=f"E_COND_{idx}", name=f"条件{idx}", field="condition",
                                condition=if_part)
            events.append(cond_event)

            success_state = State(id=f"S_COND_{idx}_SUCCESS", name=f"条件{idx}成立",
                                   description=then_part)
            fail_state = State(id=f"S_COND_{idx}_FAIL", name=f"条件{idx}不成立",
                                description="返回错误响应")
            states.extend([success_state, fail_state])

            transitions.extend([
                Transition(id=str(uuid.uuid4()), from_state=cond_src, to_state=success_state.id,
                           event_id=cond_event.id, guard=if_part, action=then_part),
                Transition(id=str(uuid.uuid4()), from_state=cond_src, to_state=fail_state.id,
                           event_id=cond_event.id, guard=f"not ({if_part})", action="HTTP 4xx 错误"),
            ])

            # 下一个条件从当前条件的 FAIL 出发（"不满足条件1，继续检查条件2"）
            cond_src = fail_state.id

    # ---- 终态 ----
    final_success = State(id="S_FINAL_SUCCESS", name="测试通过",
                           description="响应符合预期", is_final=True)
    final_fail    = State(id="S_FINAL_FAIL",    name="测试失败",
                           description="响应不符合预期", is_final=True)
    states.extend([final_success, final_fail])

    # 所有条件成功/失败状态连接到终态
    for s in states:
        if "SUCCESS" in s.id and s.id != final_success.id:
            transitions.append(Transition(
                id=str(uuid.uuid4()), from_state=s.id, to_state=final_success.id,
                event_id="", guard="", action="比对预期与实际"))
        elif "FAIL" in s.id and s.id != final_fail.id:
            transitions.append(Transition(
                id=str(uuid.uuid4()), from_state=s.id, to_state=final_fail.id,
                event_id="", guard="", action="比对预期与实际"))

    coverage_hints = {
        "state_count": len(states),
        "transition_count": len(transitions),
        "event_count": len(events),
        "input_fields": [f.get("name") for f in sf.get("input_fields", [])],
        "data_ranges": sf.get("data_ranges", []),
        "conditions": sf.get("conditions", []),
    }

    return WhiteboxModel(
        req_id=req_id,
        states=states,
        transitions=transitions,
        events=events,
        coverage_hints=coverage_hints,
    )


def _find_conditions_start(states: List[State], sf: Dict[str, Any]) -> str:
    """
    找 conditions 链的起点。
    优先顺序：最后一个字段的 INVALID 状态（代表字段验证失败入口）。
    如果有 data_ranges，用最后一个 data_range 的 VIOLATE 状态。
    """
    # 优先用最后一个 VIOLATE 状态（边界违反 → 进入条件检查）
    for s in reversed(states):
        if "_VIOLATE" in s.id:
            return s.id
    # 其次用最后一个 INVALID 状态
    for s in reversed(states):
        if "_INVALID" in s.id:
            return s.id
    # 退化到 S_INIT
    return "S_INIT"
