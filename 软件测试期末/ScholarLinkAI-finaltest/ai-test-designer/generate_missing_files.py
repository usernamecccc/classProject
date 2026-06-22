#!/usr/bin/env python
"""
为现有需求目录生成缺失的FR6.0文件，所有数据完全基于test_cases.json：

数据来源说明：
- 测试用例数据：从test_cases.json的test_cases字段读取
- 执行结果：从test_cases.json中每个用例的pass_fail字段读取（如不存在则标记为"未执行"）
- 风险信息：从test_cases.json的risk字段读取（包含likelihood、impact、complexity、score、priority、rationale）

生成的文件：
- test_suite.json：测试套件信息（基于test_cases.json中的用例数据）
- risk_report.json：风险评估报告（直接使用test_cases.json中的risk字段）
- test_cases_import.csv：测试用例CSV导出（包含执行结果）
- test_suite_import.csv：测试套件CSV导出（包含执行统计）
- risk_import.csv：风险评分CSV导出（基于test_cases.json中的risk字段）
"""

import json
import os
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, asdict
from typing import List, Dict, Any


@dataclass
class TestSuite:
    suite_id: str
    suite_name: str
    req_id: str
    case_ids: List[str]
    case_count: int
    execution_order: int
    priority: str
    description: str
    created_at: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _generate_suite(cases: List[Dict], req_id: str) -> TestSuite:
    """生成测试套件，完全基于test_cases.json中的数据"""
    suite_id = f"{req_id}_SUITE_001"
    suite_name = f"{req_id} 功能测试套件"
    case_ids = [c["case_id"] for c in cases] if cases else []
    case_count = len(case_ids)
    
    # 确定优先级（完全基于test_cases.json中用例的priority字段）
    priorities = [c.get("priority", "medium") for c in cases]
    if "high" in priorities:
        priority = "high"
    elif "medium" in priorities:
        priority = "medium"
    else:
        priority = "low"
    
    # 统计通过/失败的用例数量（基于test_cases.json中的pass_fail字段）
    passed_count = sum(1 for c in cases if c.get("pass_fail") == "pass")
    failed_count = sum(1 for c in cases if c.get("pass_fail") == "fail")
    not_executed_count = case_count - passed_count - failed_count
    
    description = f"{req_id} 的完整功能测试套件，包含 {case_count} 个测试用例。"
    if passed_count > 0 or failed_count > 0:
        description += f" 已执行：{passed_count + failed_count} 个（通过：{passed_count}，失败：{failed_count}），未执行：{not_executed_count} 个。"
    
    return TestSuite(
        suite_id=suite_id,
        suite_name=suite_name,
        req_id=req_id,
        case_ids=case_ids,
        case_count=case_count,
        execution_order=1,
        priority=priority,
        description=description,
        created_at=datetime.now().isoformat()
    )


def _generate_risk_report(cases: List[Dict], req_id: str) -> Dict:
    """生成风险报告"""
    high_count = sum(1 for c in cases if c.get("priority") == "high")
    medium_count = sum(1 for c in cases if c.get("priority") == "medium")
    low_count = sum(1 for c in cases if c.get("priority") == "low")
    
    # 计算风险分数
    score = high_count * 3 + medium_count * 2 + low_count * 1
    
    # 确定优先级
    if score >= 10:
        priority = "high"
    elif score >= 5:
        priority = "medium"
    else:
        priority = "low"
    
    return {
        "req_id": req_id,
        "score": score,
        "priority": priority,
        "likelihood": "medium",
        "impact": "medium",
        "complexity": "medium",
        "rationale": [f"该需求有 {high_count} 个高优先级用例，风险评分为 {score}，需要重点测试。"],
        "generated_at": datetime.now().isoformat()
    }


def _generate_cases_csv(cases: List[Dict], req_id: str) -> str:
    """生成测试用例CSV，完全基于test_cases.json中的数据"""
    headers = [
        "case_id", "req_id", "technique", "priority",
        "pass_fail", "name", "method", "endpoint_template",
        "expected_http", "expected_status"
    ]
    
    lines = [",".join(headers)]
    
    for c in cases:
        # 从test_cases.json中获取执行结果，如果不存在则标记为未执行
        pass_fail = c.get("pass_fail", "未执行")
        
        row = [
            c.get("case_id", ""),
            req_id,
            c.get("technique", ""),
            c.get("priority", "medium"),
            pass_fail,
            c.get("name", ""),
            c.get("method", "GET"),
            c.get("endpoint_template", ""),
            str(c.get("expected_http", "")),
            c.get("expected_status", "")
        ]
        lines.append(",".join(row))
    
    return "\n".join(lines)


def _generate_suite_csv(suite: TestSuite, cases: List[Dict]) -> str:
    """生成测试套件CSV，完全基于test_cases.json中的数据"""
    # 统计执行结果（基于test_cases.json中的pass_fail字段）
    passed_count = sum(1 for c in cases if c.get("pass_fail") == "pass")
    failed_count = sum(1 for c in cases if c.get("pass_fail") == "fail")
    not_executed_count = len(cases) - passed_count - failed_count
    
    headers = [
        "suite_id", "suite_name", "case_count",
        "passed_count", "failed_count", "not_executed_count",
        "execution_order", "priority", "req_id"
    ]
    
    lines = [",".join(headers)]
    
    row = [
        suite.suite_id,
        suite.suite_name,
        str(suite.case_count),
        str(passed_count),
        str(failed_count),
        str(not_executed_count),
        str(suite.execution_order),
        suite.priority,
        suite.req_id
    ]
    lines.append(",".join(row))
    
    return "\n".join(lines)


def _generate_risk_csv(risk: Dict) -> str:
    """生成风险评分CSV"""
    headers = [
        "req_id", "score", "priority",
        "likelihood", "impact", "complexity", "rationale"
    ]
    
    lines = [",".join(headers)]
    row = [
        risk["req_id"],
        str(risk["score"]),
        risk["priority"],
        str(risk["likelihood"]),
        str(risk["impact"]),
        str(risk["complexity"]),
        risk["rationale"]
    ]
    lines.append(",".join(row))
    
    return "\n".join(lines)


def process_requirement(req_dir: Path):
    """处理单个需求目录"""
    req_id = req_dir.name
    print(f"\nProcessing {req_id}...")
    
    # 读取测试用例
    cases_file = req_dir / "test_cases.json"
    if not cases_file.exists():
        print(f"  Skipping: test_cases.json not found")
        return
    
    with cases_file.open("r", encoding="utf-8") as f:
        cases_data = json.load(f)
        cases = cases_data.get("test_cases", [])
    
    # 生成并保存 test_suite.json（覆盖旧文件）
    suite_file = req_dir / "test_suite.json"
    suite = _generate_suite(cases, req_id)
    with suite_file.open("w", encoding="utf-8") as f:
        json.dump({"suite": suite.to_dict()}, f, ensure_ascii=False, indent=2)
    print(f"  Created: test_suite.json")
    
    # 生成并保存 risk_report.json（优先使用已有的风险信息）
    risk_file = req_dir / "risk_report.json"
    
    # 优先从 test_cases.json 中读取已有的风险评估信息
    existing_risk = cases_data.get("risk", None)
    
    if existing_risk:
        # 使用已有的风险评估信息
        risk = existing_risk.copy()
        # 确保必要字段存在
        if "generated_at" not in risk:
            risk["generated_at"] = datetime.now().isoformat()
        print(f"  Created: risk_report.json (using existing risk data)")
    else:
        # 如果没有已有风险信息，生成新的
        risk = _generate_risk_report(cases, req_id)
        print(f"  Created: risk_report.json (generated)")
    
    with risk_file.open("w", encoding="utf-8") as f:
        json.dump({"risk": risk}, f, ensure_ascii=False, indent=2)
    
    # 生成并保存 test_cases_import.csv（覆盖旧文件）
    csv_cases_file = req_dir / "test_cases_import.csv"
    csv_content = _generate_cases_csv(cases, req_id)
    with csv_cases_file.open("w", encoding="utf-8-sig", newline="") as f:
        f.write(csv_content)
    print(f"  Created: test_cases_import.csv")
    
    # 生成并保存 test_suite_import.csv（覆盖旧文件）
    csv_suite_file = req_dir / "test_suite_import.csv"
    csv_content = _generate_suite_csv(suite, cases)
    with csv_suite_file.open("w", encoding="utf-8-sig", newline="") as f:
        f.write(csv_content)
    print(f"  Created: test_suite_import.csv")
    
    # 生成并保存 risk_import.csv（覆盖旧文件）
    csv_risk_file = req_dir / "risk_import.csv"
    risk_csv_data = {
        "req_id": risk["req_id"],
        "score": risk["score"],
        "priority": risk["priority"],
        "likelihood": risk["likelihood"],
        "impact": risk["impact"],
        "complexity": risk["complexity"],
        "rationale": "; ".join(risk["rationale"])
    }
    csv_content = _generate_risk_csv(risk_csv_data)
    with csv_risk_file.open("w", encoding="utf-8-sig", newline="") as f:
        f.write(csv_content)
    print(f"  Created: risk_import.csv")


def main():
    """主函数"""
    # 获取输出目录
    base_dir = Path(__file__).parent
    output_dir = base_dir / "data" / "outputs" / "requirements"
    
    if not output_dir.exists():
        print(f"Output directory not found: {output_dir}")
        return
    
    print("=" * 60)
    print("Generating missing FR6.0 files...")
    print("=" * 60)
    
    # 处理每个需求目录
    req_count = 0
    for req_dir in output_dir.iterdir():
        if req_dir.is_dir():
            process_requirement(req_dir)
            req_count += 1
    
    print("\n" + "=" * 60)
    print(f"Done! Processed {req_count} requirements.")
    print("=" * 60)


if __name__ == "__main__":
    main()
