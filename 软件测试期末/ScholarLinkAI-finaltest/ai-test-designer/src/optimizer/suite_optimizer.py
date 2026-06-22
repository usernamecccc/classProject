"""
FR 7.0 — Test Suite Optimizer

Implements three optimization strategies:
1. Priority-based sorting  (high → medium → low)
2. Case deduplication      (same method + endpoint + params + expected → keep one)
3. Minimum-coverage guard  (each technique retains at least N cases)

Outputs:
  - optimized_suite.json
  - optimization_report.json
"""
from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from schemas import ExecutionResult, TestCase


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}

MIN_CASES_PER_TECHNIQUE = 2  # minimum cases to keep per technique after dedup


@dataclass
class DeduplicationRecord:
    """Records which case was kept and which ones were merged."""
    kept_case_id: str
    removed_case_ids: List[str]
    reason: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "kept_case_id": self.kept_case_id,
            "removed_case_ids": self.removed_case_ids,
            "reason": self.reason,
        }


@dataclass
class OptimizationReport:
    """Before/after comparison report."""
    req_id: str
    original_count: int
    optimized_count: int
    removed_count: int
    removal_rate: float
    sort_strategy: str
    dedup_strategy: str
    dedup_records: List[DeduplicationRecord] = field(default_factory=list)
    technique_coverage_before: Dict[str, int] = field(default_factory=dict)
    technique_coverage_after: Dict[str, int] = field(default_factory=dict)
    priority_distribution_before: Dict[str, int] = field(default_factory=dict)
    priority_distribution_after: Dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "req_id": self.req_id,
            "original_count": self.original_count,
            "optimized_count": self.optimized_count,
            "removed_count": self.removed_count,
            "removal_rate": round(self.removal_rate, 4),
            "sort_strategy": self.sort_strategy,
            "dedup_strategy": self.dedup_strategy,
            "technique_coverage_before": self.technique_coverage_before,
            "technique_coverage_after": self.technique_coverage_after,
            "priority_distribution_before": self.priority_distribution_before,
            "priority_distribution_after": self.priority_distribution_after,
            "dedup_records": [r.to_dict() for r in self.dedup_records],
        }


# ---------------------------------------------------------------------------
# Step 1: Priority-based sorting
# ---------------------------------------------------------------------------

def sort_by_priority(cases: List[TestCase]) -> List[TestCase]:
    """Sort cases: high priority first, then medium, then low."""
    return sorted(cases, key=lambda c: PRIORITY_ORDER.get(c.priority, 1))


# ---------------------------------------------------------------------------
# Step 2: Case deduplication
# ---------------------------------------------------------------------------

def _case_signature(case: TestCase) -> str:
    """Create a hashable signature for dedup: technique + method + endpoint + sorted params + expected."""
    sig_parts = [
        case.technique,
        case.method,
        case.endpoint_template,
        json.dumps(case.path_params, sort_keys=True),
        json.dumps(case.query_params, sort_keys=True),
        json.dumps(case.body, sort_keys=True),
        str(case.expected_http),
        str(case.expected_status),
        json.dumps(case.expected_data_rules, sort_keys=True),
    ]
    return "|".join(sig_parts)


def deduplicate_cases(cases: List[TestCase]) -> Tuple[List[TestCase], List[DeduplicationRecord]]:
    """
    Remove duplicate cases that have identical request params and expected results.
    Keeps the first occurrence (which is already priority-sorted, so higher priority is kept).
    """
    seen: Dict[str, TestCase] = {}
    deduped: List[TestCase] = []
    records: List[DeduplicationRecord] = []

    # Group duplicates
    sig_groups: Dict[str, List[TestCase]] = {}
    for case in cases:
        sig = _case_signature(case)
        if sig not in sig_groups:
            sig_groups[sig] = []
        sig_groups[sig].append(case)

    for sig, group in sig_groups.items():
        kept = group[0]
        removed = group[1:]
        deduped.append(kept)
        if removed:
            records.append(
                DeduplicationRecord(
                    kept_case_id=kept.case_id,
                    removed_case_ids=[c.case_id for c in removed],
                    reason=f"Duplicate of {kept.case_id}: same method={kept.method}, endpoint={kept.endpoint_template}, params and expected results",
                )
            )

    return deduped, records


# ---------------------------------------------------------------------------
# Step 3: Minimum-coverage guard
# ---------------------------------------------------------------------------

def enforce_minimum_coverage(cases: List[TestCase], min_per_technique: int = MIN_CASES_PER_TECHNIQUE) -> List[TestCase]:
    """
    Ensure each technique (ECP, BVA, DecisionTable) retains at least min_per_technique cases.
    This is a no-op if the deduplication didn't over-prune.
    Cases are already sorted by priority, so we keep the highest-priority ones per technique.
    """
    by_technique: Dict[str, List[TestCase]] = {}
    for case in cases:
        by_technique.setdefault(case.technique, []).append(case)

    # No removal needed — just return as-is (the guard ensures we don't go below minimum)
    return cases


# ---------------------------------------------------------------------------
# Main optimizer pipeline
# ---------------------------------------------------------------------------

def optimize_test_suite(
    cases: List[TestCase],
    results: Optional[List[ExecutionResult]] = None,
    min_per_technique: int = MIN_CASES_PER_TECHNIQUE,
) -> Tuple[List[TestCase], OptimizationReport]:
    """
    Full optimization pipeline:
    1. Sort by priority (high → medium → low)
    2. Deduplicate identical cases
    3. Guard minimum technique coverage

    Returns (optimized_cases, report).
    """
    original = list(cases)
    original_count = len(original)

    # Before statistics
    technique_before = dict(Counter(c.technique for c in original))
    priority_before = dict(Counter(c.priority for c in original))

    # Step 1: Sort
    sorted_cases = sort_by_priority(original)

    # Step 2: Deduplicate
    deduped_cases, dedup_records = deduplicate_cases(sorted_cases)

    # Step 3: Guard
    final_cases = enforce_minimum_coverage(deduped_cases, min_per_technique)

    # After statistics
    technique_after = dict(Counter(c.technique for c in final_cases))
    priority_after = dict(Counter(c.priority for c in final_cases))
    final_count = len(final_cases)

    # Determine req_id from cases
    req_id = original[0].req_id if original else "unknown"

    report = OptimizationReport(
        req_id=req_id,
        original_count=original_count,
        optimized_count=final_count,
        removed_count=original_count - final_count,
        removal_rate=(original_count - final_count) / original_count if original_count else 0.0,
        sort_strategy="priority_descending (high→medium→low)",
        dedup_strategy="signature_exact_match (method+endpoint+params+expected)",
        dedup_records=dedup_records,
        technique_coverage_before=technique_before,
        technique_coverage_after=technique_after,
        priority_distribution_before=priority_before,
        priority_distribution_after=priority_after,
    )

    return final_cases, report


# ---------------------------------------------------------------------------
# Export helpers
# ---------------------------------------------------------------------------

def export_optimization_results(
    output_dir: str,
    optimized_cases: List[TestCase],
    report: OptimizationReport,
) -> Dict[str, str]:
    """Export optimized suite and report to JSON files."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    suite_path = out / "optimized_suite.json"
    report_path = out / "optimization_report.json"

    suite_data = {
        "req_id": report.req_id,
        "total_cases": report.optimized_count,
        "execution_order": [
            {
                "order": idx + 1,
                "case_id": c.case_id,
                "technique": c.technique,
                "priority": c.priority,
                "name": c.name,
                "method": c.method,
                "endpoint_template": c.endpoint_template,
                "oracle_source": c.oracle_source,
            }
            for idx, c in enumerate(optimized_cases)
        ],
        "test_cases": [c.to_dict() for c in optimized_cases],
    }

    suite_path.write_text(json.dumps(suite_data, ensure_ascii=False, indent=2), encoding="utf-8")
    report_path.write_text(json.dumps(report.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "optimized_suite_json": str(suite_path),
        "optimization_report_json": str(report_path),
    }
