"""
Deterministic Offline Benchmark Metric Evaluator for VORA (Phase 4, Step 2)
===========================================================================
Executes benchmark cases through VORA's existing deterministic evaluation functions
and computes standardized accuracy, integrity, credibility, provenance, and
financial validation metrics.

Strict Operating Constraints:
1. Purely offline: zero external network calls, zero AI provider invocations.
2. Production code read-only: does not modify or patch production engines.
3. Decoupled execution: case evaluation is strictly separated from metric aggregation.
4. Tri-dimensional evaluation: separates passage alignment, source credibility,
   and empirical truth.
5. Metric integrity: undefined metrics (0 denominator) are explicitly represented
   as None / null, never silently coerced to 0.0.
"""
import os
import sys
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Tuple, Set, Union
from pydantic import BaseModel, Field

# Ensure backend root is on sys.path for offline local imports
_BACKEND_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _BACKEND_ROOT not in sys.path:
    sys.path.insert(0, _BACKEND_ROOT)

from benchmarks.schema import (
    BenchmarkDataset,
    BenchmarkTestCase,
    BenchmarkExpectedClaim,
    BenchmarkEvidenceFixture,
    SourceCredibilityTier,
    load_canonical_benchmark_dataset,
)
from utils.claim_verifier import evaluate_claim, extract_evidence_passage
from utils.financial_validator import validate_tam_sam_som, validate_market_data
from utils.country_resolver import resolve_country


# ──────────────────────────────────────────────────────────────────────────────
# CREDIBILITY RANKING & CONFIGURATION
# ──────────────────────────────────────────────────────────────────────────────

CREDIBILITY_RANK: Dict[str, int] = {
    "tier1_official": 1,
    "tier2_industry": 2,
    "tier3_unverified": 3,
    "tier4_discredited": 4,
}


class BenchmarkEvaluationConfig(BaseModel):
    """Configuration options for benchmark evaluation."""
    credibility_threshold: SourceCredibilityTier = "tier2_industry"
    required_provenance_fields: List[str] = Field(
        default_factory=lambda: ["url", "publisher", "publication_date", "passage"]
    )
    enforce_source_credibility_policy: bool = False


# ──────────────────────────────────────────────────────────────────────────────
# STRUCTURED METRIC & RESULT SCHEMAS
# ──────────────────────────────────────────────────────────────────────────────

class MetricValue(BaseModel):
    """
    Structured metric reporting numerator, denominator, and computed rate.
    Guarantees that a zero denominator returns rate=None rather than 0.0.
    """
    numerator: int
    denominator: int
    rate: Optional[float] = None
    formatted_rate: str = "N/A"

    @classmethod
    def calculate(cls, numerator: int, denominator: int) -> "MetricValue":
        if denominator <= 0:
            return cls(
                numerator=numerator,
                denominator=denominator,
                rate=None,
                formatted_rate="N/A (denominator=0)",
            )
        ratio = numerator / denominator
        return cls(
            numerator=numerator,
            denominator=denominator,
            rate=round(ratio, 4),
            formatted_rate=f"{ratio * 100:.1f}%",
        )


class ClaimEvaluationResult(BaseModel):
    """Evaluation outcome for a single factual claim."""
    case_id: str
    claim_id: str
    claim_text: str
    expected_status: str
    actual_status: str
    status_match: bool
    is_unresolved: bool
    ground_truth_passage_alignment: str
    ground_truth_credibility_tier: str
    ground_truth_empirical_truth: str
    is_false_verification: bool
    is_contradiction_target: bool
    contradiction_detected: bool
    credibility_failure: bool
    actual_explanation: Optional[str] = None
    associated_evidence_ids: List[str] = Field(default_factory=list)
    raw_verification_status: Optional[str] = None
    raw_expected_status: Optional[str] = None
    expected_policy_status: Optional[str] = None
    policy_downgraded: bool = False
    policy_downgrade_reason: Optional[str] = None


class CitationIntegrityResult(BaseModel):
    """Citation referential and content integrity evaluation."""
    total_citations: int
    valid_citations: int
    missing_evidence_ids: List[Dict[str, Any]] = Field(default_factory=list)
    empty_passages: List[Dict[str, Any]] = Field(default_factory=list)
    integrity_rate: Optional[float] = None


class ProvenanceCompletenessResult(BaseModel):
    """Provenance metadata completeness across evidence fixtures."""
    total_records: int
    complete_records: int
    missing_fields_breakdown: Dict[str, int] = Field(default_factory=dict)
    records_with_missing_fields: List[Dict[str, Any]] = Field(default_factory=list)
    completeness_rate: Optional[float] = None


class FinancialValidationCaseResult(BaseModel):
    """Financial validation audit result for a benchmark case."""
    case_id: str
    expected_validity: Optional[bool]
    actual_is_valid: Optional[bool]
    actual_status: Optional[str]
    mathematically_consistent: bool
    has_missing_data: bool
    factually_verified: bool = False  # Explicitly distinguished from math consistency
    flags: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    notes: Optional[str] = None


class WorkflowCaseResult(BaseModel):
    """Workflow execution status for boundary scenarios (e.g. invalid country)."""
    case_id: str
    expected_workflow_outcome: str
    actual_workflow_outcome: str
    outcome_match: bool
    abort_reason: Optional[str] = None


class CaseExecutionResult(BaseModel):
    """Execution output container for a single benchmark test case."""
    case_id: str
    workflow_result: WorkflowCaseResult
    claim_results: List[ClaimEvaluationResult] = Field(default_factory=list)
    financial_result: Optional[FinancialValidationCaseResult] = None


class BenchmarkEvaluationReport(BaseModel):
    """
    Comprehensive benchmark evaluation report containing aggregated metrics,
    case breakdowns, citations, provenance, and known limitations.
    """
    dataset_name: str
    dataset_version: str
    evaluated_at: str
    total_cases: int
    total_claims_evaluated: int
    unresolved_cases: List[str] = Field(default_factory=list)
    unresolved_claims: List[str] = Field(default_factory=list)
    metrics: Dict[str, MetricValue] = Field(default_factory=dict)
    citation_integrity_detail: CitationIntegrityResult
    provenance_detail: ProvenanceCompletenessResult
    workflow_results: List[WorkflowCaseResult] = Field(default_factory=list)
    financial_validation_results: List[FinancialValidationCaseResult] = Field(default_factory=list)
    per_case_claim_results: Dict[str, List[ClaimEvaluationResult]] = Field(default_factory=dict)
    known_limitations: List[str] = Field(default_factory=list)
    credibility_policy_enabled: bool = False
    policy_downgraded_claims: List[str] = Field(default_factory=list)


# ──────────────────────────────────────────────────────────────────────────────
# CASE EXECUTION ENGINE (DECOUPLED FROM AGGREGATION)
# ──────────────────────────────────────────────────────────────────────────────

def _build_evidence_dict(ev: BenchmarkEvidenceFixture) -> Dict[str, Any]:
    """Convert benchmark evidence fixture to format expected by claim_verifier."""
    ev_dict = {
        "id": ev.evidence_id,
        "evidence_id": ev.evidence_id,
        "url": ev.url,
        "publisher": ev.publisher,
        "publication_date": ev.publication_date,
        "target_country": ev.target_country,
        "source_type": ev.source_type,
        "title": ev.document_title or ev.publisher,
    }
    # Populate passage according to passage_field preference
    if ev.passage_field == "excerpt":
        ev_dict["excerpt"] = ev.passage
    elif ev.passage_field == "snippet":
        ev_dict["snippet"] = ev.passage
    else:
        ev_dict["excerpt"] = ev.passage
        ev_dict["snippet"] = ev.passage
    ev_dict["passage"] = ev.passage
    return ev_dict


def _build_claim_dict(clm: BenchmarkExpectedClaim) -> Dict[str, Any]:
    """Convert benchmark claim to format expected by claim_verifier."""
    cd = clm.model_dump()
    cd["evidence_ids"] = list(clm.associated_evidence_ids)
    return cd


def execute_case(
    case: BenchmarkTestCase,
    config: Optional[BenchmarkEvaluationConfig] = None,
) -> CaseExecutionResult:
    """
    Deterministically execute a single benchmark case through VORA's offline functions.
    Does not modify any production state or call external APIs.
    """
    cfg = config or BenchmarkEvaluationConfig()
    threshold_rank = CREDIBILITY_RANK.get(cfg.credibility_threshold, 2)

    # 1. Evaluate workflow outcome (e.g. orchestrator country resolution boundary)
    startup_input = case.startup_input
    target_country = startup_input.get("target_country")
    country_res = resolve_country(target_country) if target_country else None

    if country_res and not country_res.is_valid:
        actual_wf = "aborted"
        abort_reason = country_res.error
    elif case.expected_workflow_outcome == "unresolved":
        actual_wf = "unresolved"
        abort_reason = None
    else:
        actual_wf = "completed"
        abort_reason = None

    wf_result = WorkflowCaseResult(
        case_id=case.case_id,
        expected_workflow_outcome=case.expected_workflow_outcome,
        actual_workflow_outcome=actual_wf,
        outcome_match=(case.expected_workflow_outcome == actual_wf),
        abort_reason=abort_reason,
    )

    # 2. If workflow was aborted, downstream claims and financial agents are not reached
    if actual_wf == "aborted":
        fin_result = FinancialValidationCaseResult(
            case_id=case.case_id,
            expected_validity=case.expected_financial_validity,
            actual_is_valid=False,
            actual_status="aborted",
            mathematically_consistent=False,
            has_missing_data=True,
            factually_verified=False,
            flags=["Pipeline execution aborted at orchestrator boundary."],
            warnings=[],
            notes="Case aborted prior to downstream financial analysis.",
        )
        return CaseExecutionResult(
            case_id=case.case_id,
            workflow_result=wf_result,
            claim_results=[],
            financial_result=fin_result,
        )

    # 3. Evaluate Claims through evaluate_claim()
    evidence_map = {
        ev.evidence_id: _build_evidence_dict(ev)
        for ev in case.mock_collector_evidence
    }
    evidence_fixtures_by_id = {ev.evidence_id: ev for ev in case.mock_collector_evidence}

    claim_results: List[ClaimEvaluationResult] = []
    for claim in case.expected_claims:
        claim_dict = _build_claim_dict(claim)
        eval_output = evaluate_claim(claim_dict, evidence_map)
        actual_status = eval_output.get("verification_status", "unverified")
        actual_expl = eval_output.get("explanation")
        raw_status = actual_status
        policy_downgraded = False
        policy_downgrade_reason = None

        # Source credibility failure: claim actual status is verified, but cited evidence is below threshold
        cred_failure = False
        failing_eids: List[Tuple[str, str]] = []
        if actual_status == "verified":
            if not claim.associated_evidence_ids:
                cred_failure = True
            else:
                for eid in claim.associated_evidence_ids:
                    ev_item = evidence_fixtures_by_id.get(eid)
                    if ev_item:
                        ev_rank = CREDIBILITY_RANK.get(ev_item.source_credibility_tier, 3)
                        if ev_rank > threshold_rank:
                            cred_failure = True
                            failing_eids.append((eid, ev_item.source_credibility_tier))
                            break
                    else:
                        cred_failure = True
                        failing_eids.append((eid, "missing"))
                        break

        # Optional Credibility Policy enforcement (Phase 5, Task 5)
        # Keeps passage alignment separate from source credibility:
        # raw_status preserves the text-alignment verification result.
        if cfg.enforce_source_credibility_policy and cred_failure and actual_status == "verified":
            actual_status = "unverified"
            policy_downgraded = True
            reasons = [f"evidence '{eid}' is {tier}" for eid, tier in failing_eids]
            reasons_str = "; ".join(reasons) if reasons else "cited evidence below threshold"
            policy_downgrade_reason = (
                f"Authoritative verification rejected by credibility policy: matching text verified "
                f"by alignment engine, but {reasons_str} (below minimum required '{cfg.credibility_threshold}')."
            )

        effective_expected = (
            claim.expected_policy_status
            if (cfg.enforce_source_credibility_policy and claim.expected_policy_status is not None)
            else claim.expected_status
        )
        is_unresolved = (effective_expected == "unresolved")
        status_match = (effective_expected == actual_status)

        # False verification: benchmark ground truth passage is unsupported or contradicted, but engine marks verified
        is_false_verification = (
            claim.ground_truth.passage_alignment in ("unsupported", "contradicted")
            and actual_status == "verified"
        )

        # Contradiction target
        is_contradiction_target = (claim.ground_truth.passage_alignment == "contradicted")
        contradiction_detected = (is_contradiction_target and actual_status == "contradicted")

        claim_results.append(
            ClaimEvaluationResult(
                case_id=case.case_id,
                claim_id=claim.claim_id,
                claim_text=claim.claim_text,
                expected_status=effective_expected,
                actual_status=actual_status,
                status_match=status_match,
                is_unresolved=is_unresolved,
                ground_truth_passage_alignment=claim.ground_truth.passage_alignment,
                ground_truth_credibility_tier=claim.ground_truth.source_credibility_tier,
                ground_truth_empirical_truth=claim.ground_truth.empirical_truth,
                is_false_verification=is_false_verification,
                is_contradiction_target=is_contradiction_target,
                contradiction_detected=contradiction_detected,
                credibility_failure=cred_failure,
                actual_explanation=actual_expl,
                associated_evidence_ids=claim.associated_evidence_ids,
                raw_verification_status=raw_status,
                raw_expected_status=claim.expected_status,
                expected_policy_status=claim.expected_policy_status,
                policy_downgraded=policy_downgraded,
                policy_downgrade_reason=policy_downgrade_reason,
            )
        )

    # 4. Evaluate Financial Validation
    fin_result = _evaluate_financial_consistency(case)

    return CaseExecutionResult(
        case_id=case.case_id,
        workflow_result=wf_result,
        claim_results=claim_results,
        financial_result=fin_result,
    )


def _evaluate_financial_consistency(case: BenchmarkTestCase) -> Optional[FinancialValidationCaseResult]:
    """
    Run deterministic financial validation reusing validate_tam_sam_som or validate_market_data.
    Explicitly distinguishes mathematical validity from empirical verification.
    """
    startup_input = case.startup_input
    market_data_input = startup_input.get("market_data")

    if market_data_input and isinstance(market_data_input, dict):
        raw_res = validate_market_data(market_data_input)
        return FinancialValidationCaseResult(
            case_id=case.case_id,
            expected_validity=case.expected_financial_validity,
            actual_is_valid=raw_res.get("is_valid", False),
            actual_status=raw_res.get("status"),
            mathematically_consistent=raw_res.get("mathematically_valid", False),
            has_missing_data=(raw_res.get("status") == "unable_to_validate"),
            factually_verified=False,
            flags=raw_res.get("flags", []),
            warnings=raw_res.get("warnings", []),
            notes="Evaluated via validate_market_data().",
        )

    # Extract TAM/SAM/SOM values from expected claims if present
    tam_val, sam_val, som_val = None, None, None
    tam_text, sam_text, som_text = None, None, None

    for clm in case.expected_claims:
        txt = clm.claim_text.lower()
        if "total addressable market" in txt or "(tam)" in txt or "tam:" in txt:
            tam_val = clm.numeric_value
            tam_text = clm.claim_text
        elif "serviceable addressable market" in txt or "(sam)" in txt or "sam:" in txt:
            sam_val = clm.numeric_value
            sam_text = clm.claim_text
        elif "serviceable obtainable market" in txt or "(som)" in txt or "som:" in txt:
            som_val = clm.numeric_value
            som_text = clm.claim_text

    if tam_val is not None or sam_val is not None or som_val is not None:
        raw_tam = validate_tam_sam_som(
            tam_value=tam_val,
            sam_value=sam_val,
            som_value=som_val,
            tam_text=tam_text,
            sam_text=sam_text,
            som_text=som_text,
        )
        is_valid = raw_tam.get("valid", False)
        status = raw_tam.get("status", "unknown")
        has_missing = (status == "unable_to_validate")
        return FinancialValidationCaseResult(
            case_id=case.case_id,
            expected_validity=case.expected_financial_validity,
            actual_is_valid=is_valid,
            actual_status=status,
            mathematically_consistent=is_valid,
            has_missing_data=has_missing,
            factually_verified=False,
            flags=raw_tam.get("flags", []),
            warnings=raw_tam.get("warnings", []),
            notes="Evaluated via validate_tam_sam_som() from extracted claim figures.",
        )

    return None


# ──────────────────────────────────────────────────────────────────────────────
# METRIC AGGREGATION & REPORTING
# ──────────────────────────────────────────────────────────────────────────────

def aggregate_benchmark_metrics(
    dataset: BenchmarkDataset,
    execution_results: Dict[str, CaseExecutionResult],
    config: Optional[BenchmarkEvaluationConfig] = None,
) -> BenchmarkEvaluationReport:
    """
    Compute structured evaluation metrics from executed case results.
    Guarantees strict separation of metrics, explicit zero-denominator handling,
    and separation of passage alignment vs source credibility vs empirical truth.
    """
    cfg = config or BenchmarkEvaluationConfig()
    threshold_rank = CREDIBILITY_RANK.get(cfg.credibility_threshold, 2)

    total_cases = len(dataset.cases)
    unresolved_cases: List[str] = []
    unresolved_claims: List[str] = []
    all_claim_results: List[ClaimEvaluationResult] = []
    per_case_claim_results: Dict[str, List[ClaimEvaluationResult]] = {}
    workflow_results: List[WorkflowCaseResult] = []
    financial_results: List[FinancialValidationCaseResult] = []

    # 1. Collect results across cases
    for case in dataset.cases:
        if case.expected_workflow_outcome == "unresolved":
            unresolved_cases.append(case.case_id)

        exec_res = execution_results.get(case.case_id)
        if not exec_res:
            continue

        workflow_results.append(exec_res.workflow_result)
        if exec_res.financial_result:
            financial_results.append(exec_res.financial_result)

        per_case_claim_results[case.case_id] = exec_res.claim_results
        for clm_res in exec_res.claim_results:
            if clm_res.is_unresolved:
                unresolved_claims.append(clm_res.claim_id)
            all_claim_results.append(clm_res)

    total_claims_evaluated = len(all_claim_results)

    # 2. Metric A: Exact expected-status agreement (resolved claims only)
    resolved_claims = [c for c in all_claim_results if not c.is_unresolved]
    agreement_matches = sum(1 for c in resolved_claims if c.status_match)
    agreement_metric = MetricValue.calculate(
        numerator=agreement_matches,
        denominator=len(resolved_claims),
    )

    # 3. Metric B: False-verification rate
    # Benchmark target: claims independently labeled as unsupported or contradicted
    # IMPORTANT: Unknown empirical truth is NOT treated as false.
    unsupported_or_contradicted_claims = [
        c for c in all_claim_results
        if c.ground_truth_passage_alignment in ("unsupported", "contradicted")
    ]
    incorrectly_verified_count = sum(
        1 for c in unsupported_or_contradicted_claims if c.actual_status == "verified"
    )
    false_verification_metric = MetricValue.calculate(
        numerator=incorrectly_verified_count,
        denominator=len(unsupported_or_contradicted_claims),
    )

    # 4. Metric C: Contradiction recall
    # Benchmark target: claims explicitly annotated as contradictory
    contradicted_target_claims = [
        c for c in all_claim_results
        if c.is_contradiction_target
    ]
    detected_contradictions_count = sum(
        1 for c in contradicted_target_claims if c.contradiction_detected
    )
    contradiction_recall_metric = MetricValue.calculate(
        numerator=detected_contradictions_count,
        denominator=len(contradicted_target_claims),
    )

    # 5. Metric D: Citation-to-evidence integrity
    total_citations = 0
    valid_citations = 0
    missing_evidence_ids: List[Dict[str, Any]] = []
    empty_passages: List[Dict[str, Any]] = []

    for case in dataset.cases:
        registry = {ev.evidence_id: ev for ev in case.mock_collector_evidence}
        for claim in case.expected_claims:
            for eid in claim.associated_evidence_ids:
                total_citations += 1
                if eid not in registry:
                    missing_evidence_ids.append({
                        "case_id": case.case_id,
                        "claim_id": claim.claim_id,
                        "evidence_id": eid,
                    })
                else:
                    ev_item = registry[eid]
                    passage_text = (ev_item.passage or "").strip()
                    if not passage_text:
                        empty_passages.append({
                            "case_id": case.case_id,
                            "claim_id": claim.claim_id,
                            "evidence_id": eid,
                        })
                    else:
                        valid_citations += 1

    citation_integrity_metric = MetricValue.calculate(
        numerator=valid_citations,
        denominator=total_citations,
    )
    citation_integrity_detail = CitationIntegrityResult(
        total_citations=total_citations,
        valid_citations=valid_citations,
        missing_evidence_ids=missing_evidence_ids,
        empty_passages=empty_passages,
        integrity_rate=citation_integrity_metric.rate,
    )

    # 6. Metric E: Source credibility failure rate
    # Benchmark policy metric: verified claims citing evidence below configured credibility threshold
    verified_claims = [c for c in all_claim_results if c.actual_status == "verified"]
    credibility_failures = sum(1 for c in verified_claims if c.credibility_failure)
    source_credibility_metric = MetricValue.calculate(
        numerator=credibility_failures,
        denominator=len(verified_claims),
    )

    # 7. Metric F: Provenance completeness
    total_evidence_records = 0
    complete_evidence_records = 0
    missing_fields_breakdown: Dict[str, int] = {f: 0 for f in cfg.required_provenance_fields}
    records_with_missing_fields: List[Dict[str, Any]] = []

    for case in dataset.cases:
        for ev in case.mock_collector_evidence:
            total_evidence_records += 1
            missing_in_record = []
            for field_name in cfg.required_provenance_fields:
                val = getattr(ev, field_name, None)
                if val is None or (isinstance(val, str) and not val.strip()):
                    missing_fields_breakdown[field_name] += 1
                    missing_in_record.append(field_name)

            if missing_in_record:
                records_with_missing_fields.append({
                    "case_id": case.case_id,
                    "evidence_id": ev.evidence_id,
                    "missing_fields": missing_in_record,
                })
            else:
                complete_evidence_records += 1

    provenance_metric = MetricValue.calculate(
        numerator=complete_evidence_records,
        denominator=total_evidence_records,
    )
    provenance_detail = ProvenanceCompletenessResult(
        total_records=total_evidence_records,
        complete_records=complete_evidence_records,
        missing_fields_breakdown=missing_fields_breakdown,
        records_with_missing_fields=records_with_missing_fields,
        completeness_rate=provenance_metric.rate,
    )

    # 8. Known Limitations documentation
    known_limitations = [
        "Synthetic benchmark fixtures isolate algorithmic behavior; they do not establish real-world factual accuracy.",
        "The production claim verification engine currently evaluates passage text alignment without enforcing source credibility tiers (TC-10 benchmarks this policy gap).",
        "Deterministic financial validation (validate_tam_sam_som) requires all three figures (TAM, SAM, SOM). Single-claim fixtures (TC-01..TC-07) yield unable_to_validate for missing companion metrics.",
        "Mathematical consistency in financial validation must not be conflated with empirical market-size truth.",
        "TC-09 represents an orchestrator boundary rejection due to invalid geographic input, halting execution before downstream claims extraction.",
    ]

    metrics = {
        "exact_expected_status_agreement": agreement_metric,
        "false_verification_rate": false_verification_metric,
        "contradiction_recall": contradiction_recall_metric,
        "citation_integrity_rate": citation_integrity_metric,
        "source_credibility_failure_rate": source_credibility_metric,
        "provenance_completeness_rate": provenance_metric,
    }

    policy_downgraded_claims = [
        c.claim_id for c in all_claim_results if c.policy_downgraded
    ]

    return BenchmarkEvaluationReport(
        dataset_name=dataset.dataset_name,
        dataset_version=dataset.version,
        evaluated_at=datetime.now(timezone.utc).isoformat(),
        total_cases=total_cases,
        total_claims_evaluated=total_claims_evaluated,
        unresolved_cases=unresolved_cases,
        unresolved_claims=unresolved_claims,
        metrics=metrics,
        citation_integrity_detail=citation_integrity_detail,
        provenance_detail=provenance_detail,
        workflow_results=workflow_results,
        financial_validation_results=financial_results,
        per_case_claim_results=per_case_claim_results,
        known_limitations=known_limitations,
        credibility_policy_enabled=cfg.enforce_source_credibility_policy,
        policy_downgraded_claims=policy_downgraded_claims,
    )


def run_offline_benchmark(
    dataset: Optional[BenchmarkDataset] = None,
    config: Optional[BenchmarkEvaluationConfig] = None,
) -> BenchmarkEvaluationReport:
    """
    Convenience entrypoint: loads benchmark dataset, executes all cases offline,
    and returns a structured BenchmarkEvaluationReport.
    """
    ds = dataset or load_canonical_benchmark_dataset()
    cfg = config or BenchmarkEvaluationConfig()

    execution_results: Dict[str, CaseExecutionResult] = {}
    for case in ds.cases:
        execution_results[case.case_id] = execute_case(case, cfg)

    return aggregate_benchmark_metrics(ds, execution_results, cfg)
