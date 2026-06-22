"""sequence_optimizer.py – FR 4.0 序列优化层

给定状态机模型 + 覆盖准则 → 生成满足覆盖目标的最优测试序列。
优化策略：
  1. 路径前缀复用（相同前缀合并）
  2. 去重（相同路径只保留一条）
  3. 保底（确保终态至少1条）
"""
from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple

from .coverage_policy import CoverageRequirement, WhiteboxModel


@dataclass
class TestSequence:
    """一条测试序列。"""
    sequence_id: str
    steps: List[str]          # 状态ID 序列
    covered_states: Set[str] = field(default_factory=set)
    covered_transitions: Set[str] = field(default_factory=set)
    description: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "sequence_id": self.sequence_id,
            "steps": self.steps,
            "covered_states": list(self.covered_states),
            "covered_transitions": list(self.covered_transitions),
            "description": self.description,
        }


@dataclass
class OptimizationReport:
    before_count: int
    after_count: int
    before_steps: int
    after_steps: int
    removed_reasons: List[str] = field(default_factory=list)
    dedup_count: int = 0
    prefix_merge_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            # 前端用的字段名
            "before_sequences": self.before_count,
            "after_sequences": self.after_count,
            "before_steps": self.before_steps,
            "after_steps": self.after_steps,
            "sequences_reduced": max(0, self.before_count - self.after_count),
            "steps_reduced": max(0, self.before_steps - self.after_steps),
            # 调试字段
            "before_count": self.before_count,
            "after_count": self.after_count,
            "removed_reasons": self.removed_reasons,
            "dedup_count": self.dedup_count,
            "prefix_merge_count": self.prefix_merge_count,
        }


# ---------------------------------------------------------------------------
# 图工具：BFS 找最短路径（返回 状态列表 + 经过的迁移列表）
# ---------------------------------------------------------------------------

def _bfs_path(
    src: str,
    dst: str,
    adj: Dict[str, List[Any]],
) -> Tuple[List[str], List[str]]:
    """
    BFS 在迁移图中找 src → dst 的最短路径。
    返回 (state_path, transition_ids)，如果不可达则返回 ([src, dst], [])。
    """
    if src == dst:
        return [src], []
    queue: deque = deque([(src, [src], [])])
    visited: Set[str] = {src}
    while queue:
        cur, state_path, trans_path = queue.popleft()
        for t in adj.get(cur, []):
            nxt = t.to_state
            new_trans = trans_path + [t.id]
            new_states = state_path + [nxt]
            if nxt == dst:
                return new_states, new_trans
            if nxt not in visited:
                visited.add(nxt)
                queue.append((nxt, new_states, new_trans))
    # 不可达：返回空路径标记（不再用假两步路径）
    return [], []


def _bfs_path_through_transition(
    src: str,
    target_trans_id: str,
    adj: Dict[str, List[Any]],
    model: WhiteboxModel,
) -> Tuple[List[str], List[str]]:
    """
    BFS 找一条从 src 出发、经过指定迁移的最短路径。
    返回 (state_path, transition_ids)。
    """
    target_trans = next((t for t in model.transitions if t.id == target_trans_id), None)
    if not target_trans:
        return [], []

    # 先找 src → target_trans.from_state
    pre_states, pre_trans = _bfs_path(src, target_trans.from_state, adj)
    if not pre_states and target_trans.from_state != src:
        return [], []  # 不可达

    # 加上这条迁移本身
    if pre_states:
        full_states = pre_states + [target_trans.to_state]
        full_trans = pre_trans + [target_trans.id]
    else:
        full_states = [src, target_trans.to_state]
        full_trans = [target_trans.id]

    return full_states, full_trans


# ---------------------------------------------------------------------------
# Core generator
# ---------------------------------------------------------------------------

def generate_sequences(
    model: WhiteboxModel,
    coverage_req: CoverageRequirement,
) -> List[TestSequence]:
    """
    贪心生成覆盖目标所需的测试序列集。
    对每个未覆盖目标，用真实 BFS 找路径，不再使用假两步路径。
    """
    sequences: List[TestSequence] = []
    covered_states: Set[str] = set()
    covered_trans: Set[str] = set()
    seq_counter = 1

    # 初始状态
    init_state = next((s.id for s in model.states if s.is_initial), None)
    if not init_state:
        init_state = model.states[0].id if model.states else "S_INIT"

    # 构建迁移邻接表 from_state → [Transition]
    adj: Dict[str, List[Any]] = defaultdict(list)
    for t in model.transitions:
        adj[t.from_state].append(t)

    def _make_seq(state_path: List[str], trans_path: List[str], desc: str) -> Optional[TestSequence]:
        if not state_path:
            return None
        nonlocal seq_counter
        seq = TestSequence(
            sequence_id=f"WBS-{seq_counter:03d}",
            steps=state_path,
            covered_states=set(state_path),
            covered_transitions=set(trans_path),
            description=desc,
        )
        seq_counter += 1
        covered_states.update(state_path)
        covered_trans.update(trans_path)
        return seq

    # ---- 1. 先覆盖 target_transitions（迁移覆盖 / 关键路径模式）----
    for trans_id in sorted(coverage_req.target_transitions):
        if trans_id in covered_trans:
            continue
        state_path, trans_path = _bfs_path_through_transition(init_state, trans_id, adj, model)
        seq = _make_seq(state_path, trans_path, f"覆盖迁移 {trans_id}")
        if seq:
            sequences.append(seq)

    # ---- 2. 再覆盖 target_states（state_coverage 模式）----
    for state_id in sorted(coverage_req.target_states):
        if state_id in covered_states:
            continue
        state_path, trans_path = _bfs_path(init_state, state_id, adj)
        seq = _make_seq(state_path, trans_path, f"覆盖状态 {state_id}")
        if seq:
            sequences.append(seq)

    # ---- 3. 保底：终态 FINAL_SUCCESS / FINAL_FAIL 至少各一条完整路径 ----
    for final_id in ("S_FINAL_SUCCESS", "S_FINAL_FAIL"):
        if final_id in covered_states:
            continue
        # 找最近的 SUCCESS / FAIL 类状态中间节点，再延伸到终态
        state_path, trans_path = _bfs_path(init_state, final_id, adj)
        seq = _make_seq(state_path, trans_path, f"保底路径 → {final_id}")
        if seq:
            sequences.append(seq)

    # ---- 4. 如果完全没有任何路径（空图），退化为每个状态单步 ----
    if not sequences:
        for s in model.states:
            seq = TestSequence(
                sequence_id=f"WBS-{seq_counter:03d}",
                steps=[s.id],
                covered_states={s.id},
                covered_transitions=set(),
                description=f"单状态路径 {s.id}",
            )
            sequences.append(seq)
            seq_counter += 1

    return sequences


# ---------------------------------------------------------------------------
# Optimization
# ---------------------------------------------------------------------------

def optimize_sequences(sequences: List[TestSequence]) -> tuple[List[TestSequence], OptimizationReport]:
    """
    优化序列集：
    1. 去重（相同 step 列表只保留一条）
    2. 前缀复用（短序列是长序列的前缀则吸收）
    """
    before_count = len(sequences)
    before_steps = sum(len(s.steps) for s in sequences)
    removed_reasons: List[str] = []

    # 1. 去重：按 steps 元组去重
    seen: Set[tuple] = set()
    unique: List[TestSequence] = []
    for s in sequences:
        key = tuple(s.steps)
        if key in seen:
            removed_reasons.append(f"去重：{s.sequence_id} 与已有序列步骤完全相同")
            continue
        seen.add(key)
        unique.append(s)

    dedup_count = before_count - len(unique)

    # 2. 前缀复用：把短序列（是长序列前缀）合并进长序列
    skip: Set[int] = set()
    # 从短到长排序，优先把短的合并进长的
    sorted_by_len = sorted(range(len(unique)), key=lambda i: len(unique[i].steps))
    for idx_i, i in enumerate(sorted_by_len):
        if i in skip:
            continue
        si = unique[i]
        for j in sorted_by_len[idx_i + 1:]:
            if j in skip:
                continue
            sj = unique[j]
            # si 是 sj 的前缀 → si 可被 sj 吸收
            if len(si.steps) <= len(sj.steps) and sj.steps[:len(si.steps)] == si.steps:
                sj.covered_states.update(si.covered_states)
                sj.covered_transitions.update(si.covered_transitions)
                sj.description += f" | 合并 {si.sequence_id}"
                removed_reasons.append(f"前缀合并：{si.sequence_id} 被 {sj.sequence_id} 吸收")
                skip.add(i)
                break

    merged: List[TestSequence] = [unique[i] for i in range(len(unique)) if i not in skip]

    after_count = len(merged)
    after_steps = sum(len(s.steps) for s in merged)

    report = OptimizationReport(
        before_count=before_count,
        after_count=after_count,
        before_steps=before_steps,
        after_steps=after_steps,
        removed_reasons=removed_reasons,
        dedup_count=dedup_count,
        prefix_merge_count=before_count - dedup_count - after_count,
    )

    return merged, report
