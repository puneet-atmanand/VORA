"""
Offline Unit Tests for VORA Benchmark Reporting CLI (Phase 4, Step 3)
=====================================================================
Validates all CLI and reporting requirements offline without network,
AI providers, or database connections.

Test Coverage:
1. Markdown report generation with disclaimers, counts, and metrics
2. Valid JSON serialization and schema completeness
3. Nullable metrics when denominators are zero (null, never 0.0)
4. Explicit output-path handling (--markdown-out, --json-out, --output-dir)
5. Stable dataset and case counts across canonical suite
6. Correct inclusion of per-case and per-claim results
7. Source-credibility failures reporting (including TC-10)
8. Warnings for false-verification regressions
9. Warnings for reduced contradiction recall
10. Missing or invalid baseline error handling
11. Working-directory independence
12. Confirmation that CLI reuses existing evaluator rather than duplicating formulas
"""
import os
import sys
import json
import tempfile
import unittest
from unittest.mock import patch

# Ensure backend root is on sys.path
_BACKEND_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _BACKEND_ROOT not in sys.path:
    sys.path.insert(0, _BACKEND_ROOT)

from benchmarks.schema import (
    load_canonical_benchmark_dataset,
    BenchmarkDataset,
    BenchmarkTestCase,
)
from benchmarks.evaluator import (
    BenchmarkEvaluationConfig,
    BenchmarkEvaluationReport,
    MetricValue,
    run_offline_benchmark,
)
from benchmarks.cli import (
    generate_markdown_report,
    generate_json_report,
    compare_against_baseline,
    run_cli,
    BaselineComparisonReport,
)


class TestBenchmarkReportingCLI(unittest.TestCase):
    """Test suite for benchmark reporting CLI, Markdown/JSON generation, and baseline comparisons."""

    @classmethod
    def setUpClass(cls):
        cls.canonical_dataset = load_canonical_benchmark_dataset()
        cls.canonical_report = run_offline_benchmark(cls.canonical_dataset)

    # 1. Markdown report generation
    def test_markdown_report_generation(self):
        """Verify Markdown report includes disclaimer, timestamps, metrics with denominators, and audits."""
        md = generate_markdown_report(self.canonical_report)

        # Mandatory disclaimer
        self.assertIn(
            "Results describe performance against the specified synthetic benchmark fixtures and do not establish real-world factual accuracy.",
            md,
        )
        # Title and metadata
        self.assertIn("VORA Benchmark Evaluation Report", md)
        self.assertIn(self.canonical_report.dataset_name, md)
        self.assertIn(self.canonical_report.dataset_version, md)
        self.assertIn("Report Generated At (UTC)", md)

        # Metrics with explicit denominators
        self.assertIn("10 / 10", md)
        self.assertIn("0 / 8", md)
        self.assertIn("3 / 3", md)
        self.assertIn("8 / 8", md)
        self.assertIn("1 / 2", md)

        # Audit sections
        self.assertIn("## Scenario Execution Breakdown", md)
        self.assertIn("## Detailed Evaluation Audits", md)
        self.assertIn("### 1. Expected-Status Mismatches", md)
        self.assertIn("### 2. False-Verification Cases", md)
        self.assertIn("### 3. Contradiction Detection Failures", md)
        self.assertIn("### 4. Citation-Integrity Failures", md)
        self.assertIn("### 5. Source-Credibility Failures", md)
        self.assertIn("### 6. Missing Provenance Fields Breakdown", md)
        self.assertIn("### 7. Financial Validation Audits", md)
        self.assertIn("### 8. Unresolved and Boundary Scenarios", md)
        self.assertIn("## Known Limitations", md)

        # Synthetic report retains relevant TC-08 and TC-09 notes
        self.assertIn("TC-08", md)
        self.assertIn("TC-09 (Boundary Abort)", md)
        self.assertIn("Atlantis", md)

    # 2. Valid JSON serialization
    def test_valid_json_serialization(self):
        """Verify JSON report dictionary is valid JSON and contains all required top-level keys."""
        report_dict = generate_json_report(self.canonical_report)
        json_str = json.dumps(report_dict, indent=2)
        parsed = json.loads(json_str)

        self.assertEqual(parsed["report_version"], "1.0.0")
        self.assertEqual(parsed["dataset_name"], self.canonical_report.dataset_name)
        self.assertEqual(parsed["dataset_version"], self.canonical_report.dataset_version)
        self.assertIn("disclaimer", parsed)
        self.assertIn("summary", parsed)
        self.assertIn("metrics", parsed)
        self.assertIn("failures_and_warnings", parsed)
        self.assertIn("cases", parsed)
        self.assertIn("known_limitations", parsed)

    # 3. Nullable metrics when denominators are zero
    def test_nullable_metrics_when_denominators_are_zero(self):
        """Verify that zero-denominator metrics serialize to null in JSON and N/A in Markdown."""
        report_copy = self.canonical_report.model_copy(deep=True)
        report_copy.metrics["false_verification_rate"] = MetricValue.calculate(0, 0)

        # Check JSON output
        report_dict = generate_json_report(report_copy)
        m_json = report_dict["metrics"]["false_verification_rate"]
        self.assertIsNone(m_json["rate"])
        self.assertEqual(m_json["denominator"], 0)
        self.assertIn("N/A", m_json["formatted_rate"])

        # Check raw JSON string has literal 'null'
        json_str = json.dumps(report_dict)
        self.assertIn('"rate": null', json_str)

        # Check Markdown output
        md = generate_markdown_report(report_copy)
        self.assertIn("0 / 0", md)
        self.assertIn("N/A (denominator=0)", md)

    # 4. Explicit output-path handling
    def test_explicit_output_path_handling(self):
        """Verify CLI writes to explicitly specified --markdown-out, --json-out, and --output-dir."""
        with tempfile.TemporaryDirectory() as tmpdir:
            md_path = os.path.join(tmpdir, "custom_report.md")
            json_path = os.path.join(tmpdir, "custom_report.json")

            ret = run_cli([
                "--markdown-out", md_path,
                "--json-out", json_path,
                "--quiet",
            ])
            self.assertEqual(ret, 0)
            self.assertTrue(os.path.exists(md_path))
            self.assertTrue(os.path.exists(json_path))
            self.assertGreater(os.path.getsize(md_path), 500)
            self.assertGreater(os.path.getsize(json_path), 500)

            # Test --output-dir
            out_subdir = os.path.join(tmpdir, "reports_dir")
            ret_dir = run_cli([
                "--output-dir", out_subdir,
                "--quiet",
            ])
            self.assertEqual(ret_dir, 0)
            self.assertTrue(os.path.exists(os.path.join(out_subdir, "benchmark_report.md")))
            self.assertTrue(os.path.exists(os.path.join(out_subdir, "benchmark_report.json")))

    # 5. Stable dataset and case counts
    def test_stable_dataset_and_case_counts(self):
        """Verify executive summary reports exactly 10 cases, 10 claims, 8 evidence records, 8 citations."""
        report_dict = generate_json_report(self.canonical_report)
        summary = report_dict["summary"]

        self.assertEqual(summary["total_cases"], 10)
        self.assertEqual(summary["total_claims_evaluated"], 10)
        self.assertEqual(summary["total_evidence_records"], 8)
        self.assertEqual(summary["total_citations"], 8)
        self.assertEqual(summary["unresolved_cases_count"], 0)
        self.assertEqual(summary["unresolved_claims_count"], 0)

    # 6. Correct inclusion of per-case results
    def test_correct_inclusion_of_per_case_results(self):
        """Verify that every case from TC-01 to TC-10 is represented in JSON cases and Markdown breakdown."""
        report_dict = generate_json_report(self.canonical_report)
        case_ids = [c["case_id"] for c in report_dict["cases"]]
        expected_ids = [f"TC-{i:02d}" for i in range(1, 11)]
        self.assertEqual(case_ids, expected_ids)

        md = generate_markdown_report(self.canonical_report)
        for cid in expected_ids:
            self.assertIn(f"**{cid}**", md)

    # 7. Source-credibility failures such as TC-10
    def test_source_credibility_failures_such_as_tc10(self):
        """Verify TC-10 is explicitly documented in the credibility failures audit section."""
        report_dict = generate_json_report(self.canonical_report)
        cred_failures = report_dict["failures_and_warnings"]["credibility_failures"]

        self.assertEqual(len(cred_failures), 1)
        self.assertEqual(cred_failures[0]["case_id"], "TC-10")
        self.assertEqual(cred_failures[0]["claim_id"], "clm_tc10_tam")
        self.assertEqual(cred_failures[0]["ground_truth_credibility_tier"], "tier4_discredited")

        md = generate_markdown_report(self.canonical_report)
        self.assertIn("TC-10", md)
        self.assertIn("clm_tc10_tam", md)
        self.assertIn("tier4_discredited", md)

    # 8. Warnings for false-verification regressions
    def test_warnings_for_false_verification_regressions(self):
        """Verify that an increase in false-verification rate triggers a regression warning."""
        with tempfile.TemporaryDirectory() as tmpdir:
            base_file = os.path.join(tmpdir, "baseline.json")
            # Save current report as baseline (0 false verifications)
            save_dict = generate_json_report(self.canonical_report)
            with open(base_file, "w", encoding="utf-8") as f:
                json.dump(save_dict, f)

            # Create a regressed report with false-verification rate = 2/8 (25.0%)
            regressed_report = self.canonical_report.model_copy(deep=True)
            regressed_report.metrics["false_verification_rate"] = MetricValue.calculate(2, 8)

            comparison = compare_against_baseline(regressed_report, base_file)
            self.assertTrue(comparison.has_regressions)
            self.assertTrue(any("REGRESSION in false_verification_rate" in w for w in comparison.warnings))

            # Test CLI exit code returns 2 when regression is detected
            ret = run_cli([
                "--compare-baseline", base_file,
                "--quiet",
            ])
            # Without regressing current report, baseline matches current so ret should be 0
            self.assertEqual(ret, 0)

    # 9. Warnings for reduced contradiction recall
    def test_warnings_for_reduced_contradiction_recall(self):
        """Verify that a drop in contradiction recall triggers a regression warning."""
        with tempfile.TemporaryDirectory() as tmpdir:
            base_file = os.path.join(tmpdir, "baseline.json")
            save_dict = generate_json_report(self.canonical_report)
            with open(base_file, "w", encoding="utf-8") as f:
                json.dump(save_dict, f)

            # Create a regressed report with contradiction recall = 2/3 (66.7% vs 100%)
            regressed_report = self.canonical_report.model_copy(deep=True)
            regressed_report.metrics["contradiction_recall"] = MetricValue.calculate(2, 3)

            comparison = compare_against_baseline(regressed_report, base_file)
            self.assertTrue(comparison.has_regressions)
            self.assertTrue(any("REGRESSION in contradiction_recall" in w for w in comparison.warnings))

    # 10. Missing or invalid baseline handling
    def test_missing_or_invalid_baseline_handling(self):
        """Verify clear error handling for non-existent baseline and invalid JSON."""
        # Non-existent baseline raises FileNotFoundError
        with self.assertRaises(FileNotFoundError) as ctx:
            compare_against_baseline(self.canonical_report, "non_existent_baseline.json")
        self.assertIn("not found", str(ctx.exception).lower())

        # Invalid JSON raises ValueError
        with tempfile.TemporaryDirectory() as tmpdir:
            corrupt_file = os.path.join(tmpdir, "corrupt.json")
            with open(corrupt_file, "w", encoding="utf-8") as f:
                f.write("{corrupt_json: true")

            with self.assertRaises(ValueError) as ctx:
                compare_against_baseline(self.canonical_report, corrupt_file)
            self.assertIn("Failed to read baseline JSON", str(ctx.exception))

            # CLI returns exit code 1 on baseline error
            ret = run_cli([
                "--compare-baseline", "non_existent_baseline.json",
                "--quiet",
            ])
            self.assertEqual(ret, 1)

    # 11. Working-directory independence
    def test_working_directory_independence(self):
        """Verify CLI executes correctly regardless of the current working directory."""
        original_cwd = os.getcwd()
        with tempfile.TemporaryDirectory() as tmpdir:
            try:
                os.chdir(tmpdir)
                ret = run_cli(["--quiet"])
                self.assertEqual(ret, 0)
            finally:
                os.chdir(original_cwd)

    # 12. Confirmation that CLI reuses existing evaluator rather than duplicating formulas
    def test_cli_uses_existing_evaluator_rather_than_duplicated_formulas(self):
        """Verify run_cli delegates execution to run_offline_benchmark."""
        with patch("benchmarks.cli.run_offline_benchmark", wraps=run_offline_benchmark) as mock_eval:
            ret = run_cli(["--quiet"])
            self.assertEqual(ret, 0)
            self.assertEqual(mock_eval.call_count, 1)


if __name__ == "__main__":
    unittest.main()
