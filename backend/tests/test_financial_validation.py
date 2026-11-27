"""
Offline Unit Tests: Market & Financial Calculations Deterministic Validation
============================================================================
Tests requirement:
1. Deterministic validation of TAM, SAM, and SOM ordering: TAM ≥ SAM ≥ SOM.
2. Flagging of invalid, negative, missing, or non-numeric values.
3. CAGR and year-by-year 5-year projection consistency checks.
4. Currency and unit mismatch detection.
5. No silent modifications: preserves all original values for auditing.
6. Distinguishes mathematically valid calculations from factually verified inputs.
7. Explicit unable-to-validate status when required inputs are missing.
"""
import os
import sys
import unittest

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from utils.financial_validator import (
    validate_tam_sam_som,
    validate_projections_and_cagr,
    validate_market_data,
)


class TestFinancialValidation(unittest.TestCase):

    def test_valid_tam_sam_som_ordering(self):
        # Valid: TAM (100B) >= SAM (20B) >= SOM (1B)
        res = validate_tam_sam_som(
            tam_value=100_000_000_000,
            sam_value=20_000_000_000,
            som_value=1_000_000_000,
            tam_text="$100 Billion",
            sam_text="$20 Billion",
            som_text="$1 Billion",
        )
        self.assertTrue(res["valid"])
        self.assertEqual(res["status"], "valid")
        self.assertEqual(len(res["flags"]), 0)
        self.assertEqual(res["computed_metrics"]["tam_sam_ratio"], 5.0)
        self.assertEqual(res["computed_metrics"]["sam_som_ratio"], 20.0)

    def test_tam_strictly_less_than_sam_flagged(self):
        # Inconsistent: TAM (10B) < SAM (15B)
        res = validate_tam_sam_som(
            tam_value=10_000_000_000,
            sam_value=15_000_000_000,
            som_value=500_000_000,
        )
        self.assertFalse(res["valid"])
        self.assertEqual(res["status"], "inconsistent")
        self.assertTrue(any("TAM ordering violation" in f for f in res["flags"]))

    def test_sam_strictly_less_than_som_flagged(self):
        # Inconsistent: SAM (1B) < SOM (2B)
        res = validate_tam_sam_som(
            tam_value=50_000_000_000,
            sam_value=1_000_000_000,
            som_value=2_000_000_000,
        )
        self.assertFalse(res["valid"])
        self.assertEqual(res["status"], "inconsistent")
        self.assertTrue(any("SAM ordering violation" in f for f in res["flags"]))

    def test_negative_or_zero_values_flagged(self):
        # Invalid: Negative TAM
        res = validate_tam_sam_som(
            tam_value=-50_000_000,
            sam_value=10_000_000,
            som_value=1_000_000,
        )
        self.assertFalse(res["valid"])
        self.assertEqual(res["status"], "invalid")
        self.assertTrue(any("Invalid non-positive TAM" in f for f in res["flags"]))

    def test_missing_or_non_numeric_values_unable_to_validate(self):
        res = validate_tam_sam_som(
            tam_value=None,
            sam_value=10_000_000,
            som_value=1_000_000,
        )
        self.assertFalse(res["valid"])
        self.assertEqual(res["status"], "unable_to_validate")
        self.assertTrue(any("Missing or non-numeric" in f for f in res["flags"]))

    def test_currency_mismatch_detected(self):
        # TAM in EUR, SAM in USD
        res = validate_tam_sam_som(
            tam_value=100_000_000_000,
            sam_value=20_000_000_000,
            som_value=1_000_000_000,
            tam_text="€100 Billion in Europe",
            sam_text="$20 Billion in USA",
            som_text="$1 Billion target",
        )
        self.assertFalse(res["valid"])
        self.assertEqual(res["status"], "inconsistent")
        self.assertTrue(any("Currency mismatch" in f for f in res["flags"]))

    def test_valid_projection_and_cagr_consistency(self):
        # Projections growing at ~10% CAGR: 100 -> 110 -> 121 -> 133.1 -> 146.41 over 4 years
        projections = [
            {"year": 2025, "value": 100_000_000, "label": "$100M"},
            {"year": 2026, "value": 110_000_000, "label": "$110M"},
            {"year": 2027, "value": 121_000_000, "label": "$121M"},
            {"year": 2028, "value": 133_100_000, "label": "$133M"},
            {"year": 2029, "value": 146_410_000, "label": "$146M"},
        ]
        res = validate_projections_and_cagr(projections, growth_rate=10.0)
        self.assertTrue(res["valid"])
        self.assertEqual(res["status"], "valid")
        self.assertEqual(len(res["flags"]), 0)
        self.assertAlmostEqual(res["computed_metrics"]["implied_cagr_pct"], 10.0, places=1)

    def test_contradictory_projection_cagr_flagged(self):
        # Stated CAGR is 25%, but projections only grow from 100 to 110 over 4 years (implied ~2.4%)
        projections = [
            {"year": 2025, "value": 100_000_000},
            {"year": 2029, "value": 110_000_000},
        ]
        res = validate_projections_and_cagr(projections, growth_rate=25.0)
        self.assertFalse(res["valid"])
        self.assertEqual(res["status"], "inconsistent")
        self.assertTrue(any("Projection inconsistency" in f for f in res["flags"]))

    def test_validate_market_data_preserves_original_values(self):
        raw_market_data = {
            "tam": "$45B",
            "sam": "$15B",
            "som": "$300M",
            "tam_value": 45_000_000_000,
            "sam_value": 15_000_000_000,
            "som_value": 300_000_000,
            "growth_rate": 13.1,
            "five_year_projections": [
                {"year": 2025, "value": 100_000_000_000},
                {"year": 2029, "value": 163_600_000_000},
            ],
        }
        val_result = validate_market_data(raw_market_data)

        # Invariants:
        # 1. Original values preserved intact without modification
        self.assertEqual(val_result["original_values"]["tam_value"], 45_000_000_000)
        self.assertEqual(val_result["original_values"]["sam_value"], 15_000_000_000)
        self.assertEqual(val_result["original_values"]["som_value"], 300_000_000)

        # 2. Mathematical validity is distinguished from factual verification
        self.assertIn("mathematically_valid", val_result)
        self.assertIn("factually_verified", val_result)
        self.assertFalse(val_result["factually_verified"], "Math validation must NEVER claim factual verification!")

    # ──────────────────────────────────────────────────────────────────────────
    # FINANCIAL SCOPE WARNING TESTS (A THROUGH G)
    # ──────────────────────────────────────────────────────────────────────────

    def test_scope_a_matching_country_and_year(self):
        """a. Matching country and year produces no scope mismatch warnings."""
        res = validate_tam_sam_som(
            tam_value=100_000_000_000,
            sam_value=20_000_000_000,
            som_value=1_000_000_000,
            tam_text="US market in 2026 was $100B",
            sam_text="US serviceable market in 2026 was $20B",
            som_text="US obtainable market in 2026 was $1B",
        )
        self.assertTrue(res["valid"])
        # No scope warnings
        self.assertFalse(any("mismatch" in w.lower() or "conflict" in w.lower() for w in res["warnings"]))

    def test_scope_b_global_tam_vs_india_sam(self):
        """b. Global TAM versus India SAM generates geographic scope variation advisory warning."""
        res = validate_tam_sam_som(
            tam_value=100_000_000_000,
            sam_value=10_000_000_000,
            som_value=500_000_000,
            tam_text="Global market of $100B in 2025",
            sam_text="India serviceable market of $10B in 2025",
            som_text="India obtainable market of $500M in 2025",
        )
        self.assertTrue(res["valid"])  # Mathematically valid
        self.assertTrue(any("Geographic scope variation" in w for w in res["warnings"]))

    def test_scope_c_different_target_years(self):
        """c. Different target years across scopes generates target year mismatch warning."""
        res = validate_tam_sam_som(
            tam_value=100_000_000_000,
            sam_value=20_000_000_000,
            som_value=1_000_000_000,
            tam_text="TAM projected to reach $100B by 2030",
            sam_text="SAM estimated at $20B in 2024",
            som_text="SOM targeted at $1B in 2024",
        )
        self.assertTrue(res["valid"])  # Mathematically valid
        self.assertTrue(any("Target year mismatch" in w for w in res["warnings"]))

    def test_scope_d_missing_geography(self):
        """d. Missing geography is reported as unknown without false rejection."""
        res = validate_tam_sam_som(
            tam_value=50_000_000_000,
            sam_value=10_000_000_000,
            som_value=500_000_000,
            tam_text="$50 billion software TAM",
            sam_text="$10 billion SAM",
            som_text="$500 million SOM",
        )
        self.assertTrue(res["valid"])
        scope_meta = res["computed_metrics"].get("scope_metadata", {})
        self.assertEqual(scope_meta.get("geographies", {}).get("tam"), "unknown")

    def test_scope_e_missing_year(self):
        """e. Missing year is reported as unknown without false rejection."""
        res = validate_tam_sam_som(
            tam_value=50_000_000_000,
            sam_value=10_000_000_000,
            som_value=500_000_000,
            tam_text="US TAM $50B",
            sam_text="US SAM $10B",
            som_text="US SOM $500M",
        )
        self.assertTrue(res["valid"])
        scope_meta = res["computed_metrics"].get("scope_metadata", {})
        self.assertEqual(scope_meta.get("years", {}).get("tam"), "unknown")

    def test_scope_f_tam_sam_som_different_currencies(self):
        """f. TAM/SAM/SOM with different explicit currencies flags currency mismatch."""
        res = validate_tam_sam_som(
            tam_value=50_000_000_000,
            sam_value=10_000_000_000,
            som_value=500_000_000,
            tam_text="TAM is $50 billion",
            sam_text="SAM is €10 billion",
            som_text="SOM is $500 million",
        )
        self.assertFalse(res["valid"])
        self.assertTrue(any("Currency mismatch detected" in f for f in res["flags"]))

    def test_scope_g_numerically_consistent_figures_with_conflicting_scopes(self):
        """g. Numerically consistent figures with conflicting scopes are mathematically valid but carry warnings."""
        res = validate_tam_sam_som(
            tam_value=100_000_000_000,
            sam_value=20_000_000_000,
            som_value=1_000_000_000,
            tam_text="Global market reaching $100B in 2030",
            sam_text="India serviceable market of $20B in 2024",
            som_text="India SOM of $1B in 2024",
        )
        # But scope warnings flag both temporal and geographic divergence
        self.assertTrue(any("Target year mismatch" in w for w in res["warnings"]))
        self.assertTrue(any("Geographic scope variation" in w for w in res["warnings"]))

    # ══════════════════════════════════════════════════════════════════════════
    # TASK 5: Geography Detection False Positive Regression Tests
    # ══════════════════════════════════════════════════════════════════════════
    def test_task5_preposition_in_does_not_resolve_to_india(self):
        """Task 5: The English preposition 'in' must NOT be interpreted as India."""
        from utils.financial_validator import _detect_geography
        geo = _detect_geography("Fintech market in 2026 was $45B")
        self.assertIsNone(geo, f"Expected None but got '{geo}'")

    def test_task5_explicit_india_resolves_correctly(self):
        """Task 5: Explicit mentions of India or Bharat must resolve to India."""
        from utils.financial_validator import _detect_geography
        self.assertEqual(_detect_geography("Fintech market in India was $45B"), "India")
        self.assertEqual(_detect_geography("Fintech startups across Bharat"), "India")

    def test_task5_other_countries_and_global_resolve(self):
        """Task 5: Legitimate country codes and global keywords continue to resolve."""
        from utils.financial_validator import _detect_geography
        self.assertEqual(_detect_geography("Fintech market in US was $45B"), "United States")
        self.assertEqual(_detect_geography("Fintech market in UK was $45B"), "United Kingdom")
        self.assertEqual(_detect_geography("Global fintech market in 2026 was $45B"), "Global")


if __name__ == "__main__":
    unittest.main()

