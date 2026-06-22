"""coverage_extractor.py – 从 structured_fields 自动提取初始覆盖项"""
from __future__ import annotations

from typing import Any, Dict, List
import uuid

from schemas import RequirementItem


def extract_coverage_items(requirement: RequirementItem) -> List[Dict[str, Any]]:
    """
    基于 structured_fields 自动识别初始覆盖项列表。
    每条覆盖项格式：
    {
        "id": "<uuid>",
        "field": "字段名 or 条件描述",
        "dimension": "valid_class|invalid_class|boundary|condition",
        "description": "人类可读描述",
        "source": "auto"
    }
    """
    items: List[Dict[str, Any]] = []
    sf = requirement.structured_fields or {}

    # 1. input_fields -> valid + invalid 覆盖项
    # 如果 structured_fields 里没有 input_fields，从 requirement.inputs 兜底
    input_fields = sf.get("input_fields", [])
    if not input_fields and requirement.inputs:
        input_fields = [
            {"name": inp.name, "type": inp.type, "required": inp.required}
            for inp in requirement.inputs
        ]
    for f in input_fields:
        fname = f.get("name", "unknown")
        ftype = f.get("type", "string")
        required = f.get("required", True)

        items.append(_make_item(
            field=fname,
            dimension="valid_class",
            description=f"{fname}：有效输入（类型={ftype}, required={required}）",
        ))
        items.append(_make_item(
            field=fname,
            dimension="invalid_class",
            description=f"{fname}：无效输入（缺失或类型错误）",
        ))

    # 2. data_ranges -> boundary 覆盖项
    data_ranges = sf.get("data_ranges", [])
    if not data_ranges and requirement.constraints:
        # 从 constraints 推断 data_ranges
        for c in requirement.constraints:
            data_ranges.append({"field": "unknown", "rule": c})
    for r in data_ranges:
        fname = r.get("field", "unknown")
        rule = r.get("rule", "")
        items.append(_make_item(
            field=fname,
            dimension="boundary",
            description=f"{fname} 边界：规则 {rule}（下界、上界、越界）",
        ))

    # 3. conditions -> condition 覆盖项
    conditions = sf.get("conditions", [])
    if not conditions and requirement.expected_observable:
        # 从 expected_observable 推断 conditions
        for idx, obs in enumerate(requirement.expected_observable, start=1):
            conditions.append({"if": f"输入满足条件{idx}", "then": obs})
    for idx, c in enumerate(conditions, start=1):
        if_part = c.get("if", "")
        then_part = c.get("then", "")
        items.append(_make_item(
            field=f"condition_{idx}",
            dimension="condition",
            description=f"条件 {idx}：若 {if_part} → {then_part}",
        ))

    return items


def _make_item(field: str, dimension: str, description: str) -> Dict[str, Any]:
    return {
        "id": str(uuid.uuid4()),
        "field": field,
        "dimension": dimension,
        "description": description,
        "source": "auto",
    }
