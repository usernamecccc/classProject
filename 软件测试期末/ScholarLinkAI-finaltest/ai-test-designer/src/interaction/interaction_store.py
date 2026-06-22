"""interaction_store.py – 内存状态管理（FR 3.0 交互式确认）

每个"会话"对应一个 session_id，存储：
  - requirement     : RequirementItem（结构化需求）
  - coverage_items  : List[dict]（覆盖项，可被用户增删改）
  - cases           : List[TestCase]（生成的测试用例，可被用户增删改）
  - confirmed       : bool（用户是否已最终确认）
  - edit_stats      : 记录交互操作次数（用于 batch_summary）
"""
from __future__ import annotations

import uuid
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional

from schemas import RequirementItem, TestCase


@dataclass
class InteractionSession:
    session_id: str
    requirement: RequirementItem
    coverage_items: List[Dict[str, Any]] = field(default_factory=list)
    cases: List[Dict[str, Any]] = field(default_factory=list)   # TestCase.to_dict()
    confirmed: bool = False
    coverage_edit_count: int = 0
    case_edit_count: int = 0


# 全局内存存储（进程内有效；生产环境可替换为 Redis/DB）
_STORE: Dict[str, InteractionSession] = {}


# ---------------------------------------------------------------------------
# Session lifecycle
# ---------------------------------------------------------------------------

def create_session(requirement: RequirementItem) -> str:
    """创建一个新的交互会话，返回 session_id。"""
    sid = str(uuid.uuid4())
    _STORE[sid] = InteractionSession(session_id=sid, requirement=requirement)
    return sid


def get_session(session_id: str) -> InteractionSession:
    if session_id not in _STORE:
        raise KeyError(f"Session not found: {session_id}")
    return _STORE[session_id]


def delete_session(session_id: str) -> None:
    _STORE.pop(session_id, None)


# ---------------------------------------------------------------------------
# Coverage items CRUD
# ---------------------------------------------------------------------------

def set_coverage_items(session_id: str, items: List[Dict[str, Any]]) -> None:
    """替换整个覆盖项列表（初始化时调用）。"""
    sess = get_session(session_id)
    sess.coverage_items = list(items)


def add_coverage_item(session_id: str, item: Dict[str, Any]) -> Dict[str, Any]:
    """追加一条覆盖项，自动分配 id，返回新条目。"""
    sess = get_session(session_id)
    item = dict(item)
    item["id"] = str(uuid.uuid4())
    sess.coverage_items.append(item)
    sess.coverage_edit_count += 1
    return item


def update_coverage_item(session_id: str, item_id: str, patch: Dict[str, Any]) -> Dict[str, Any]:
    """就地更新指定覆盖项字段。"""
    sess = get_session(session_id)
    for ci in sess.coverage_items:
        if ci.get("id") == item_id:
            ci.update(patch)
            sess.coverage_edit_count += 1
            return ci
    raise KeyError(f"Coverage item not found: {item_id}")


def delete_coverage_item(session_id: str, item_id: str) -> None:
    sess = get_session(session_id)
    before = len(sess.coverage_items)
    sess.coverage_items = [ci for ci in sess.coverage_items if ci.get("id") != item_id]
    if len(sess.coverage_items) == before:
        raise KeyError(f"Coverage item not found: {item_id}")
    sess.coverage_edit_count += 1


# ---------------------------------------------------------------------------
# Test cases CRUD
# ---------------------------------------------------------------------------

def set_cases(session_id: str, cases: List[TestCase], merge: bool = True) -> None:
    """
    设置用例列表。

    - merge=True（默认）：保留用户手动新增的用例（generation_source='manual'），
      只替换 LLM 生成的用例，避免用户编辑在重新生成后丢失。
    - merge=False：替换整个列表（清空所有用例）。
    """
    sess = get_session(session_id)
    new_dicts = [c.to_dict() for c in cases]
    if merge:
        # 保留用户手动用例，替换 LLM 生成用例
        manual = [c for c in sess.cases if c.get("generation_source") == "manual"]
        sess.cases = manual + new_dicts
    else:
        sess.cases = new_dicts


def add_case(session_id: str, case_dict: Dict[str, Any]) -> Dict[str, Any]:
    """追加一条用户手动新增的用例。"""
    sess = get_session(session_id)
    case_dict = dict(case_dict)
    if not case_dict.get("case_id"):
        case_dict["case_id"] = f"TC-MANUAL-{str(uuid.uuid4())[:8].upper()}"
    case_dict["generation_source"] = "manual"
    sess.cases.append(case_dict)
    sess.case_edit_count += 1
    return case_dict


def update_case(session_id: str, case_id: str, patch: Dict[str, Any]) -> Dict[str, Any]:
    sess = get_session(session_id)
    for c in sess.cases:
        if c.get("case_id") == case_id:
            c.update(patch)
            sess.case_edit_count += 1
            return c
    raise KeyError(f"Case not found: {case_id}")


def delete_case(session_id: str, case_id: str) -> None:
    sess = get_session(session_id)
    before = len(sess.cases)
    sess.cases = [c for c in sess.cases if c.get("case_id") != case_id]
    if len(sess.cases) == before:
        raise KeyError(f"Case not found: {case_id}")
    sess.case_edit_count += 1


# ---------------------------------------------------------------------------
# Requirement update
# ---------------------------------------------------------------------------

def update_requirement(session_id: str, patch: Dict[str, Any]) -> RequirementItem:
    """更新需求字段（如 endpoint_template、method 等）。"""
    sess = get_session(session_id)
    req = sess.requirement
    for key, val in patch.items():
        if hasattr(req, key):
            setattr(req, key, val)
    return req


# ---------------------------------------------------------------------------
# Confirm & export helpers
# ---------------------------------------------------------------------------

def confirm_session(session_id: str) -> InteractionSession:
    sess = get_session(session_id)
    sess.confirmed = True
    return sess


def session_to_dict(session_id: str) -> Dict[str, Any]:
    sess = get_session(session_id)
    return {
        "session_id": sess.session_id,
        "req_id": sess.requirement.req_id,
        "confirmed": sess.confirmed,
        "coverage_items": sess.coverage_items,
        "cases": sess.cases,
        "edit_stats": {
            "coverage_edit_count": sess.coverage_edit_count,
            "case_edit_count": sess.case_edit_count,
        },
    }
