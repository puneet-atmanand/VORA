"""
Offline Benchmark Reporting CLI for VORA (Phase 4, Step 3)
==========================================================
Provides a documented, offline command-line interface to execute the benchmark
evaluator, generate Markdown and JSON reports, and perform regression comparisons
against prior reference baselines.

Operating Constraints:
1. Purely offline: zero external network requests, zero AI provider invocations.
2. Read-only on production code: executes existing evaluator without alterations.
3. Metric integrity: undefined metrics (0 denominator) are preserved as null.
4. Baseline protection: will not overwrite existing baseline without explicit --force.
5. Path independence: works whether executed from repo root or backend/.
"""
import os
import sys
import json
import argparse
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Tuple, Union
from pydantic import BaseModel, Field

# Ensure backend root and repo root are in sys.path
_BACKEND_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _BACKEND_ROOT not in sys.path:
    sys.path.insert(0, _BACKEND_ROOT)

_REPO_ROOT = os.path.abspath(os.path.join(_BACKEND_ROOT, ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from benchmarks.schema import (
    BenchmarkDataset,
    SourceCredibilityTier,
    load_canonical_benchmark_dataset,
    load_real_world_benchmark_dataset,
)
from benchmarks.evaluator import (
    BenchmarkEvaluationConfig,
    BenchmarkEvaluationReport,
    MetricValue,
    run_offline_benchmark,
)


# ──────────────────────────────────────────────────────────────────────────────
# BASELINE COMPARISON SCHEMAS & LOGIC
# ──────────────────────────────────────────────────────────────────────────────

class MetricComparison(BaseModel):
    """Comparison result for a single metric against baseline."""
    metric_name: str
    baseline_value: Optional[float] = None
    current_value: Optional[float] = None
    baseline_formatted: str
    current_formatted: str
    diff: Optional[float] = None
    is_regression: bool = False
    warning_message: Optional[str] = None


class BaselineComparisonReport(BaseModel):
    """Structured report comparing current evaluation against a saved baseline."""
    baseline_path: str
    baseline_evaluated_at: str
    current_evaluated_at: str
    has_regressions: bool
    warnings: List[str] = Field(default_factory=list)
    metric_comparisons: List[MetricComparison] = Field(default_factory=list)


def compare_against_baseline(
    current_report: BenchmarkEvaluationReport,
    baseline_path: str,
) -> BaselineComparisonReport:
    """
    Compare current evaluation metrics against a saved reference baseline JSON.
    Detects regressions in false verification, contradiction recall, status agreement,
    citation integrity, and provenance completeness.
    """
    if not os.path.exists(baseline_path):
        raise FileNotFoundError(f"Baseline file not found at: {baseline_path}")

    try:
        with open(baseline_path, "r", encoding="utf-8") as f:
            baseline_data = json.load(f)
    except Exception as e:
        raise ValueError(f"Failed to read baseline JSON from {baseline_path}: {e}")

    # Extract baseline metrics (support both raw evaluator output and CLI JSON output formats)
    base_metrics = baseline_data.get("metrics", {})
    if not isinstance(base_metrics, dict):
        raise ValueError(f"Invalid baseline format: 'metrics' dictionary missing in {baseline_path}")

    baseline_evaluated_at = baseline_data.get("evaluated_at", "Unknown")

    comparisons: List[MetricComparison] = []
    warnings: List[str] = []
    has_regressions = False

    # Metrics where an INCREASE is a regression (lower is better)
    lower_is_better = {"false_verification_rate"}

    # Metrics where a DECREASE is a regression (higher is better)
    higher_is_better = {
        "contradiction_recall",
        "exact_expected_status_agreement",
        "citation_integrity_rate",
        "provenance_completeness_rate",
    }

    tracked_metrics = [
        "exact_expected_status_agreement",
        "false_verification_rate",
        "contradiction_recall",
        "citation_integrity_rate",
        "source_credibility_failure_rate",
        "provenance_completeness_rate",
    ]

    for m_name in tracked_metrics:
        curr_m = current_report.metrics.get(m_name)
        curr_rate = curr_m.rate if curr_m else None
        curr_fmt = curr_m.formatted_rate if curr_m else "N/A"

        base_m = base_metrics.get(m_name, {})
        if isinstance(base_m, dict):
            base_rate = base_m.get("rate")
            base_fmt = base_m.get("formatted_rate", f"{base_m.get('numerator', 0)}/{base_m.get('denominator', 0)}")
        else:
            base_rate = None
            base_fmt = "N/A"

        diff = None
        is_regression = False
        warning_msg = None

        if curr_rate is not None and base_rate is not None:
            diff = round(curr_rate - base_rate, 4)

            # Check lower-is-better metrics (e.g. false verification)
            if m_name in lower_is_better and diff > 0.0001:
                is_regression = True
                has_regressions = True
                warning_msg = (
                    f"REGRESSION in {m_name}: increased from {base_fmt} "
                    f"to {curr_fmt} (+{diff * 100:.1f}%)"
                )
                warnings.append(warning_msg)

            # Check higher-is-better metrics (e.g. contradiction recall, agreement)
            elif m_name in higher_is_better and diff < -0.0001:
                is_regression = True
                has_regressions = True
                warning_msg = (
                    f"REGRESSION in {m_name}: decreased from {base_fmt} "
                    f"to {curr_fmt} ({diff * 100:.1f}%)"
                )
                warnings.append(warning_msg)

        comparisons.append(
            MetricComparison(
                metric_name=m_name,
                baseline_value=base_rate,
                current_value=curr_rate,
                baseline_formatted=base_fmt,
                current_formatted=curr_fmt,
                diff=diff,
                is_regression=is_regression,
                warning_message=warning_msg,
            )
        )

    return BaselineComparisonReport(
        baseline_path=baseline_path,
        baseline_evaluated_at=baseline_evaluated_at,
        current_evaluated_at=current_report.evaluated_at,
        has_regressions=has_regressions,
        warnings=warnings,
        metric_comparisons=comparisons,
    )


# ──────────────────────────────────────────────────────────────────────────────
# MARKDOWN REPORT GENERATOR
# ──────────────────────────────────────────────────────────────────────────────

def generate_markdown_report(
    report: BenchmarkEvaluationReport,
    comparison: Optional[BaselineComparisonReport] = None,
    config: Optional[BenchmarkEvaluationConfig] = None,
) -> str:
    """
    Format evaluation results into a comprehensive, GitHub-flavored Markdown report.
    Includes explicit numerators, denominators, rates, failure audits, and limitations.
    """
    cfg = config or BenchmarkEvaluationConfig()
    lines: List[str] = []

    # Title & Header
    lines.append(f"# VORA Benchmark Evaluation Report: {report.dataset_name}")
    lines.append("")
    lines.append(f"**Dataset Version**: `{report.dataset_version}`  ")
    lines.append(f"**Report Generated At (UTC)**: `{report.evaluated_at}`  ")
    lines.append(f"**Credibility Policy Threshold**: `{cfg.credibility_threshold}`  ")
    policy_status_str = f"STRICT (minimum: {cfg.credibility_threshold}) - sub-threshold verifications downgraded" if cfg.enforce_source_credibility_policy else "DISABLED (pure text alignment, no tier enforcement)"
    lines.append(f"**Credibility Policy Enforcement**: `{policy_status_str}`  ")
    lines.append("")
    lines.append("> [!NOTE]")
    lines.append("> Results describe performance against the specified synthetic benchmark fixtures and do not establish real-world factual accuracy.")
    lines.append("")

    # Summary Statistics
    total_evidence = report.provenance_detail.total_records
    total_citations = report.citation_integrity_detail.total_citations
    lines.append("## Executive Summary")
    lines.append("")
    lines.append(f"- **Total Benchmark Scenarios**: {report.total_cases}")
    lines.append(f"- **Total Claims Evaluated**: {report.total_claims_evaluated}")
    lines.append(f"- **Total Evidence Fixtures**: {total_evidence}")
    lines.append(f"- **Total Evidence Citations**: {total_citations}")
    lines.append(f"- **Unresolved Cases**: {len(report.unresolved_cases)}")
    lines.append(f"- **Unresolved Claims**: {len(report.unresolved_claims)}")
    lines.append("")

    # Aggregate Metrics Table
    lines.append("## Aggregate Benchmark Metrics")
    lines.append("")
    lines.append("| Metric | Numerator / Denominator | Rate | Interpretation |")
    lines.append("| :--- | :---: | :---: | :--- |")

    metric_labels = [
        ("exact_expected_status_agreement", "Exact Expected-Status Agreement", "Resolved claims matching expected status"),
        ("false_verification_rate", "False-Verification Rate", "Unsupported or contradicted claims marked verified"),
        ("contradiction_recall", "Contradiction Recall", "Ground-truth contradictions correctly detected"),
        ("citation_integrity_rate", "Citation Integrity Rate", "Referenced evidence IDs valid with non-empty passage"),
        ("source_credibility_failure_rate", "Source Credibility Failure Rate", "Verified claims citing evidence below credibility threshold"),
        ("provenance_completeness_rate", "Provenance Completeness Rate", "Evidence records with all required fields populated"),
    ]

    for key, label, desc in metric_labels:
        m = report.metrics.get(key)
        if m:
            lines.append(f"| **{label}** | {m.numerator} / {m.denominator} | **{m.formatted_rate}** | {desc} |")
        else:
            lines.append(f"| **{label}** | N/A | **N/A** | {desc} |")
    lines.append("")

    # Baseline Comparison Section (if requested)
    if comparison:
        lines.append("## Baseline Regression Analysis")
        lines.append("")
        lines.append(f"- **Baseline File**: `{comparison.baseline_path}`")
        lines.append(f"- **Baseline Timestamp**: `{comparison.baseline_evaluated_at}`")
        lines.append(f"- **Regression Detected**: `{'YES - WARNING' if comparison.has_regressions else 'NO'}`")
        lines.append("")

        if comparison.warnings:
            lines.append("> [!WARNING]")
            for w in comparison.warnings:
                lines.append(f"> - {w}")
            lines.append("")

        lines.append("| Metric | Baseline | Current | Delta | Status |")
        lines.append("| :--- | :---: | :---: | :---: | :--- |")
        for c in comparison.metric_comparisons:
            diff_str = f"{c.diff * 100:+.1f}%" if c.diff is not None else "N/A"
            status = "**REGRESSION**" if c.is_regression else "Pass / Stable"
            lines.append(f"| {c.metric_name} | {c.baseline_formatted} | {c.current_formatted} | {diff_str} | {status} |")
        lines.append("")

    # Per-Case Overview Table
    lines.append("## Scenario Execution Breakdown")
    lines.append("")
    lines.append("| Case ID | Expected Workflow | Actual Workflow | Claims | Status Agreement | Outcome |")
    lines.append("| :--- | :---: | :---: | :---: | :---: | :---: |")

    for wf in report.workflow_results:
        claims = report.per_case_claim_results.get(wf.case_id, [])
        num_claims = len(claims)
        resolved_in_case = [c for c in claims if not c.is_unresolved]
        unresolved_in_case = [c for c in claims if c.is_unresolved]

        if num_claims == 0:
            match_str = "N/A (0 claims)"
            outcome_str = "PASSED" if wf.outcome_match else "MISMATCH"
        elif len(unresolved_in_case) == num_claims:
            match_str = "UNRESOLVED"
            outcome_str = "PRESERVED" if wf.outcome_match else "MISMATCH"
        elif len(unresolved_in_case) > 0 and len(resolved_in_case) > 0:
            matches = sum(1 for c in resolved_in_case if c.status_match)
            match_str = f"{matches}/{len(resolved_in_case)}"
            outcome_str = "PASSED" if wf.outcome_match and (matches == len(resolved_in_case)) else "MISMATCH"
        else:
            matches = sum(1 for c in claims if c.status_match)
            match_str = f"{matches}/{num_claims}"
            outcome_str = "PASSED" if wf.outcome_match and (matches == num_claims) else "MISMATCH"

        lines.append(
            f"| **{wf.case_id}** | `{wf.expected_workflow_outcome}` | `{wf.actual_workflow_outcome}` | "
            f"{num_claims} | {match_str} | `{outcome_str}` |"
        )
    lines.append("")

    # Detailed Failure & Audit Subsections
    lines.append("## Detailed Evaluation Audits")
    lines.append("")

    # 1. Expected-Status Mismatches
    mismatches = [
        c for claims in report.per_case_claim_results.values()
        for c in claims if not c.status_match and not c.is_unresolved
    ]
    lines.append("### 1. Expected-Status Mismatches")
    if mismatches:
        lines.append("| Case ID | Claim ID | Expected Status | Actual Status | Explanation |")
        lines.append("| :--- | :--- | :---: | :---: | :--- |")
        for m in mismatches:
            lines.append(f"| {m.case_id} | `{m.claim_id}` | `{m.expected_status}` | `{m.actual_status}` | {m.actual_explanation or 'N/A'} |")
    else:
        lines.append("*None. All resolved claims matched expected status.*")
    lines.append("")

    # 2. False-Verification Cases
    false_vers = [
        c for claims in report.per_case_claim_results.values()
        for c in claims if c.is_false_verification
    ]
    lines.append("### 2. False-Verification Cases")
    if false_vers:
        lines.append("| Case ID | Claim ID | Ground Truth Alignment | Actual Status |")
        lines.append("| :--- | :--- | :---: | :---: |")
        for fv in false_vers:
            lines.append(f"| {fv.case_id} | `{fv.claim_id}` | `{fv.ground_truth_passage_alignment}` | `{fv.actual_status}` |")
    else:
        lines.append("*None. Zero unsupported or contradicted claims were marked verified.*")
    lines.append("")

    # 3. Contradiction Detection Failures
    missed_contras = [
        c for claims in report.per_case_claim_results.values()
        for c in claims if c.is_contradiction_target and not c.contradiction_detected
    ]
    lines.append("### 3. Contradiction Detection Failures")
    if missed_contras:
        lines.append("| Case ID | Claim ID | Ground Truth | Actual Status |")
        lines.append("| :--- | :--- | :---: | :---: |")
        for mc in missed_contras:
            lines.append(f"| {mc.case_id} | `{mc.claim_id}` | `{mc.ground_truth_passage_alignment}` | `{mc.actual_status}` |")
    else:
        lines.append("*None. 100% of contradictory scenarios were detected.*")
    lines.append("")

    # 4. Citation-Integrity Failures
    c_detail = report.citation_integrity_detail
    lines.append("### 4. Citation-Integrity Failures")
    if c_detail.missing_evidence_ids or c_detail.empty_passages:
        if c_detail.missing_evidence_ids:
            lines.append("- **Missing Evidence References**:")
            for m in c_detail.missing_evidence_ids:
                lines.append(f"  - Case `{m['case_id']}`, Claim `{m['claim_id']}` references missing evidence `{m['evidence_id']}`")
        if c_detail.empty_passages:
            lines.append("- **Empty Evidence Passages**:")
            for ep in c_detail.empty_passages:
                lines.append(f"  - Case `{ep['case_id']}`, Claim `{ep['claim_id']}` references evidence `{ep['evidence_id']}` with empty passage")
    else:
        lines.append("*None. All cited evidence references exist in the case registry with non-empty passages.*")
    lines.append("")

    # 5. Source-Credibility Failures & Policy Downgrades
    cred_failures = [
        c for claims in report.per_case_claim_results.values()
        for c in claims if c.credibility_failure
    ]
    lines.append("### 5. Source-Credibility Failures & Policy Audits")
    if cred_failures:
        lines.append("| Case ID | Claim ID | Raw Status | Actual Status | Credibility Tier | Affected Evidence | Evaluation Note |")
        lines.append("| :--- | :--- | :---: | :---: | :---: | :--- | :--- |")
        for cf in cred_failures:
            eids = ", ".join(cf.associated_evidence_ids) or "None"
            note = cf.policy_downgrade_reason if cf.policy_downgraded else f"Verified by text match, but source is below `{cfg.credibility_threshold}` threshold"
            raw_s = cf.raw_verification_status or cf.actual_status
            lines.append(
                f"| {cf.case_id} | `{cf.claim_id}` | `{raw_s}` | `{cf.actual_status}` | "
                f"`{cf.ground_truth_credibility_tier}` | `{eids}` | {note} |"
            )
    else:
        lines.append("*None. All verified claims cite sources meeting the credibility threshold.*")
    lines.append("")

    # 6. Missing Provenance Fields
    p_detail = report.provenance_detail
    lines.append("### 6. Missing Provenance Fields Breakdown")
    lines.append("")
    lines.append("| Field Name | Missing Count | Field Completeness |")
    lines.append("| :--- | :---: | :---: |")
    tot_rec = max(1, p_detail.total_records)
    for field_name, miss_cnt in p_detail.missing_fields_breakdown.items():
        comp_pct = ((tot_rec - miss_cnt) / tot_rec) * 100
        lines.append(f"| `{field_name}` | {miss_cnt} | {comp_pct:.1f}% |")
    lines.append("")

    # 7. Financial Validation Results
    lines.append("### 7. Financial Validation Audits")
    lines.append("")
    lines.append("| Case ID | Expected Validity | Actual Validity | Math Status | Missing Data | Factually Verified |")
    lines.append("| :--- | :---: | :---: | :---: | :---: | :---: |")
    for f in report.financial_validation_results:
        exp_v = str(f.expected_validity) if f.expected_validity is not None else "N/A"
        act_v = str(f.actual_is_valid) if f.actual_is_valid is not None else "N/A"
        lines.append(
            f"| **{f.case_id}** | `{exp_v}` | `{act_v}` | `{f.actual_status}` | "
            f"`{f.has_missing_data}` | `{f.factually_verified}` |"
        )
    lines.append("")
    if any(f.case_id == "TC-08" for f in report.financial_validation_results):
        lines.append("*Note: In TC-08, missing SAM is the target condition and correctly yields unable_to_validate. Mathematical consistency is strictly decoupled from factual market truth.*")
        lines.append("")

    # 8. Unresolved or Boundary Cases
    lines.append("### 8. Unresolved and Boundary Scenarios")
    lines.append("")
    if any(w.case_id == "TC-09" for w in report.workflow_results):
        lines.append("- **TC-09 (Boundary Abort)**: Invalid target country `'Atlantis'` cleanly halts pipeline execution at orchestrator conditional routing with zero downstream claims evaluated.")
    if report.unresolved_cases or report.unresolved_claims:
        lines.append(f"- **Unresolved Cases**: {report.unresolved_cases or 'None'}")
        lines.append(f"- **Unresolved Claims**: {report.unresolved_claims or 'None'}")
    elif not any(w.case_id == "TC-09" for w in report.workflow_results):
        lines.append("- **Pending Unresolved Items**: None. All canonical claims have resolved ground-truth annotations.")
    lines.append("")

    # 9. Known Limitations
    lines.append("## Known Limitations")
    lines.append("")
    for lim in report.known_limitations:
        lines.append(f"- {lim}")
    lines.append("")

    return "\n".join(lines)


# ──────────────────────────────────────────────────────────────────────────────
# JSON REPORT GENERATOR
# ──────────────────────────────────────────────────────────────────────────────

def generate_json_report(
    report: BenchmarkEvaluationReport,
    comparison: Optional[BaselineComparisonReport] = None,
    config: Optional[BenchmarkEvaluationConfig] = None,
) -> Dict[str, Any]:
    """
    Format evaluation results into a clean, machine-readable dictionary suitable
    for JSON serialization. Preserves nullable rates for zero-denominator metrics.
    """
    cfg = config or BenchmarkEvaluationConfig()

    # Extract failure lists
    status_mismatches = []
    false_verifications = []
    missed_contradictions = []
    credibility_failures = []
    policy_downgrades = []

    for case_id, claims in report.per_case_claim_results.items():
        for c in claims:
            if not c.status_match and not c.is_unresolved:
                status_mismatches.append(c.model_dump())
            if c.is_false_verification:
                false_verifications.append(c.model_dump())
            if c.is_contradiction_target and not c.contradiction_detected:
                missed_contradictions.append(c.model_dump())
            if c.credibility_failure:
                credibility_failures.append(c.model_dump())
            if c.policy_downgraded:
                policy_downgrades.append(c.model_dump())

    # Build structured cases list
    cases_output = []
    for wf in report.workflow_results:
        cid = wf.case_id
        fin = next((f.model_dump() for f in report.financial_validation_results if f.case_id == cid), None)
        clms = [c.model_dump() for c in report.per_case_claim_results.get(cid, [])]
        cases_output.append({
            "case_id": cid,
            "workflow": wf.model_dump(),
            "claims": clms,
            "financial_validation": fin,
        })

    json_dict: Dict[str, Any] = {
        "report_version": "1.0.0",
        "dataset_name": report.dataset_name,
        "dataset_version": report.dataset_version,
        "evaluated_at": report.evaluated_at,
        "disclaimer": "Results describe performance against the specified benchmark fixtures and do not establish general real-world factual accuracy.",
        "configuration": cfg.model_dump(),
        "summary": {
            "total_cases": report.total_cases,
            "total_claims_evaluated": report.total_claims_evaluated,
            "total_evidence_records": report.provenance_detail.total_records,
            "total_citations": report.citation_integrity_detail.total_citations,
            "unresolved_cases_count": len(report.unresolved_cases),
            "unresolved_claims_count": len(report.unresolved_claims),
        },
        "metrics": {k: v.model_dump() for k, v in report.metrics.items()},
        "failures_and_warnings": {
            "status_mismatches": status_mismatches,
            "false_verifications": false_verifications,
            "missed_contradictions": missed_contradictions,
            "credibility_failures": credibility_failures,
            "policy_downgrades": policy_downgrades,
            "citation_integrity": report.citation_integrity_detail.model_dump(),
            "provenance_completeness": report.provenance_detail.model_dump(),
        },
        "cases": cases_output,
        "baseline_comparison": comparison.model_dump() if comparison else None,
        "known_limitations": report.known_limitations,
    }

    return json_dict


# ──────────────────────────────────────────────────────────────────────────────
# CLI PARSER & RUNNER
# ──────────────────────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    """Construct CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="python -m backend.benchmarks.cli",
        description="VORA Benchmark Reporting CLI: Offline deterministic accuracy, integrity, and credibility evaluation.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--dataset-path", "-d",
        type=str,
        default=None,
        help="Path to custom benchmark dataset JSON. If omitted, canonical fixtures are loaded.",
    )
    parser.add_argument(
        "--output-dir", "-o",
        type=str,
        default=None,
        help="Directory to save generated benchmark reports. If specified, writes benchmark_report.md and benchmark_report.json.",
    )
    parser.add_argument(
        "--markdown-out", "-m",
        type=str,
        default=None,
        help="Explicit file path for Markdown report.",
    )
    parser.add_argument(
        "--json-out", "-j",
        type=str,
        default=None,
        help="Explicit file path for JSON report.",
    )
    parser.add_argument(
        "--save-baseline", "-s",
        type=str,
        default=None,
        help="Save current evaluation report as a reference baseline to the specified file path.",
    )
    parser.add_argument(
        "--compare-baseline", "-c",
        type=str,
        default=None,
        help="Path to an existing reference baseline JSON to compare against.",
    )
    parser.add_argument(
        "--credibility-threshold",
        type=str,
        default="tier2_industry",
        choices=["tier1_official", "tier2_industry", "tier3_unverified", "tier4_discredited"],
        help="Minimum source credibility tier required for verified status without credibility failure flag.",
    )
    parser.add_argument(
        "--enforce-credibility-policy",
        action="store_true",
        default=False,
        help="Enforce strict source credibility policy in benchmark adapter: downgrade verified claims citing sub-threshold evidence to unverified.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force overwrite existing baseline file if it already exists at --save-baseline path.",
    )
    parser.add_argument(
        "--quiet", "-q",
        action="store_true",
        help="Suppress printing Markdown report to stdout.",
    )
    return parser


def run_cli(args: Optional[List[str]] = None) -> int:
    """
    CLI execution function. Parses arguments, runs offline evaluator, formats reports,
    handles baseline saving and comparisons, and writes outputs safely.
    Returns integer exit code: 0 on success, 1 on error, 2 on regression detected.
    """
    parser = build_parser()
    parsed = parser.parse_args(args)

    # 1. Baseline protection: check if --save-baseline would overwrite an existing file without --force
    if parsed.save_baseline and os.path.exists(parsed.save_baseline) and not parsed.force:
        sys.stderr.write(
            f"Error: Baseline file already exists at '{parsed.save_baseline}'. "
            f"Pass --force to overwrite an existing reference baseline.\n"
        )
        return 1

    # 2. Load dataset
    try:
        if parsed.dataset_path:
            with open(parsed.dataset_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            dataset = BenchmarkDataset.model_validate(data)
        else:
            dataset = load_canonical_benchmark_dataset()
    except Exception as e:
        sys.stderr.write(f"Error loading benchmark dataset: {e}\n")
        return 1

    # 3. Configure evaluation policy
    config = BenchmarkEvaluationConfig(
        credibility_threshold=parsed.credibility_threshold,
        enforce_source_credibility_policy=parsed.enforce_credibility_policy,
    )

    # 4. Execute deterministic offline evaluator
    try:
        report = run_offline_benchmark(dataset=dataset, config=config)
    except Exception as e:
        sys.stderr.write(f"Error executing offline benchmark evaluator: {e}\n")
        return 1

    # 5. Baseline comparison if requested
    comparison: Optional[BaselineComparisonReport] = None
    if parsed.compare_baseline:
        try:
            comparison = compare_against_baseline(report, parsed.compare_baseline)
        except Exception as e:
            sys.stderr.write(f"Error during baseline comparison: {e}\n")
            return 1

    # 6. Generate report representations
    md_content = generate_markdown_report(report, comparison=comparison, config=config)
    json_dict = generate_json_report(report, comparison=comparison, config=config)
    json_content = json.dumps(json_dict, indent=2)

    # 7. Write outputs to designated paths
    # If --output-dir is specified, set default filenames inside it
    md_path = parsed.markdown_out
    json_path = parsed.json_out

    if parsed.output_dir:
        os.makedirs(parsed.output_dir, exist_ok=True)
        if not md_path:
            md_path = os.path.join(parsed.output_dir, "benchmark_report.md")
        if not json_path:
            json_path = os.path.join(parsed.output_dir, "benchmark_report.json")

    if md_path:
        os.makedirs(os.path.dirname(os.path.abspath(md_path)), exist_ok=True)
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(md_content)

    if json_path:
        os.makedirs(os.path.dirname(os.path.abspath(json_path)), exist_ok=True)
        with open(json_path, "w", encoding="utf-8") as f:
            f.write(json_content)

    if parsed.save_baseline:
        os.makedirs(os.path.dirname(os.path.abspath(parsed.save_baseline)), exist_ok=True)
        with open(parsed.save_baseline, "w", encoding="utf-8") as f:
            f.write(json_content)

    # 8. Output to stdout unless --quiet
    if not parsed.quiet:
        print(md_content)

    # 9. Return exit code based on regression status
    if comparison and comparison.has_regressions:
        sys.stderr.write("\nWarning: One or more benchmark regressions detected against baseline.\n")
        return 2

    return 0


def main():
    """Module main entrypoint."""
    sys.exit(run_cli(sys.argv[1:]))


if __name__ == "__main__":
    main()
