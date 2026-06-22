from __future__ import annotations

import re
from pathlib import Path
from typing import Dict

from design.bva import generate_bva_cases
from design.decision_table import generate_decision_table_cases
from design.ecp import generate_ecp_cases
from execution.api_runner import check_environment_ready, run_cases
from export.exporter import export_artifacts, export_batch_summary
from llm.client import QwenLLMClient
from oracle.oracle_generator import apply_reco_search_oracles, compute_oracle_quality, summarize_oracle_quality
from optimizer.suite_optimizer import optimize_test_suite, export_optimization_results
from parser.requirement_parser import parse_requirement
from risk.risk_engine import assess_requirement_risk


def run_single_requirement(
    requirement_text: str,
    base_url: str,
    output_dir: str,
    llm_client: QwenLLMClient,
    ensure_env_ready: bool = False,
) -> Dict[str, object]:
    requirement = parse_requirement(requirement_text, llm_client=llm_client)
    risk = assess_requirement_risk(requirement)

    cases = []
    cases.extend(generate_ecp_cases(requirement, llm_client=llm_client))
    cases.extend(generate_bva_cases(requirement, llm_client=llm_client))
    cases.extend(generate_decision_table_cases(requirement, llm_client=llm_client))

    for case in cases:
        case.priority = risk.priority

    cases = apply_reco_search_oracles(requirement, cases, llm_client=llm_client)

    # --- FR 7.0: Suite optimization ---
    optimized_cases, opt_report = optimize_test_suite(cases)

    if ensure_env_ready:
        ok, err = check_environment_ready(base_url)
        if not ok:
            raise RuntimeError(f"Environment check failed: {err}")

    # Run the optimized suite
    results = run_cases(base_url=base_url, endpoint=requirement.endpoint_template, cases=optimized_cases)

    # FR 5.0: Compute oracle quality statistics
    oracle_qualities = compute_oracle_quality(optimized_cases, results)
    oracle_summary = summarize_oracle_quality(oracle_qualities)

    req_dir = Path(output_dir) / "requirements" / _sanitize_req_id(requirement.req_id)
    export_paths = export_artifacts(
        str(req_dir),
        requirement,
        risk,
        optimized_cases,
        results,
        llm_summary={"model": llm_client.model, "base_url": llm_client.base_url, "validation_passed": True},
        oracle_summary=oracle_summary,
    )

    # Export optimization results
    opt_exports = export_optimization_results(str(req_dir), optimized_cases, opt_report)
    export_paths.update(opt_exports)

    passed = sum(1 for x in results if x.pass_fail)
    total = len(results)

    return {
        "requirement_id": requirement.req_id,
        "total_cases": len(optimized_cases),
        "original_cases": len(cases),
        "optimized_cases": len(optimized_cases),
        "cases_removed": len(cases) - len(optimized_cases),
        "passed": passed,
        "failed": total - passed,
        "pass_rate": (passed / total) if total else 0.0,
        "exports": export_paths,
        "requirement": requirement.to_dict(),
        "oracle_quality": oracle_summary,
    }


def run_batch_requirements(
    requirement_chunks: list[dict],
    base_url: str,
    output_dir: str,
    llm_base_url: str,
    llm_model: str,
) -> Dict[str, object]:
    llm_client = QwenLLMClient(base_url=llm_base_url, model=llm_model)

    ok, err = check_environment_ready(base_url)
    if not ok:
        raise RuntimeError(f"Environment check failed: {err}")

    requirement_reports = []
    failure_map: Dict[str, str] = {}
    for idx, chunk in enumerate(requirement_chunks, start=1):
        content = chunk.get("content", "")
        source = chunk.get("source", f"chunk-{idx}")
        if not str(content).strip():
            continue
        try:
            rep = run_single_requirement(
                requirement_text=content,
                base_url=base_url,
                output_dir=output_dir,
                llm_client=llm_client,
                ensure_env_ready=False,
            )
            rep["source"] = source
            requirement_reports.append(rep)
        except Exception as exc:
            failure_map[f"{source}#{idx}"] = str(exc)

    batch_exports = export_batch_summary(
        output_dir=output_dir,
        requirement_reports=requirement_reports,
        failure_map=failure_map,
        llm_summary={"model": llm_model, "base_url": llm_base_url},
    )

    return {
        "total_requirements": len(requirement_reports) + len(failure_map),
        "succeeded": len(requirement_reports),
        "failed": len(failure_map),
        "requirement_reports": requirement_reports,
        "failure_map": failure_map,
        "exports": batch_exports,
    }


def run_reco_search_pipeline(
    requirement_text: str,
    base_url: str,
    output_dir: str,
    llm_base_url: str,
    llm_model: str,
) -> Dict[str, object]:
    # Backward-compatible wrapper for older callsites.
    llm_client = QwenLLMClient(base_url=llm_base_url, model=llm_model)
    return run_single_requirement(
        requirement_text=requirement_text,
        base_url=base_url,
        output_dir=output_dir,
        llm_client=llm_client,
        ensure_env_ready=True,
    )


def _sanitize_req_id(req_id: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]", "_", req_id)
