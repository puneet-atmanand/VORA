"""
Unit Tests for Real-World Benchmark Schemas and Fixtures (Phase 5)
==================================================================
Validates real-world evidence provenance, passage SHA-256 integrity,
dataset constraints, error handling, and backward compatibility with
canonical synthetic benchmarks.
"""
import os
import copy
import hashlib
import unittest
from pydantic import ValidationError

from backend.benchmarks.schema import (
    BenchmarkDataset,
    BenchmarkTestCase,
    BenchmarkExpectedClaim,
    BenchmarkEvidenceFixture,
    GroundTruthAnnotation,
    get_real_world_fixtures_path,
    load_real_world_benchmark_dataset,
    load_canonical_benchmark_dataset,
)


class TestRealWorldBenchmarkSchemas(unittest.TestCase):
    """Test suite for Phase 5 real-world benchmark schemas and fixtures."""

    @classmethod
    def setUpClass(cls):
        cls.fixtures_path = get_real_world_fixtures_path()
        cls.dataset = load_real_world_benchmark_dataset()

    def test_fixture_file_exists(self):
        """Verify real_world_cases.json exists at expected path."""
        self.assertTrue(
            os.path.exists(self.fixtures_path),
            f"Real-world fixtures file not found at: {self.fixtures_path}",
        )

    def test_load_real_world_cases_count_and_types(self):
        """Verify the dataset loads exactly 25 real-world benchmark cases."""
        self.assertIsInstance(self.dataset, BenchmarkDataset)
        self.assertEqual(len(self.dataset.cases), 25)
        expected_ids = [f"RW-{i:02d}" for i in range(1, 26)]
        actual_ids = [c.case_id for c in self.dataset.cases]
        self.assertEqual(actual_ids, expected_ids)

    def test_dataset_metadata(self):
        """Verify dataset-level metadata is properly defined."""
        self.assertEqual(self.dataset.dataset_name, "VORA Real-World Benchmark Dataset")
        self.assertEqual(self.dataset.version, "1.1.0")
        self.assertTrue(len(self.dataset.description) > 20)
        self.assertTrue(self.dataset.created_at.startswith("2026"))

    def test_unique_case_and_claim_ids(self):
        """Verify case IDs, claim IDs, and evidence IDs are strictly unique."""
        case_ids = [c.case_id for c in self.dataset.cases]
        self.assertEqual(len(case_ids), len(set(case_ids)))

        all_claim_ids = []
        all_evidence_ids = []
        for case in self.dataset.cases:
            for clm in case.expected_claims:
                all_claim_ids.append(clm.claim_id)
            for ev in case.mock_collector_evidence:
                all_evidence_ids.append(ev.evidence_id)

        self.assertEqual(len(all_claim_ids), len(set(all_claim_ids)))
        self.assertEqual(len(all_evidence_ids), len(set(all_evidence_ids)))

    def test_evidence_reference_integrity(self):
        """Verify every claim's associated evidence IDs exist in that case's evidence."""
        for case in self.dataset.cases:
            existing_eids = {e.evidence_id for e in case.mock_collector_evidence}
            for clm in case.expected_claims:
                for eid in clm.associated_evidence_ids:
                    self.assertIn(
                        eid,
                        existing_eids,
                        f"Claim '{clm.claim_id}' in case '{case.case_id}' references missing evidence '{eid}'",
                    )

    def test_all_fixtures_marked_non_synthetic(self):
        """Verify all evidence fixtures in real_world_cases are non-synthetic."""
        for case in self.dataset.cases:
            for ev in case.mock_collector_evidence:
                self.assertFalse(
                    ev.is_synthetic,
                    f"Evidence '{ev.evidence_id}' in '{case.case_id}' must have is_synthetic=False",
                )

    def test_passage_hashes_match_stored_passages(self):
        """Verify every real-world passage SHA-256 strictly matches its stored hash."""
        for case in self.dataset.cases:
            for ev in case.mock_collector_evidence:
                self.assertIsNotNone(ev.passage_hash_sha256)
                computed = hashlib.sha256(ev.passage.encode("utf-8")).hexdigest()
                self.assertEqual(
                    ev.passage_hash_sha256,
                    computed,
                    f"SHA-256 mismatch in '{ev.evidence_id}' of '{case.case_id}'",
                )

    def test_passage_hash_mismatch_rejected(self):
        """Verify tampering with a passage or hash raises a validation error."""
        with self.assertRaises(ValidationError) as ctx:
            BenchmarkEvidenceFixture(
                evidence_id="TEST-EV-01",
                url="https://example.com/data",
                publisher="Example Institute",
                publication_date="2024-01-01",
                passage="Legitimate verified economic passage.",
                passage_hash_sha256="0000000000000000000000000000000000000000000000000000000000000000",
                document_title="Sample Economic Report",
                retrieval_timestamp="2026-10-27T10:00:00Z",
                is_synthetic=False,
            )
        self.assertIn("does not match actual SHA-256", str(ctx.exception))

    def test_missing_provenance_rejected_for_real_world(self):
        """Verify non-synthetic evidence missing provenance fields is rejected."""
        valid_passage = "Legitimate verified passage text."
        valid_hash = hashlib.sha256(valid_passage.encode("utf-8")).hexdigest()

        # Missing document_title
        with self.assertRaises(ValidationError) as ctx:
            BenchmarkEvidenceFixture(
                evidence_id="TEST-EV-02",
                url="https://example.com/data",
                publisher="Example Institute",
                publication_date="2024-01-01",
                passage=valid_passage,
                passage_hash_sha256=valid_hash,
                document_title=None,
                retrieval_timestamp="2026-10-27T10:00:00Z",
                is_synthetic=False,
            )
        self.assertIn("requires provenance fields: document_title", str(ctx.exception))

        # Missing retrieval_timestamp
        with self.assertRaises(ValidationError) as ctx:
            BenchmarkEvidenceFixture(
                evidence_id="TEST-EV-03",
                url="https://example.com/data",
                publisher="Example Institute",
                publication_date="2024-01-01",
                passage=valid_passage,
                passage_hash_sha256=valid_hash,
                document_title="Sample Title",
                retrieval_timestamp=None,
                is_synthetic=False,
            )
        self.assertIn("requires provenance fields: retrieval_timestamp", str(ctx.exception))

        # Missing passage_hash_sha256
        with self.assertRaises(ValidationError) as ctx:
            BenchmarkEvidenceFixture(
                evidence_id="TEST-EV-04",
                url="https://example.com/data",
                publisher="Example Institute",
                publication_date="2024-01-01",
                passage=valid_passage,
                passage_hash_sha256=None,
                document_title="Sample Title",
                retrieval_timestamp="2026-10-27T10:00:00Z",
                is_synthetic=False,
            )
        self.assertIn("requires provenance fields: passage_hash_sha256", str(ctx.exception))

    def test_malformed_metadata_rejected(self):
        """Verify invalid SHA-256 format (non-hex or incorrect length) is rejected."""
        with self.assertRaises(ValidationError):
            BenchmarkEvidenceFixture(
                evidence_id="TEST-EV-05",
                url="https://example.com/data",
                publisher="Example Institute",
                passage="Short passage.",
                passage_hash_sha256="not-a-valid-hex-digest",
                is_synthetic=True,
            )

    def test_duplicate_case_ids_rejected(self):
        """Verify BenchmarkDataset rejects duplicate case IDs."""
        case_data = self.dataset.cases[0].model_dump()
        duplicate_case = BenchmarkTestCase.model_validate(case_data)
        with self.assertRaises(ValidationError) as ctx:
            BenchmarkDataset(
                dataset_name="Duplicate Test",
                version="1.0.0",
                description="Testing duplicate detection",
                created_at="2026-10-27T00:00:00Z",
                cases=[self.dataset.cases[0], duplicate_case],
            )
        self.assertIn("Duplicate case_ids detected", str(ctx.exception))

    def test_duplicate_claim_ids_rejected(self):
        """Verify BenchmarkTestCase rejects duplicate claim IDs."""
        case_dict = self.dataset.cases[0].model_dump()
        claim_dict = case_dict["expected_claims"][0]
        duplicate_claim = copy.deepcopy(claim_dict)
        case_dict["expected_claims"].append(duplicate_claim)

        with self.assertRaises(ValidationError) as ctx:
            BenchmarkTestCase.model_validate(case_dict)
        self.assertIn("Duplicate claim_ids found within case", str(ctx.exception))

    def test_broken_evidence_reference_rejected(self):
        """Verify referencing a non-existent evidence ID raises an error."""
        case_dict = self.dataset.cases[0].model_dump()
        case_dict["expected_claims"][0]["associated_evidence_ids"] = ["NON_EXISTENT_EID"]
        with self.assertRaises(ValidationError) as ctx:
            BenchmarkTestCase.model_validate(case_dict)
        self.assertIn("which does not exist in mock_collector_evidence", str(ctx.exception))

    def test_unresolved_case_handling(self):
        """Verify RW-10 explicitly captures unresolved ambiguity."""
        rw10 = next(c for c in self.dataset.cases if c.case_id == "RW-10")
        claim = rw10.expected_claims[0]
        self.assertEqual(claim.expected_status, "unresolved")
        self.assertEqual(claim.ground_truth.empirical_truth, "unknown")
        self.assertTrue("ambiguous" in rw10.description.lower() or "ambiguity" in rw10.case_name.lower())

    def test_regulatory_category_accepted(self):
        """Verify category='regulatory' is valid in BenchmarkExpectedClaim."""
        rw06 = next(c for c in self.dataset.cases if c.case_id == "RW-06")
        claim = rw06.expected_claims[0]
        self.assertEqual(claim.category, "regulatory")
        self.assertEqual(claim.expected_status, "verified")

    def test_tri_dimensional_orthogonality(self):
        """Verify passage alignment, source credibility, and empirical truth are independent."""
        # RW-08: Passage alignment is supported, but source credibility is tier4_discredited and empirical truth unknown
        rw08 = next(c for c in self.dataset.cases if c.case_id == "RW-08")
        clm08 = rw08.expected_claims[0]
        self.assertEqual(clm08.ground_truth.passage_alignment, "supported")
        self.assertEqual(clm08.ground_truth.source_credibility_tier, "tier4_discredited")
        self.assertEqual(clm08.ground_truth.empirical_truth, "unknown")

        # RW-09: Source credibility is tier1_official, but passage alignment is unsupported
        rw09 = next(c for c in self.dataset.cases if c.case_id == "RW-09")
        clm09 = rw09.expected_claims[0]
        self.assertEqual(clm09.ground_truth.source_credibility_tier, "tier1_official")
        self.assertEqual(clm09.ground_truth.passage_alignment, "unsupported")

    def test_backward_compatibility_with_canonical_fixtures(self):
        """Verify existing synthetic canonical fixtures load with zero regressions."""
        canonical_ds = load_canonical_benchmark_dataset()
        self.assertEqual(len(canonical_ds.cases), 10)
        for case in canonical_ds.cases:
            for ev in case.mock_collector_evidence:
                self.assertTrue(ev.is_synthetic)
                self.assertIsNone(ev.passage_hash_sha256)

    def test_reporting_period_mismatches(self):
        """Verify temporal mismatches (RW-04, RW-19) are annotated and evaluated as unverified."""
        rw04 = next(c for c in self.dataset.cases if c.case_id == "RW-04")
        self.assertEqual(rw04.expected_claims[0].expected_status, "unverified")
        self.assertEqual(rw04.expected_claims[0].ground_truth.passage_alignment, "unsupported")

        rw19 = next(c for c in self.dataset.cases if c.case_id == "RW-19")
        self.assertEqual(rw19.expected_claims[0].expected_status, "unverified")
        self.assertEqual(rw19.expected_claims[0].ground_truth.passage_alignment, "unsupported")

    def test_currency_and_unit_mismatches(self):
        """Verify currency mismatches (RW-05, RW-20) and scale conflicts (RW-21) are preserved."""
        rw05 = next(c for c in self.dataset.cases if c.case_id == "RW-05")
        self.assertEqual(rw05.expected_claims[0].expected_status, "unverified")
        self.assertEqual(rw05.expected_claims[0].currency, "USD")
        self.assertEqual(rw05.mock_collector_evidence[0].reported_currency, "EUR")

        rw20 = next(c for c in self.dataset.cases if c.case_id == "RW-20")
        self.assertEqual(rw20.expected_claims[0].expected_status, "contradicted")
        self.assertEqual(rw20.expected_claims[0].currency, "USD")
        self.assertEqual(rw20.mock_collector_evidence[0].reported_currency, "GBP")

        rw21 = next(c for c in self.dataset.cases if c.case_id == "RW-21")
        self.assertEqual(rw21.expected_claims[0].expected_status, "contradicted")
        self.assertEqual(rw21.expected_claims[0].unit, "Billion")
        self.assertEqual(rw21.mock_collector_evidence[0].reported_unit, "Trillion")

    def test_geographic_mismatches(self):
        """Verify cross-country evidence citations (RW-03, RW-18) prevent verification."""
        rw03 = next(c for c in self.dataset.cases if c.case_id == "RW-03")
        self.assertEqual(rw03.expected_claims[0].geography, "India")
        self.assertEqual(rw03.mock_collector_evidence[0].target_country, "Germany")
        self.assertEqual(rw03.expected_claims[0].expected_status, "unverified")

        rw18 = next(c for c in self.dataset.cases if c.case_id == "RW-18")
        self.assertEqual(rw18.expected_claims[0].geography, "United Kingdom")
        self.assertEqual(rw18.mock_collector_evidence[0].target_country, "United States")
        self.assertEqual(rw18.expected_claims[0].expected_status, "unverified")

    def test_semantic_metric_mismatches(self):
        """Verify metric definition mismatches (RW-13, RW-21) prevent false verification."""
        rw13 = next(c for c in self.dataset.cases if c.case_id == "RW-13")
        self.assertEqual(rw13.expected_claims[0].expected_status, "unverified")
        self.assertEqual(rw13.expected_claims[0].ground_truth.passage_alignment, "unsupported")

        rw21 = next(c for c in self.dataset.cases if c.case_id == "RW-21")
        self.assertEqual(rw21.expected_claims[0].expected_status, "contradicted")
        self.assertEqual(rw21.expected_claims[0].ground_truth.passage_alignment, "contradicted")

    def test_source_credibility_policy_behavior(self):
        """Verify strict source credibility policy downgrades sub-threshold verifications."""
        from backend.benchmarks.evaluator import BenchmarkEvaluationConfig, run_offline_benchmark

        # Default policy (disabled): text-matching verifies RW-08 and RW-24
        cfg_default = BenchmarkEvaluationConfig(enforce_source_credibility_policy=False)
        report_default = run_offline_benchmark(dataset=self.dataset, config=cfg_default)
        self.assertFalse(report_default.credibility_policy_enabled)
        self.assertEqual(len(report_default.policy_downgraded_claims), 0)

        rw08_default = next(c for c in report_default.per_case_claim_results["RW-08"])
        self.assertEqual(rw08_default.actual_status, "verified")
        self.assertTrue(rw08_default.credibility_failure)
        self.assertFalse(rw08_default.policy_downgraded)

        rw24_default = next(c for c in report_default.per_case_claim_results["RW-24"])
        self.assertEqual(rw24_default.actual_status, "verified")
        self.assertTrue(rw24_default.credibility_failure)
        self.assertFalse(rw24_default.policy_downgraded)

        # Strict policy (enabled): RW-08 and RW-24 are downgraded to unverified
        cfg_strict = BenchmarkEvaluationConfig(enforce_source_credibility_policy=True)
        report_strict = run_offline_benchmark(dataset=self.dataset, config=cfg_strict)
        self.assertTrue(report_strict.credibility_policy_enabled)
        self.assertIn("RW-CLM-08", report_strict.policy_downgraded_claims)
        self.assertIn("RW-CLM-24", report_strict.policy_downgraded_claims)

        rw08_strict = next(c for c in report_strict.per_case_claim_results["RW-08"])
        self.assertEqual(rw08_strict.raw_verification_status, "verified")
        self.assertEqual(rw08_strict.actual_status, "unverified")
        self.assertTrue(rw08_strict.policy_downgraded)
        self.assertIn("tier4_discredited", str(rw08_strict.policy_downgrade_reason))

        rw24_strict = next(c for c in report_strict.per_case_claim_results["RW-24"])
        self.assertEqual(rw24_strict.raw_verification_status, "verified")
        self.assertEqual(rw24_strict.actual_status, "unverified")
        self.assertTrue(rw24_strict.policy_downgraded)
        self.assertIn("tier4_discredited", str(rw24_strict.policy_downgrade_reason))

    def test_fintech_and_cybersecurity_provenance(self):
        """Verify official SEC and regulatory sources for cybersecurity ARR and fintech volume."""
        rw11 = next(c for c in self.dataset.cases if c.case_id == "RW-11")
        self.assertEqual(rw11.mock_collector_evidence[0].source_type, "sec_filing")
        self.assertEqual(rw11.mock_collector_evidence[0].source_credibility_tier, "tier1_official")
        self.assertIn("CrowdStrike", rw11.mock_collector_evidence[0].document_title)

        rw12 = next(c for c in self.dataset.cases if c.case_id == "RW-12")
        self.assertEqual(rw12.mock_collector_evidence[0].source_credibility_tier, "tier1_official")
        self.assertIn("Adyen", rw12.mock_collector_evidence[0].document_title)

        rw25 = next(c for c in self.dataset.cases if c.case_id == "RW-25")
        self.assertEqual(rw25.mock_collector_evidence[0].publisher, "Reserve Bank of India")
        self.assertEqual(rw25.mock_collector_evidence[0].source_credibility_tier, "tier1_official")

    def test_policy_aware_expected_status_agreement(self):
        """Verify policy-aware expected statuses produce 24/24 agreement in both modes (Fix 1)."""
        from backend.benchmarks.evaluator import BenchmarkEvaluationConfig, run_offline_benchmark

        # Default mode (policy disabled): 24/24 agreement
        cfg_default = BenchmarkEvaluationConfig(enforce_source_credibility_policy=False)
        rep_default = run_offline_benchmark(dataset=self.dataset, config=cfg_default)
        m_def = rep_default.metrics["exact_expected_status_agreement"]
        self.assertEqual(m_def.numerator, 24)
        self.assertEqual(m_def.denominator, 24)
        self.assertEqual(m_def.rate, 1.0)

        rw08_def = rep_default.per_case_claim_results["RW-08"][0]
        self.assertEqual(rw08_def.expected_status, "verified")
        self.assertEqual(rw08_def.actual_status, "verified")
        self.assertTrue(rw08_def.status_match)

        rw24_def = rep_default.per_case_claim_results["RW-24"][0]
        self.assertEqual(rw24_def.expected_status, "verified")
        self.assertEqual(rw24_def.actual_status, "verified")
        self.assertTrue(rw24_def.status_match)

        # Strict mode (policy enabled): 24/24 agreement via expected_policy_status="unverified"
        cfg_strict = BenchmarkEvaluationConfig(enforce_source_credibility_policy=True)
        rep_strict = run_offline_benchmark(dataset=self.dataset, config=cfg_strict)
        m_strict = rep_strict.metrics["exact_expected_status_agreement"]
        self.assertEqual(m_strict.numerator, 24)
        self.assertEqual(m_strict.denominator, 24)
        self.assertEqual(m_strict.rate, 1.0)

        rw08_strict = rep_strict.per_case_claim_results["RW-08"][0]
        self.assertEqual(rw08_strict.expected_status, "unverified")
        self.assertEqual(rw08_strict.actual_status, "unverified")
        self.assertEqual(rw08_strict.raw_verification_status, "verified")
        self.assertTrue(rw08_strict.status_match)
        self.assertTrue(rw08_strict.policy_downgraded)

        rw24_strict = rep_strict.per_case_claim_results["RW-24"][0]
        self.assertEqual(rw24_strict.expected_status, "unverified")
        self.assertEqual(rw24_strict.actual_status, "unverified")
        self.assertEqual(rw24_strict.raw_verification_status, "verified")
        self.assertTrue(rw24_strict.status_match)
        self.assertTrue(rw24_strict.policy_downgraded)

        # Confirm credibility failure rate in strict mode is 0.0%
        cred_strict = rep_strict.metrics["source_credibility_failure_rate"]
        self.assertEqual(cred_strict.numerator, 0)
        self.assertEqual(cred_strict.denominator, 10)
        self.assertEqual(cred_strict.rate, 0.0)

    def test_real_world_markdown_omits_synthetic_notes_and_preserves_rw10(self):
        """Verify real-world reports omit TC-08/TC-09 notes and present RW-10 as UNRESOLVED/PRESERVED (Fix 2 & 3)."""
        from backend.benchmarks.evaluator import run_offline_benchmark
        from backend.benchmarks.cli import generate_markdown_report

        report = run_offline_benchmark(dataset=self.dataset)
        md = generate_markdown_report(report)

        # Fix 2: Unrelated TC-08 and TC-09 explanatory notes must NOT appear in Section 7/8 of real-world reports
        self.assertNotIn("In TC-08, missing SAM is the target condition", md)
        self.assertNotIn("TC-09 (Boundary Abort)", md)
        self.assertNotIn("Atlantis", md)

        # Fix 3: RW-10 scenario row must display UNRESOLVED and PRESERVED
        rw10_row = next((line for line in md.splitlines() if "**RW-10**" in line), None)
        self.assertIsNotNone(rw10_row)
        self.assertIn("UNRESOLVED", rw10_row)
        self.assertIn("`PRESERVED`", rw10_row)
        self.assertNotIn("MISMATCH", rw10_row)

    def test_mixed_case_reporting_and_unresolved_exclusion(self):
        """Verify mixed cases with resolved and unresolved claims evaluate correctly (Fix 3)."""
        from backend.benchmarks.schema import BenchmarkTestCase, BenchmarkExpectedClaim, BenchmarkEvidenceFixture
        from backend.benchmarks.evaluator import execute_case, aggregate_benchmark_metrics
        from backend.benchmarks.cli import generate_markdown_report

        # Create a test case with 1 resolved matching claim and 1 unresolved claim
        mixed_case = BenchmarkTestCase(
            case_id="MIX-01",
            case_name="Mixed Resolved and Unresolved Test Case",
            category="market_size",
            description="Tests reporting when a case has both resolved and unresolved claims",
            startup_input={"idea": "Edtech platform", "target_country": "United States", "industry": "EdTech"},
            mock_collector_evidence=[
                BenchmarkEvidenceFixture(
                    evidence_id="MIX-EV-01",
                    url="https://example.com/edtech",
                    publisher="Example Edtech",
                    passage="The education technology market size reached 10.0 billion USD in 2023.",
                    passage_field="snippet",
                    target_country="United States",
                    source_credibility_tier="tier1_official",
                    is_synthetic=True,
                )
            ],
            expected_claims=[
                BenchmarkExpectedClaim(
                    claim_id="MIX-CLM-01",
                    claim_text="The education technology market size reached 10.0 billion USD in 2023.",
                    category="market_size",
                    numeric_value=10.0,
                    unit="billion",
                    currency="USD",
                    geography="United States",
                    relevant_date="2023",
                    expected_status="verified",
                    ground_truth={"passage_alignment": "supported", "source_credibility_tier": "tier1_official", "empirical_truth": "true"},
                    explanation="Direct match against evidence.",
                    associated_evidence_ids=["MIX-EV-01"],
                ),
                BenchmarkExpectedClaim(
                    claim_id="MIX-CLM-02",
                    claim_text="The market has 5.0 million active paying subscribers.",
                    category="market_size",
                    numeric_value=5.0,
                    unit="million",
                    expected_status="unresolved",
                    ground_truth={"passage_alignment": "unsupported", "source_credibility_tier": "tier1_official", "empirical_truth": "unknown"},
                    explanation="Intentionally ambiguous metric.",
                    associated_evidence_ids=[],
                ),
            ],
            expected_workflow_outcome="completed",
            evaluation_rule="Rule: Mixed resolved and unresolved claims.",
        )

        exec_res = execute_case(mixed_case)
        self.assertEqual(len(exec_res.claim_results), 2)
        clm1, clm2 = exec_res.claim_results
        self.assertFalse(clm1.is_unresolved)
        self.assertTrue(clm1.status_match)
        self.assertTrue(clm2.is_unresolved)

        from backend.benchmarks.schema import BenchmarkDataset
        single_ds = BenchmarkDataset(
            dataset_name="Mixed Dataset",
            version="1.0.0",
            description="Dataset containing mixed resolved and unresolved test claims for unit testing.",
            created_at="2026-10-28T12:00:00Z",
            cases=[mixed_case],
        )
        report = aggregate_benchmark_metrics(single_ds, {"MIX-01": exec_res})

        # Resolved-claim agreement should be 1/1 (unresolved claim excluded from denominator)
        agr = report.metrics["exact_expected_status_agreement"]
        self.assertEqual(agr.numerator, 1)
        self.assertEqual(agr.denominator, 1)

        # Unresolved claims list includes MIX-CLM-02
        self.assertIn("MIX-CLM-02", report.unresolved_claims)

        # In Markdown report, mixed case shows 1/1 and PASSED
        md = generate_markdown_report(report)
        mix_row = next((line for line in md.splitlines() if "**MIX-01**" in line), None)
        self.assertIsNotNone(mix_row)
        self.assertIn("1/1", mix_row)
        self.assertIn("`PASSED`", mix_row)


if __name__ == "__main__":
    unittest.main()
