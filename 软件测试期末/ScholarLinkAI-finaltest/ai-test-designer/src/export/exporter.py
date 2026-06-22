from __future__ import annotations

import csv
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from schemas import ExecutionResult, RequirementItem, RiskAssessment, TestCase, TestSuite


def _generate_suite(cases: List[TestCase], req_id: str) -> TestSuite:
    """根据测试用例生成测试套件"""
    case_ids = [c.case_id for c in cases]
    priorities = [c.priority for c in cases]
    suite_priority = "high" if "high" in priorities else ("medium" if "medium" in priorities else "low")
    
    return TestSuite(
        suite_id=f"SUITE-{req_id}-{datetime.now().strftime('%Y%m%d%H%M%S')}",
        suite_name=f"Test Suite for {req_id}",
        req_id=req_id,
        case_ids=case_ids,
        case_count=len(case_ids),
        execution_order=1,
        priority=suite_priority,
        description=f"Auto-generated test suite for requirement {req_id}",
        created_at=datetime.now().isoformat(),
    )


def export_artifacts(
    output_dir: str,
    requirement: RequirementItem,
    risk: RiskAssessment,
    cases: List[TestCase],
    results: List[ExecutionResult],
    llm_summary: Optional[Dict[str, Any]] = None,
) -> Dict[str, str]:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    cases_json = out / "test_cases.json"
    results_csv = out / "test_results.csv"
    summary_json = out / "summary.json"
    
    # FR 6.0 新增文件
    suite_json = out / "test_suite.json"
    risk_json = out / "risk_report.json"
    cases_import_csv = out / "test_cases_import.csv"
    suite_import_csv = out / "test_suite_import.csv"
    risk_import_csv = out / "risk_import.csv"

    # 导出测试用例 JSON
    with cases_json.open("w", encoding="utf-8") as f:
        json.dump(
            {
                "requirement": requirement.to_dict(),
                "risk": risk.to_dict(),
                "test_cases": [c.to_dict() for c in cases],
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    # 导出执行结果 CSV
    with results_csv.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "case_id",
                "technique",
                "priority",
                "generation_source",
                "llm_trace_id",
                "request_params",
                "expected_http",
                "expected_status",
                "actual_http",
                "pass_fail",
                "mismatch_reason",
            ],
        )
        writer.writeheader()
        result_map = {r.case_id: r for r in results}
        for case in cases:
            hit = result_map.get(case.case_id)
            writer.writerow(
                {
                    "case_id": case.case_id,
                    "technique": case.technique,
                    "priority": case.priority,
                    "generation_source": case.generation_source,
                    "llm_trace_id": case.llm_trace_id,
                    "request_params": json.dumps(
                        {
                            "method": case.method,
                            "endpoint_template": case.endpoint_template,
                            "path_params": case.path_params,
                            "query_params": case.query_params,
                            "body": case.body,
                            "headers": case.headers,
                        },
                        ensure_ascii=False,
                    ),
                    "expected_http": case.expected_http,
                    "expected_status": case.expected_status,
                    "actual_http": hit.actual_http if hit else "",
                    "pass_fail": hit.pass_fail if hit else False,
                    "mismatch_reason": hit.mismatch_reason if hit else "未执行",
                }
            )

    total = len(results)
    passed = sum(1 for r in results if r.pass_fail)
    failed = total - passed
    by_technique = Counter(c.technique for c in cases)
    fail_reasons = Counter(r.mismatch_reason for r in results if not r.pass_fail and r.mismatch_reason)

    # 导出汇总 JSON
    with summary_json.open("w", encoding="utf-8") as f:
        json.dump(
            {
                "req_id": requirement.req_id,
                "total_cases": len(cases),
                "executed_cases": total,
                "passed": passed,
                "failed": failed,
                "pass_rate": (passed / total) if total else 0.0,
                "coverage": {
                    "techniques": dict(by_technique),
                },
                "llm": llm_summary or {},
                "top_fail_reasons": dict(fail_reasons),
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    # FR 6.0: 导出测试套件 JSON
    suite = _generate_suite(cases, requirement.req_id)
    with suite_json.open("w", encoding="utf-8") as f:
        json.dump(
            {
                "suite": suite.to_dict(),
                "requirement_ref": requirement.req_id,
                "generated_at": datetime.now().isoformat(),
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    # FR 6.0: 导出风险报告 JSON
    with risk_json.open("w", encoding="utf-8") as f:
        json.dump(
            {
                "req_id": risk.req_id,
                "score": risk.score,
                "priority": risk.priority,
                "likelihood": risk.likelihood,
                "impact": risk.impact,
                "complexity": risk.complexity,
                "rationale": risk.rationale,
                "generated_at": datetime.now().isoformat(),
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    # FR 6.0: 导出测试用例 CSV 导入模板
    with cases_import_csv.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "case_id",
                "req_id",
                "technique",
                "priority",
                "pass_fail",
                "name",
                "method",
                "endpoint_template",
            ],
        )
        writer.writeheader()
        result_map = {r.case_id: r for r in results}
        for case in cases:
            hit = result_map.get(case.case_id)
            writer.writerow(
                {
                    "case_id": case.case_id,
                    "req_id": case.req_id,
                    "technique": case.technique,
                    "priority": case.priority,
                    "pass_fail": hit.pass_fail if hit else "未执行",
                    "name": case.name,
                    "method": case.method,
                    "endpoint_template": case.endpoint_template,
                }
            )

    # FR 6.0: 导出测试套件 CSV 导入模板
    with suite_import_csv.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "suite_id",
                "suite_name",
                "case_count",
                "execution_order",
                "priority",
                "req_id",
            ],
        )
        writer.writeheader()
        writer.writerow(
            {
                "suite_id": suite.suite_id,
                "suite_name": suite.suite_name,
                "case_count": suite.case_count,
                "execution_order": suite.execution_order,
                "priority": suite.priority,
                "req_id": suite.req_id,
            }
        )

    # FR 6.0: 导出风险评分 CSV 导入模板
    with risk_import_csv.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "req_id",
                "score",
                "priority",
                "likelihood",
                "impact",
                "complexity",
                "rationale",
            ],
        )
        writer.writeheader()
        writer.writerow(
            {
                "req_id": risk.req_id,
                "score": risk.score,
                "priority": risk.priority,
                "likelihood": risk.likelihood,
                "impact": risk.impact,
                "complexity": risk.complexity,
                "rationale": "; ".join(risk.rationale),
            }
        )

    return {
        "test_cases_json": str(cases_json),
        "test_results_csv": str(results_csv),
        "summary_json": str(summary_json),
        "test_suite_json": str(suite_json),
        "risk_report_json": str(risk_json),
        "test_cases_import_csv": str(cases_import_csv),
        "test_suite_import_csv": str(suite_import_csv),
        "risk_import_csv": str(risk_import_csv),
    }


def export_batch_summary(
    output_dir: str,
    requirement_reports: List[Dict[str, Any]],
    failure_map: Dict[str, str],
    llm_summary: Optional[Dict[str, Any]] = None,
) -> Dict[str, str]:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    batch_summary_json = out / "batch_summary.json"

    technique_counter: Counter[str] = Counter()
    req_pass_rates: Dict[str, float] = {}
    
    # FR 6.0: 新增套件和风险统计
    suite_stats: Dict[str, int] = {"total_suites": 0, "total_cases_in_suites": 0}
    risk_stats: Dict[str, int] = {"high": 0, "medium": 0, "low": 0}
    risk_scores: Dict[str, int] = {}

    for rep in requirement_reports:
        req_id = str(rep.get("requirement_id", "unknown"))
        req_pass_rates[req_id] = float(rep.get("pass_rate", 0.0))

        req_summary_path = rep.get("exports", {}).get("summary_json")
        if req_summary_path and Path(req_summary_path).exists():
            try:
                summary = json.loads(Path(req_summary_path).read_text(encoding="utf-8"))
                technique_counter.update((summary.get("coverage") or {}).get("techniques") or {})
            except Exception:
                pass
        
        # FR 6.0: 读取套件统计
        suite_path = rep.get("exports", {}).get("test_suite_json")
        if suite_path and Path(suite_path).exists():
            try:
                suite_data = json.loads(Path(suite_path).read_text(encoding="utf-8"))
                suite = suite_data.get("suite", {})
                suite_stats["total_suites"] += 1
                suite_stats["total_cases_in_suites"] += suite.get("case_count", 0)
            except Exception:
                pass
        
        # FR 6.0: 读取风险统计
        risk_path = rep.get("exports", {}).get("risk_report_json")
        if risk_path and Path(risk_path).exists():
            try:
                risk_data = json.loads(Path(risk_path).read_text(encoding="utf-8"))
                risk_scores[req_id] = risk_data.get("score", 0)
                priority = risk_data.get("priority", "low")
                if priority in risk_stats:
                    risk_stats[priority] += 1
            except Exception:
                pass

    payload = {
        "total_requirements": len(requirement_reports) + len(failure_map),
        "succeeded": len(requirement_reports),
        "failed": len(failure_map),
        "requirement_pass_rates": req_pass_rates,
        "failed_requirement_reasons": failure_map,
        "coverage": {"techniques": dict(technique_counter)},
        "llm": llm_summary or {},
        # FR 6.0: 新增套件和风险统计
        "suite_stats": suite_stats,
        "risk_stats": risk_stats,
        "risk_scores": risk_scores,
        "generated_at": datetime.now().isoformat(),
    }
    batch_summary_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"batch_summary_json": str(batch_summary_json)}

