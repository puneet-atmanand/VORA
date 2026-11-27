"""
Offline Validation Tests for VORA Benchmark Schemas and Fixtures (Phase 4, Step 1)
==================================================================================
Runs completely offline using standard library unittest and existing pydantic.
Validates:
1. Structural integrity and schema compliance of canonical_cases.json
2. Case ID uniqueness across the benchmark suite
3. Claim ID uniqueness within each case
4. Referential integrity of cited evidence IDs
5. Proper separation of passage alignment, source credibility, and empirical truth
6. Synthetic labeling and absence of unverified real-world factual claims
7. Failure modes and validation guards on malformed schemas
"""
import os
import unittest
from pydantic import ValidationError

from backend.benchmarks.schema import (
    BenchmarkDataset,
    BenchmarkTestCase,
    BenchmarkExpectedClaim,
    BenchmarkEvidenceFixture,
    GroundTruthAnnotation,
    load_canonical_benchmark_dataset,
    get_default_fixtures_path,
)


class TestBenchmarkSchemasAndFixtures(unittest.TestCase):
    """Test suite for canonical benchmark dataset and schema validations."""

    @classmethod
    def setUpClass(cls):
        cls.fixture_path = get_default_fixtures_path()
        cls.dataset = load_canonical_benchmark_dataset(cls.fixture_path)

    def test_fixture_file_exists(self):
        """Ensure canonical fixture file is present at expected location."""
        self.assertTrue(os.path.exists(self.fixture_path), f"Missing fixture file: {self.fixture_path}")

    def test_canonical_cases_count_and_ids(self):
        """Validate that all 10 canonical audit scenarios are present with expected IDs."""
        expected_case_ids = [
            "TC-01",  # Adequately supported claim
            "TC-02",  # Unsupported numeric claim
            "TC-03",  # Contradictory evidence
            "TC-04",  # Currency mismatch
            "TC-05",  # Numerical-scale mismatch
            "TC-06",  # Geographic mismatch
            "TC-07",  # Temporal mismatch
            "TC-08",  # Missing TAM/SAM/SOM evidence
            "TC-09",  # Invalid country input
            "TC-10",  # Claim supported only by low-credibility source
        ]
        actual_case_ids = [case.case_id for case in self.dataset.cases]
        self.assertEqual(len(actual_case_ids), 10, f"Expected exactly 10 cases, got {len(actual_case_ids)}")
        self.assertEqual(actual_case_ids, expected_case_ids, "Case IDs do not match canonical sequence")

    def test_case_id_uniqueness(self):
        """Verify that case_ids are strictly unique across the dataset."""
        case_ids = [case.case_id for case in self.dataset.cases]
        self.assertEqual(len(case_ids), len(set(case_ids)), f"Duplicate case IDs found: {case_ids}")

    def test_claim_id_uniqueness_within_cases(self):
        """Verify claim IDs are unique within each benchmark case."""
        for case in self.dataset.cases:
            claim_ids = [c.claim_id for c in case.expected_claims]
            self.assertEqual(
                len(claim_ids),
                len(set(claim_ids)),
                f"Duplicate claim IDs detected in case {case.case_id}: {claim_ids}"
            )

    def test_evidence_referential_integrity(self):
        """Verify that all referenced associated_evidence_ids exist within case's mock evidence."""
        for case in self.dataset.cases:
            evidence_ids = {e.evidence_id for e in case.mock_collector_evidence}
            for claim in case.expected_claims:
                for eid in claim.associated_evidence_ids:
                    self.assertIn(
                        eid,
                        evidence_ids,
                        f"In case {case.case_id}, claim {claim.claim_id} references non-existent evidence_id: {eid}"
                    )

    def test_synthetic_fixture_labeling(self):
        """Confirm that synthetic evidence fixtures are explicitly marked as synthetic."""
        for case in self.dataset.cases:
            for ev in case.mock_collector_evidence:
                self.assertTrue(
                    ev.is_synthetic,
                    f"Evidence {ev.evidence_id} in case {case.case_id} must have is_synthetic=True"
                )
                self.assertTrue(
                    ev.synthetic_notes is not None and len(ev.synthetic_notes) > 0,
                    f"Evidence {ev.evidence_id} in case {case.case_id} missing synthetic_notes explanation"
                )

    def test_three_evaluation_dimensions_separation(self):
        """
        Verify that passage alignment, source credibility, and empirical truth
        are distinct fields and properly represented.
        """
        allowed_passage = {"supported", "contradicted", "unsupported", "unrelated"}
        allowed_credibility = {"tier1_official", "tier2_industry", "tier3_unverified", "tier4_discredited"}
        allowed_empirical = {"true", "false", "unknown"}

        for case in self.dataset.cases:
            for claim in case.expected_claims:
                gt = claim.ground_truth
                self.assertIn(gt.passage_alignment, allowed_passage)
                self.assertIn(gt.source_credibility_tier, allowed_credibility)
                self.assertIn(gt.empirical_truth, allowed_empirical)

    def test_unknown_empirical_truth_preservation(self):
        """
        Ensure empirical truth is represented as 'unknown' rather than assumed true or false
        where not independently established.
        """
        # Across our synthetic benchmark, empirical truth should be 'unknown' or explicitly marked
        for case in self.dataset.cases:
            for claim in case.expected_claims:
                self.assertEqual(
                    claim.ground_truth.empirical_truth,
                    "unknown",
                    f"Claim {claim.claim_id} in {case.case_id} should have empirical_truth='unknown'"
                )

    def test_explanations_present(self):
        """Verify that every expected claim and test case has an explicit explanation/evaluation rule."""
        for case in self.dataset.cases:
            self.assertTrue(len(case.evaluation_rule.strip()) > 0, f"Case {case.case_id} missing evaluation_rule")
            for claim in case.expected_claims:
                self.assertTrue(len(claim.explanation.strip()) > 0, f"Claim {claim.claim_id} missing explanation")

    def test_validation_rejects_duplicate_case_ids(self):
        """Verify schema raises ValidationError when case IDs are duplicated."""
        case_sample = self.dataset.cases[0]
        duplicate_cases = [case_sample, case_sample]
        with self.assertRaises(ValidationError) as ctx:
            BenchmarkDataset(
                dataset_name="Test Duplicate",
                version="1.0.0",
                description="Testing duplicate detection",
                created_at="2026-10-27",
                cases=duplicate_cases
            )
        self.assertIn("Duplicate case_ids detected", str(ctx.exception))

    def test_validation_rejects_duplicate_claim_ids(self):
        """Verify schema raises ValidationError when claim IDs are duplicated in a case."""
        claim_sample = BenchmarkExpectedClaim(
            claim_id="CLM-DUP",
            claim_text="Sample duplicated claim text",
            category="market_size",
            expected_status="verified",
            ground_truth=GroundTruthAnnotation(
                passage_alignment="supported",
                source_credibility_tier="tier1_official",
                empirical_truth="unknown"
            ),
            explanation="Test explanation"
        )
        with self.assertRaises(ValidationError) as ctx:
            BenchmarkTestCase(
                case_id="TC-ERR",
                case_name="Error Case",
                category="test",
                description="Test case with duplicate claim IDs",
                startup_input={"idea": "Test"},
                expected_claims=[claim_sample, claim_sample],
                evaluation_rule="Rule"
            )
        self.assertIn("Duplicate claim_ids found within case", str(ctx.exception))

    def test_validation_rejects_dangling_evidence_id(self):
        """Verify schema raises ValidationError when a claim references a non-existent evidence ID."""
        claim_sample = BenchmarkExpectedClaim(
            claim_id="CLM-01",
            claim_text="Sample claim referencing missing evidence",
            category="market_size",
            associated_evidence_ids=["EVD-NONEXISTENT"],
            expected_status="verified",
            ground_truth=GroundTruthAnnotation(
                passage_alignment="supported",
                source_credibility_tier="tier1_official",
                empirical_truth="unknown"
            ),
            explanation="Test explanation"
        )
        with self.assertRaises(ValidationError) as ctx:
            BenchmarkTestCase(
                case_id="TC-ERR2",
                case_name="Error Case Dangling Evidence",
                category="test",
                description="Test case with missing evidence ID reference",
                startup_input={"idea": "Test"},
                mock_collector_evidence=[],
                expected_claims=[claim_sample],
                evaluation_rule="Rule"
            )
        self.assertIn("references evidence_id 'EVD-NONEXISTENT' which does not exist", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
