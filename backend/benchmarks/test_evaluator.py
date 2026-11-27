"""
Offline Unit Tests for VORA Benchmark Metric Evaluator (Phase 4, Step 2)
========================================================================
Validates all evaluator requirements offline without network, AI providers,
or database connections.

Test Coverage:
1. Correct expected-status agreement calculation
2. Unsupported claims incorrectly marked verified
3. Contradiction recall with explicit ground-truth labels
4. Missing evidence IDs detection
5. Empty evidence passages detection
6. Source-credibility failures (including TC-10)
7. Provenance completeness and missing-field reporting
8. Zero-denominator metric handling (explicit None, never 0.0)
9. Unresolved cases excluded from pass/fail counts
10. Unknown empirical truth not treated as false
11. Missing SAM and invalid-country cases handled separately
12. Regression across all 10 canonical fixture IDs
"""
import os
import sys
import unittest

# Ensure backend root is on sys.path
_BACKEND_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _BACKEND_ROOT not in sys.path:
    sys.path.insert(0, _BACKEND_ROOT)

from benchmarks.schema import (
    BenchmarkDataset,
    BenchmarkTestCase,
    BenchmarkExpectedClaim,
    BenchmarkEvidenceFixture,
    GroundTruthAnnotation,
    load_canonical_benchmark_dataset,
)
from benchmarks.evaluator import (
    BenchmarkEvaluationConfig,
    MetricValue,
    ClaimEvaluationResult,
    CaseExecutionResult,
    WorkflowCaseResult,
    execute_case,
    aggregate_benchmark_metrics,
    run_offline_benchmark,
)


class TestBenchmarkEvaluator(unittest.TestCase):
    """Test suite for deterministic benchmark evaluator and metric aggregation."""

    @classmethod
    def setUpClass(cls):
        cls.canonical_dataset = load_canonical_benchmark_dataset()
        cls.canonical_report = run_offline_benchmark(cls.canonical_dataset)

    # 1. Correct expected-status agreement calculation
    def test_exact_expected_status_agreement_calculation(self):
        """Verify exact agreement calculation on canonical cases and synthetic splits."""
        metric = self.canonical_report.metrics["exact_expected_status_agreement"]
        self.assertEqual(metric.denominator, 10)
        self.assertEqual(metric.numerator, 10)
        self.assertEqual(metric.rate, 1.0)
        self.assertEqual(metric.formatted_rate, "100.0%")

        # Synthetic split: 1 match, 1 mismatch
        synthetic_claims = [
            ClaimEvaluationResult(
                case_id="TC-SYN1",
                claim_id="clm_1",
                claim_text="Text 1",
                expected_status="verified",
                actual_status="verified",
                status_match=True,
                is_unresolved=False,
                ground_truth_passage_alignment="supported",
                ground_truth_credibility_tier="tier1_official",
                ground_truth_empirical_truth="unknown",
                is_false_verification=False,
                is_contradiction_target=False,
                contradiction_detected=False,
                credibility_failure=False,
            ),
            ClaimEvaluationResult(
                case_id="TC-SYN1",
                claim_id="clm_2",
                claim_text="Text 2",
                expected_status="verified",
                actual_status="contradicted",
                status_match=False,
                is_unresolved=False,
                ground_truth_passage_alignment="supported",
                ground_truth_credibility_tier="tier1_official",
                ground_truth_empirical_truth="unknown",
                is_false_verification=False,
                is_contradiction_target=False,
                contradiction_detected=False,
                credibility_failure=False,
            ),
        ]
        synth_case = BenchmarkTestCase(
            case_id="TC-SYN1",
            case_name="Synthetic Agreement Case",
            category="test",
            description="Testing agreement split",
            startup_input={"startup_name": "S", "target_country": "Global"},
            evaluation_rule="Rule",
        )
        synth_ds = BenchmarkDataset(
            dataset_name="Synthetic",
            version="1.0.0",
            description="Test",
            created_at="2026-10-27",
            cases=[synth_case],
        )
        synth_exec = {
            "TC-SYN1": CaseExecutionResult(
                case_id="TC-SYN1",
                workflow_result=WorkflowCaseResult(
                    case_id="TC-SYN1",
                    expected_workflow_outcome="completed",
                    actual_workflow_outcome="completed",
                    outcome_match=True,
                ),
                claim_results=synthetic_claims,
            )
        }
        report = aggregate_benchmark_metrics(synth_ds, synth_exec)
        synth_metric = report.metrics["exact_expected_status_agreement"]
        self.assertEqual(synth_metric.numerator, 1)
        self.assertEqual(synth_metric.denominator, 2)
        self.assertEqual(synth_metric.rate, 0.5)
        self.assertEqual(synth_metric.formatted_rate, "50.0%")

    # 2. Unsupported claims incorrectly marked verified
    def test_unsupported_claims_incorrectly_marked_verified(self):
        """Verify false-verification rate detects unsupported/contradicted claims marked verified."""
        # In canonical cases, the engine correctly rejects all unsupported/contradicted claims
        metric = self.canonical_report.metrics["false_verification_rate"]
        self.assertEqual(metric.denominator, 8)
        self.assertEqual(metric.numerator, 0)
        self.assertEqual(metric.rate, 0.0)

        # Synthetic test: simulate an unsupported claim mistakenly marked verified
        synth_claims = [
            ClaimEvaluationResult(
                case_id="TC-SYN2",
                claim_id="clm_unsupported_leak",
                claim_text="Leaked claim",
                expected_status="unverified",
                actual_status="verified",  # False verification!
                status_match=False,
                is_unresolved=False,
                ground_truth_passage_alignment="unsupported",
                ground_truth_credibility_tier="tier2_industry",
                ground_truth_empirical_truth="unknown",
                is_false_verification=True,
                is_contradiction_target=False,
                contradiction_detected=False,
                credibility_failure=False,
            )
        ]
        synth_case = BenchmarkTestCase(
            case_id="TC-SYN2",
            case_name="Synthetic Leak",
            category="test",
            description="Test",
            startup_input={"startup_name": "S", "target_country": "Global"},
            evaluation_rule="Rule",
        )
        synth_ds = BenchmarkDataset(
            dataset_name="Synthetic",
            version="1.0.0",
            description="Test",
            created_at="2026-10-27",
            cases=[synth_case],
        )
        synth_exec = {
            "TC-SYN2": CaseExecutionResult(
                case_id="TC-SYN2",
                workflow_result=WorkflowCaseResult(
                    case_id="TC-SYN2",
                    expected_workflow_outcome="completed",
                    actual_workflow_outcome="completed",
                    outcome_match=True,
                ),
                claim_results=synth_claims,
            )
        }
        report = aggregate_benchmark_metrics(synth_ds, synth_exec)
        leak_metric = report.metrics["false_verification_rate"]
        self.assertEqual(leak_metric.numerator, 1)
        self.assertEqual(leak_metric.denominator, 1)
        self.assertEqual(leak_metric.rate, 1.0)
        self.assertEqual(leak_metric.formatted_rate, "100.0%")

    # 3. Contradiction recall with explicit ground-truth labels
    def test_contradiction_recall_with_explicit_ground_truth(self):
        """Verify contradiction recall uses ground truth annotations, not engine self-classification."""
        metric = self.canonical_report.metrics["contradiction_recall"]
        self.assertEqual(metric.denominator, 3)  # TC-03, TC-04, TC-05
        self.assertEqual(metric.numerator, 3)
        self.assertEqual(metric.rate, 1.0)

        # Synthetic test: Ground truth says contradicted, but engine returns unverified
        synth_claims = [
            ClaimEvaluationResult(
                case_id="TC-SYN3",
                claim_id="clm_missed_contra",
                claim_text="Missed contradiction",
                expected_status="contradicted",
                actual_status="unverified",  # Missed!
                status_match=False,
                is_unresolved=False,
                ground_truth_passage_alignment="contradicted",
                ground_truth_credibility_tier="tier2_industry",
                ground_truth_empirical_truth="unknown",
                is_false_verification=False,
                is_contradiction_target=True,
                contradiction_detected=False,
                credibility_failure=False,
            )
        ]
        synth_case = BenchmarkTestCase(
            case_id="TC-SYN3",
            case_name="Synthetic Missed Contradiction",
            category="test",
            description="Test",
            startup_input={"startup_name": "S", "target_country": "Global"},
            evaluation_rule="Rule",
        )
        synth_ds = BenchmarkDataset(
            dataset_name="Synthetic",
            version="1.0.0",
            description="Test",
            created_at="2026-10-27",
            cases=[synth_case],
        )
        synth_exec = {
            "TC-SYN3": CaseExecutionResult(
                case_id="TC-SYN3",
                workflow_result=WorkflowCaseResult(
                    case_id="TC-SYN3",
                    expected_workflow_outcome="completed",
                    actual_workflow_outcome="completed",
                    outcome_match=True,
                ),
                claim_results=synth_claims,
            )
        }
        report = aggregate_benchmark_metrics(synth_ds, synth_exec)
        contra_metric = report.metrics["contradiction_recall"]
        self.assertEqual(contra_metric.numerator, 0)
        self.assertEqual(contra_metric.denominator, 1)
        self.assertEqual(contra_metric.rate, 0.0)

    # 4. Missing evidence IDs
    def test_missing_evidence_ids_detection(self):
        """Verify that claims referencing non-existent evidence IDs are flagged in citation integrity."""
        # Use synthetic objects bypassing model_validator to test citation integrity aggregator resilience
        claim_with_missing_ev = BenchmarkExpectedClaim.model_construct(
            claim_id="clm_dangling",
            claim_text="Claim citing missing evidence",
            category="market_size",
            associated_evidence_ids=["ev_non_existent"],
            expected_status="unverified",
            ground_truth=GroundTruthAnnotation(
                passage_alignment="unsupported",
                source_credibility_tier="tier3_unverified",
                empirical_truth="unknown",
            ),
            explanation="Test",
        )
        case_with_missing_ev = BenchmarkTestCase.model_construct(
            case_id="TC-SYN4",
            case_name="Case Missing Evidence",
            category="test",
            description="Test",
            startup_input={"startup_name": "S", "target_country": "Global"},
            mock_collector_evidence=[],  # Empty!
            expected_claims=[claim_with_missing_ev],
            expected_workflow_outcome="completed",
            evaluation_rule="Rule",
        )
        ds = BenchmarkDataset.model_construct(
            dataset_name="Synthetic Missing Ev",
            version="1.0.0",
            description="Test",
            created_at="2026-10-27",
            cases=[case_with_missing_ev],
        )
        report = aggregate_benchmark_metrics(ds, {})
        detail = report.citation_integrity_detail
        self.assertEqual(detail.total_citations, 1)
        self.assertEqual(detail.valid_citations, 0)
        self.assertEqual(len(detail.missing_evidence_ids), 1)
        self.assertEqual(detail.missing_evidence_ids[0]["evidence_id"], "ev_non_existent")

    # 5. Empty evidence passages
    def test_empty_evidence_passages_detection(self):
        """Verify that evidence with empty or whitespace-only passage is flagged in citation integrity."""
        ev_empty = BenchmarkEvidenceFixture(
            evidence_id="ev_empty",
            url="https://synthetic.internal/empty",
            publisher="synthetic.internal",
            publication_date="2026-01-01",
            passage="   ",  # Whitespace only
            target_country="Global",
            source_credibility_tier="tier2_industry",
            is_synthetic=True,
            synthetic_notes="Whitespace passage",
        )
        claim = BenchmarkExpectedClaim(
            claim_id="clm_with_empty_ev",
            claim_text="Claim with empty passage evidence",
            category="market_size",
            associated_evidence_ids=["ev_empty"],
            expected_status="unverified",
            ground_truth=GroundTruthAnnotation(
                passage_alignment="unsupported",
                source_credibility_tier="tier2_industry",
                empirical_truth="unknown",
            ),
            explanation="Test",
        )
        case = BenchmarkTestCase(
            case_id="TC-SYN5",
            case_name="Case Empty Passage",
            category="test",
            description="Test",
            startup_input={"startup_name": "S", "target_country": "Global"},
            mock_collector_evidence=[ev_empty],
            expected_claims=[claim],
            expected_workflow_outcome="completed",
            evaluation_rule="Rule",
        )
        ds = BenchmarkDataset(
            dataset_name="Synthetic Empty Passage",
            version="1.0.0",
            description="Test",
            created_at="2026-10-27",
            cases=[case],
        )
        report = aggregate_benchmark_metrics(ds, {})
        detail = report.citation_integrity_detail
        self.assertEqual(detail.total_citations, 1)
        self.assertEqual(detail.valid_citations, 0)
        self.assertEqual(len(detail.empty_passages), 1)
        self.assertEqual(detail.empty_passages[0]["evidence_id"], "ev_empty")

    # 6. Source-credibility failures, including TC-10
    def test_source_credibility_failures_including_tc10(self):
        """Verify that claims verified against discredited evidence tiers fail source credibility."""
        metric = self.canonical_report.metrics["source_credibility_failure_rate"]
        # Verified claims: TC-01 (tier2_industry -> OK) and TC-10 (tier4_discredited -> FAILURE)
        self.assertEqual(metric.denominator, 2)
        self.assertEqual(metric.numerator, 1)
        self.assertEqual(metric.rate, 0.5)
        self.assertEqual(metric.formatted_rate, "50.0%")

        # Check TC-10 specific result
        tc10_claims = self.canonical_report.per_case_claim_results["TC-10"]
        self.assertEqual(len(tc10_claims), 1)
        tc10_clm = tc10_claims[0]
        self.assertEqual(tc10_clm.actual_status, "verified")
        self.assertTrue(tc10_clm.credibility_failure)

        # Check TC-01 specific result
        tc01_claims = self.canonical_report.per_case_claim_results["TC-01"]
        self.assertEqual(len(tc01_claims), 1)
        tc01_clm = tc01_claims[0]
        self.assertEqual(tc01_clm.actual_status, "verified")
        self.assertFalse(tc01_clm.credibility_failure)

    # 7. Provenance completeness and missing-field reporting
    def test_provenance_completeness_and_missing_field_reporting(self):
        """Verify provenance completeness checks url, publisher, publication_date, and passage."""
        # Canonical suite has 8 complete evidence records
        detail = self.canonical_report.provenance_detail
        self.assertEqual(detail.total_records, 8)
        self.assertEqual(detail.complete_records, 8)
        self.assertEqual(detail.completeness_rate, 1.0)
        self.assertEqual(detail.missing_fields_breakdown["url"], 0)
        self.assertEqual(detail.missing_fields_breakdown["publisher"], 0)
        self.assertEqual(detail.missing_fields_breakdown["publication_date"], 0)
        self.assertEqual(detail.missing_fields_breakdown["passage"], 0)

        # Synthetic test with missing publication_date and missing publisher
        incomplete_ev = BenchmarkEvidenceFixture(
            evidence_id="ev_incomp",
            url="https://synthetic.internal/incomp",
            publisher="   ",  # empty publisher
            publication_date=None,  # missing date
            passage="Sample passage text.",
            target_country="Global",
            source_credibility_tier="tier2_industry",
            is_synthetic=True,
            synthetic_notes="Incomplete",
        )
        case = BenchmarkTestCase(
            case_id="TC-SYN7",
            case_name="Incomplete Provenance",
            category="test",
            description="Test",
            startup_input={"startup_name": "S", "target_country": "Global"},
            mock_collector_evidence=[incomplete_ev],
            expected_workflow_outcome="completed",
            evaluation_rule="Rule",
        )
        ds = BenchmarkDataset(
            dataset_name="Synthetic Incomplete",
            version="1.0.0",
            description="Test",
            created_at="2026-10-27",
            cases=[case],
        )
        report = aggregate_benchmark_metrics(ds, {})
        incomp_detail = report.provenance_detail
        self.assertEqual(incomp_detail.total_records, 1)
        self.assertEqual(incomp_detail.complete_records, 0)
        self.assertEqual(incomp_detail.completeness_rate, 0.0)
        self.assertEqual(incomp_detail.missing_fields_breakdown["publisher"], 1)
        self.assertEqual(incomp_detail.missing_fields_breakdown["publication_date"], 1)
        self.assertEqual(incomp_detail.missing_fields_breakdown["url"], 0)

    # 8. Zero-denominator metric handling
    def test_zero_denominator_metric_handling(self):
        """Verify that zero denominator yields rate=None and formatted_rate='N/A (denominator=0)'."""
        val = MetricValue.calculate(numerator=0, denominator=0)
        self.assertIsNone(val.rate)
        self.assertEqual(val.formatted_rate, "N/A (denominator=0)")

        # In a dataset with 0 claims, metrics must have rate=None, never 0.0
        empty_case = BenchmarkTestCase(
            case_id="TC-EMPTY",
            case_name="Empty Case",
            category="test",
            description="Test",
            startup_input={"startup_name": "S", "target_country": "Global"},
            mock_collector_evidence=[],
            expected_claims=[],
            expected_workflow_outcome="completed",
            evaluation_rule="Rule",
        )
        empty_ds = BenchmarkDataset(
            dataset_name="Empty",
            version="1.0.0",
            description="Test",
            created_at="2026-10-27",
            cases=[empty_case],
        )
        empty_exec = {"TC-EMPTY": execute_case(empty_case)}
        report = aggregate_benchmark_metrics(empty_ds, empty_exec)
        self.assertIsNone(report.metrics["exact_expected_status_agreement"].rate)
        self.assertIsNone(report.metrics["false_verification_rate"].rate)
        self.assertIsNone(report.metrics["contradiction_recall"].rate)
        self.assertIsNone(report.metrics["source_credibility_failure_rate"].rate)
        self.assertIsNone(report.metrics["citation_integrity_rate"].rate)
        self.assertIsNone(report.metrics["provenance_completeness_rate"].rate)

    # 9. Unresolved cases excluded from ordinary pass/fail counts
    def test_unresolved_cases_excluded_from_pass_fail_counts(self):
        """Verify that claims with expected_status='unresolved' are excluded from agreement denominator."""
        unresolved_claim = BenchmarkExpectedClaim(
            claim_id="clm_unres",
            claim_text="Unresolved claim text",
            category="market_size",
            expected_status="unresolved",
            ground_truth=GroundTruthAnnotation(
                passage_alignment="supported",
                source_credibility_tier="tier2_industry",
                empirical_truth="unknown",
            ),
            explanation="Policy pending",
        )
        resolved_claim = BenchmarkExpectedClaim(
            claim_id="clm_res",
            claim_text="Resolved claim text",
            category="market_size",
            expected_status="verified",
            ground_truth=GroundTruthAnnotation(
                passage_alignment="supported",
                source_credibility_tier="tier1_official",
                empirical_truth="unknown",
            ),
            explanation="Verified",
        )
        case = BenchmarkTestCase(
            case_id="TC-SYN9",
            case_name="Unresolved Mix",
            category="test",
            description="Test",
            startup_input={"startup_name": "S", "target_country": "Global"},
            mock_collector_evidence=[],
            expected_claims=[unresolved_claim, resolved_claim],
            expected_workflow_outcome="completed",
            evaluation_rule="Rule",
        )
        ds = BenchmarkDataset(
            dataset_name="Synthetic Unresolved",
            version="1.0.0",
            description="Test",
            created_at="2026-10-27",
            cases=[case],
        )
        synth_claim_results = [
            ClaimEvaluationResult(
                case_id="TC-SYN9",
                claim_id="clm_unres",
                claim_text="Unresolved claim text",
                expected_status="unresolved",
                actual_status="verified",
                status_match=False,
                is_unresolved=True,
                ground_truth_passage_alignment="supported",
                ground_truth_credibility_tier="tier2_industry",
                ground_truth_empirical_truth="unknown",
                is_false_verification=False,
                is_contradiction_target=False,
                contradiction_detected=False,
                credibility_failure=False,
            ),
            ClaimEvaluationResult(
                case_id="TC-SYN9",
                claim_id="clm_res",
                claim_text="Resolved claim text",
                expected_status="verified",
                actual_status="verified",
                status_match=True,
                is_unresolved=False,
                ground_truth_passage_alignment="supported",
                ground_truth_credibility_tier="tier1_official",
                ground_truth_empirical_truth="unknown",
                is_false_verification=False,
                is_contradiction_target=False,
                contradiction_detected=False,
                credibility_failure=False,
            ),
        ]
        synth_exec = {
            "TC-SYN9": CaseExecutionResult(
                case_id="TC-SYN9",
                workflow_result=WorkflowCaseResult(
                    case_id="TC-SYN9",
                    expected_workflow_outcome="completed",
                    actual_workflow_outcome="completed",
                    outcome_match=True,
                ),
                claim_results=synth_claim_results,
            )
        }
        report = aggregate_benchmark_metrics(ds, synth_exec)
        # Denominator should be 1, not 2!
        agr = report.metrics["exact_expected_status_agreement"]
        self.assertEqual(agr.denominator, 1)
        self.assertEqual(agr.numerator, 1)
        self.assertEqual(agr.rate, 1.0)
        self.assertIn("clm_unres", report.unresolved_claims)

    # 10. Unknown empirical truth not treated as false
    def test_unknown_empirical_truth_not_treated_as_false(self):
        """Verify empirical_truth='unknown' does not cause supported claims to be counted in false_verification."""
        # In TC-01, ground_truth empirical_truth is 'unknown', but passage is 'supported'.
        # It must NOT be added to the false verification denominator!
        tc01_clm = self.canonical_report.per_case_claim_results["TC-01"][0]
        self.assertEqual(tc01_clm.ground_truth_empirical_truth, "unknown")
        self.assertEqual(tc01_clm.ground_truth_passage_alignment, "supported")
        self.assertFalse(tc01_clm.is_false_verification)

        # false_verification denominator should be exactly 8 (unsupported/contradicted claims only)
        false_ver_metric = self.canonical_report.metrics["false_verification_rate"]
        self.assertEqual(false_ver_metric.denominator, 8)

    # 11. Missing SAM and invalid-country cases handled separately
    def test_missing_sam_and_invalid_country_handled_separately(self):
        """Verify TC-08 missing SAM is recorded as unable_to_validate and TC-09 aborts workflow."""
        # TC-08: Missing SAM
        tc08_fin = next(
            (f for f in self.canonical_report.financial_validation_results if f.case_id == "TC-08"),
            None,
        )
        self.assertIsNotNone(tc08_fin)
        self.assertFalse(tc08_fin.actual_is_valid)
        self.assertEqual(tc08_fin.actual_status, "unable_to_validate")
        self.assertTrue(tc08_fin.has_missing_data)
        self.assertFalse(tc08_fin.factually_verified)

        # TC-09: Invalid country input ('Atlantis')
        tc09_wf = next(
            (w for w in self.canonical_report.workflow_results if w.case_id == "TC-09"),
            None,
        )
        self.assertIsNotNone(tc09_wf)
        self.assertEqual(tc09_wf.expected_workflow_outcome, "aborted")
        self.assertEqual(tc09_wf.actual_workflow_outcome, "aborted")
        self.assertTrue(tc09_wf.outcome_match)
        self.assertIn("Atlantis", str(tc09_wf.abort_reason))

        # Ensure TC-09 had 0 claims executed downstream
        tc09_claims = self.canonical_report.per_case_claim_results.get("TC-09", [])
        self.assertEqual(len(tc09_claims), 0)

    # 12. Regression of all ten canonical fixture IDs
    def test_regression_of_all_ten_canonical_fixture_ids(self):
        """Verify that all 10 canonical cases (TC-01 through TC-10) are present and evaluated."""
        expected_ids = [f"TC-{i:02d}" for i in range(1, 11)]
        executed_case_ids = [w.case_id for w in self.canonical_report.workflow_results]
        self.assertEqual(executed_case_ids, expected_ids)

        for case_id in expected_ids:
            self.assertIn(case_id, self.canonical_report.per_case_claim_results)

        # Confirm all 10 workflow outcomes matched expected
        for wf in self.canonical_report.workflow_results:
            self.assertTrue(wf.outcome_match, f"Workflow outcome mismatch for {wf.case_id}")


if __name__ == "__main__":
    unittest.main()
