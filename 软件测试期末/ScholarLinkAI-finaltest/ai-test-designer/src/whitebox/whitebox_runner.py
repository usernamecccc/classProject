"""whitebox_runner.py – FR 4.0 统一调度器"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from schemas import RequirementItem

from .coverage_policy import get_coverage_requirement, SUPPORTED_CRITERIA
from .model_builder import build_model
from .sequence_optimizer import generate_sequences, optimize_sequences


def run_whitebox(
    requirement: RequirementItem,
    criterion: str = "state_coverage",
    output_dir: str = "",
    optimize: bool = True,
) -> Dict[str, Any]:
    """
    运行白盒测试完整流程。

    Args:
        requirement: 结构化需求对象。
        criterion: 覆盖准则，默认为 state_coverage。
                   可选：state_coverage / transition_coverage / critical_path。
        output_dir: 结果输出目录。
        optimize: 是否执行序列优化（去重 + 前缀合并）。

    Returns:
        {
            "whitebox_model.json": 路径,
            "whitebox_sequences.json": 路径,
            "whitebox_coverage.json": 路径,
            "whitebox_summary.json": 路径,
            "coverage_stats": {...},
            "optimization_report": {...}
        }
    """
    if criterion not in SUPPORTED_CRITERIA:
        raise ValueError(f"Unsupported criterion: {criterion}. Available: {list(SUPPORTED_CRITERIA.keys())}")

    # 1. 状态建模
    model = build_model(requirement)
    model_dict = model.to_dict()

    # 2. 覆盖准则
    coverage_req = get_coverage_requirement(model, criterion=criterion)

    # 3. 生成序列
    raw_sequences = generate_sequences(model, coverage_req)

    # 4. 优化
    optimization_report: Dict[str, Any] = {}
    if optimize:
        raw_sequences, report = optimize_sequences(raw_sequences)
        optimization_report = report.to_dict()

    seq_list = [s.to_dict() for s in raw_sequences]

    # 5. 覆盖率统计
    all_states = {s.id for s in model.states}
    all_trans  = {t.id for t in model.transitions}
    covered_states = set()
    covered_trans  = set()
    for s in raw_sequences:
        covered_states.update(s.covered_states)
        covered_trans.update(s.covered_transitions)

    state_cov  = len(covered_states & all_states) / len(all_states) if all_states else 0.0
    trans_cov  = len(covered_trans & all_trans)  / len(all_trans)  if all_trans  else 0.0
    not_covered_states = all_states - covered_states
    not_covered_trans   = all_trans - covered_trans

    coverage_stats = {
        "criterion": criterion,
        "state_coverage_rate": round(state_cov * 100, 2),
        "transition_coverage_rate": round(trans_cov * 100, 2),
        "total_sequences": len(raw_sequences),
        "total_steps": sum(len(s.steps) for s in raw_sequences),
        "not_covered_states": list(not_covered_states),
        "not_covered_transitions": list(not_covered_trans),
    }

    # 6. 输出文件
    result: Dict[str, Any] = {
        "coverage_stats": coverage_stats,
        "_model_dict": model_dict,  # 供 server 提取 transitions，不写文件
    }
    if output_dir:
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)

        model_path = out / "whitebox_model.json"
        model_path.write_text(json.dumps(model_dict, ensure_ascii=False, indent=2), encoding="utf-8")
        result["whitebox_model_json"] = str(model_path)

        seq_path = out / "whitebox_sequences.json"
        seq_path.write_text(json.dumps({
            "req_id": requirement.req_id,
            "criterion": criterion,
            "sequences": seq_list,
            "optimized": optimize,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        result["whitebox_sequences_json"] = str(seq_path)

        cov_path = out / "whitebox_coverage.json"
        cov_path.write_text(json.dumps({
            "req_id": requirement.req_id,
            "criterion": criterion,
            **coverage_stats,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        result["whitebox_coverage_json"] = str(cov_path)

        summary_path = out / "whitebox_summary.json"
        summary_path.write_text(json.dumps({
            "req_id": requirement.req_id,
            "criterion": criterion,
            "total_states": len(all_states),
            "total_transitions": len(all_trans),
            "total_events": len(model.events),
            "total_sequences": len(raw_sequences),
            "total_steps_before_opt": optimization_report.get("before_steps", sum(len(s.steps) for s in raw_sequences)),
            "total_steps_after_opt": optimization_report.get("after_steps", sum(len(s.steps) for s in raw_sequences)),
            "optimization": optimization_report,
            "model_summary": {
                "state_count": len(model.states),
                "transition_count": len(model.transitions),
                "event_count": len(model.events),
            },
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        result["whitebox_summary_json"] = str(summary_path)

    result["sequences"] = seq_list
    result["optimization_report"] = optimization_report
    return result
