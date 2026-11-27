"""
Offline Unit Tests: Claim Verification Foundation
=================================================
Tests requirement:
1. Verification statuses: verified, partially_verified, contradicted, unverified, assumption.
2. A claim is NOT verified merely because a number or keyword appears in a search result.
3. Evidence must match topic, metric, geography, unit, and context.
4. Geographic mismatch prevents verified status.
5. Missing or ambiguous evidence remains unverified.
6. AI hypotheses, projections, and estimates marked as assumption.
7. Contradictory evidence produces contradicted status.
8. Deterministic math validity is never represented as factual verification.
"""
import os
import sys
import unittest

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from models.schemas import FactualClaim
from utils.claim_verifier import evaluate_claim, verify_all_claims, extract_claims_from_market_data


class TestClaimVerification(unittest.TestCase):

    def test_claim_model_supports_all_required_fields(self):
        claim = FactualClaim(
            claim_id="clm_1",
            claim_text="Total Addressable Market is $45B in 2026",
            category="market_size",
            numeric_value=45.0,
            unit="Billion",
            currency="USD",
            geography="United States",
            relevant_date="2026",
            evidence_ids=["ev_1"],
            verification_status="unverified",
            explanation="Initial extraction",
            is_assumption=False,
            mathematically_valid=True,
        )
        self.assertEqual(claim.claim_id, "clm_1")
        self.assertEqual(claim.verification_status, "unverified")
        self.assertEqual(claim.numeric_value, 45.0)
        self.assertEqual(claim.geography, "United States")

    def test_verified_status_when_evidence_fully_aligns(self):
        claim = {
            "claim_id": "clm_verified",
            "claim_text": "US EdTech Market valued at $45 Billion in 2026",
            "category": "market_size",
            "numeric_value": 45.0,
            "geography": "United States",
            "evidence_ids": ["ev_edtech_us"],
            "is_assumption": False,
        }
        evidence_map = {
            "ev_edtech_us": {
                "evidence_id": "ev_edtech_us",
                "title": "US EdTech Industry Market Report",
                "excerpt": "The US EdTech market is projected to reach $45 billion by 2026.",
                "target_country": "United States",
            }
        }
        result = evaluate_claim(claim, evidence_map)
        self.assertEqual(result["verification_status"], "verified")
        self.assertIn("Verified against source", result["explanation"])

    def test_keyword_or_number_in_unrelated_context_does_not_verify(self):
        # Claim is about market size $45B
        claim = {
            "claim_id": "clm_fake",
            "claim_text": "Global EdTech market size is $45 Billion",
            "category": "market_size",
            "numeric_value": 45.0,
            "geography": "Global",
            "evidence_ids": ["ev_unrelated"],
            "is_assumption": False,
        }
        # Evidence mentions number 45 and "edtech", but in unrelated context (e.g. 45 employees or 45 days)
        evidence_map = {
            "ev_unrelated": {
                "evidence_id": "ev_unrelated",
                "title": "Startup hires 45 people",
                "excerpt": "EdTech company announced it hired 45 engineers in the last 45 days.",
                "target_country": "Global",
            }
        }
        result = evaluate_claim(claim, evidence_map)
        # MUST NOT be marked verified!
        self.assertNotEqual(result["verification_status"], "verified")
        self.assertEqual(result["verification_status"], "unverified")

    def test_geographic_mismatch_prevents_verification(self):
        # Claim is for United States, but evidence explicitly applies to India
        claim = {
            "claim_id": "clm_geo",
            "claim_text": "US EdTech market is $10 Billion",
            "category": "market_size",
            "numeric_value": 10.0,
            "geography": "United States",
            "evidence_ids": ["ev_india"],
            "is_assumption": False,
        }
        evidence_map = {
            "ev_india": {
                "evidence_id": "ev_india",
                "title": "India EdTech Report",
                "excerpt": "India EdTech market reached 10 billion in recent years.",
                "target_country": "India",
            }
        }
        result = evaluate_claim(claim, evidence_map)
        self.assertNotEqual(result["verification_status"], "verified")
        self.assertEqual(result["verification_status"], "unverified")
        self.assertIn("Geographic scope mismatch", result["explanation"])

    def test_assumption_status_for_hypotheses_and_estimates(self):
        claim = {
            "claim_id": "clm_est",
            "claim_text": "Estimated market share capture of 5% in year 1",
            "category": "market_size",
            "numeric_value": 5.0,
            "geography": "United States",
            "evidence_ids": [],
            "is_assumption": True,
        }
        result = evaluate_claim(claim, {})
        self.assertEqual(result["verification_status"], "assumption")
        self.assertTrue(result["is_assumption"])
        self.assertIn("hypothesis", result["explanation"].lower())

    def test_partially_verified_status_when_source_discusses_topic_without_verbatim_number(self):
        claim = {
            "claim_id": "clm_part",
            "claim_text": "EdTech subscription market size is $45 Billion",
            "category": "market_size",
            "numeric_value": 45.0,
            "geography": "United States",
            "evidence_ids": ["ev_general"],
            "is_assumption": False,
        }
        evidence_map = {
            "ev_general": {
                "evidence_id": "ev_general",
                "title": "US EdTech Industry Report",
                "excerpt": "The US EdTech sector shows substantial market size and adoption among enterprise clients.",
                "target_country": "United States",
            }
        }
        result = evaluate_claim(claim, evidence_map)
        self.assertEqual(result["verification_status"], "partially_verified")

    def test_contradicted_status_when_evidence_conflicts(self):
        claim = {
            "claim_id": "clm_contra",
            "claim_text": "Industry growth rate shows 20% growth",
            "category": "growth_rate",
            "numeric_value": 20.0,
            "geography": "United States",
            "evidence_ids": ["ev_declining"],
            "is_assumption": False,
        }
        evidence_map = {
            "ev_declining": {
                "evidence_id": "ev_declining",
                "title": "Annual Sector Report",
                "excerpt": "The sector has decreased sharply, down from previous years with declining growth rate of 20% drop.",
                "target_country": "United States",
            }
        }
        result = evaluate_claim(claim, evidence_map)
        self.assertEqual(result["verification_status"], "contradicted")

    def test_unverified_when_no_evidence_referenced(self):
        claim = {
            "claim_id": "clm_no_ev",
            "claim_text": "Startup will achieve $100M ARR",
            "category": "financial",
            "evidence_ids": [],
            "is_assumption": False,
        }
        result = evaluate_claim(claim, {})
        self.assertEqual(result["verification_status"], "unverified")

    def test_extract_claims_from_market_data(self):
        market_data = {
            "tam": "$45B estimated global market",
            "tam_value": 45_000_000_000,
            "growth_rate": 13.1,
            "gdp_context": "US GDP is $25T",
            "internet_penetration": "94%",
            "som": "$300M target",
            "som_value": 300_000_000,
        }
        claims = extract_claims_from_market_data(market_data, "United States", [])
        self.assertGreaterEqual(len(claims), 4)

        # SOM should be an assumption
        som_claim = next(c for c in claims if "SOM" in c["claim_text"])
        self.assertEqual(som_claim["verification_status"], "assumption")
        self.assertTrue(som_claim["is_assumption"])

    # ──────────────────────────────────────────────────────────────────────────
    # ADVERSARIAL OFFLINE TESTS A THROUGH J
    # ──────────────────────────────────────────────────────────────────────────

    def test_adversarial_a_tam_vs_incidents(self):
        """A. '$45 billion TAM' versus '45 incidents' must not verify."""
        claim = {
            "claim_id": "clm_adv_a",
            "claim_text": "The US healthcare market has a TAM of $45 billion in 2026.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "billion",
            "geography": "United States",
            "relevant_date": "2026",
            "evidence_ids": ["ev_adv_a"],
            "is_assumption": False,
        }
        evidence_map = {
            "ev_adv_a": {
                "evidence_id": "ev_adv_a",
                "title": "Healthcare incident report",
                "excerpt": "The healthcare industry reported 45 incidents over the last 45 days.",
                "target_country": "United States",
            }
        }
        result = evaluate_claim(claim, evidence_map)
        self.assertNotEqual(result["verification_status"], "verified")
        self.assertEqual(result["verification_status"], "unverified")

    def test_adversarial_b_tam_vs_employees(self):
        """B. '$45 billion' versus '45 employees' must not verify."""
        claim = {
            "claim_id": "clm_adv_b",
            "claim_text": "Global cybersecurity market reached $45 billion in value.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "billion",
            "geography": "Global",
            "evidence_ids": ["ev_adv_b"],
            "is_assumption": False,
        }
        evidence_map = {
            "ev_adv_b": {
                "evidence_id": "ev_adv_b",
                "title": "Tech firm expands",
                "excerpt": "The security firm now has 45 employees across its European offices.",
                "target_country": "Global",
            }
        }
        result = evaluate_claim(claim, evidence_map)
        self.assertNotEqual(result["verification_status"], "verified")
        self.assertEqual(result["verification_status"], "unverified")

    def test_adversarial_c_scale_conflict_billion_vs_million(self):
        """C. '$45 billion' versus '$45 million' must be contradicted."""
        claim = {
            "claim_id": "clm_adv_c",
            "claim_text": "Total Addressable Market is $45 billion.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "billion",
            "evidence_ids": ["ev_adv_c"],
            "is_assumption": False,
        }
        evidence_map = {
            "ev_adv_c": {
                "evidence_id": "ev_adv_c",
                "title": "Micro-mobility industry report",
                "excerpt": "The micro-mobility segment generated $45 million in annual revenue.",
                "target_country": "United States",
            }
        }
        result = evaluate_claim(claim, evidence_map)
        self.assertEqual(result["verification_status"], "contradicted")
        self.assertIn("Scale conflict", result["explanation"])

    def test_adversarial_d_future_forecast_vs_ancient_historical(self):
        """D. A 2026 claim supported only by an unrelated historical figure (e.g. from 2012) must not verify."""
        claim = {
            "claim_id": "clm_adv_d",
            "claim_text": "Market size forecast is $45 billion by 2026.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "billion",
            "relevant_date": "2026",
            "evidence_ids": ["ev_adv_d"],
            "is_assumption": False,
        }
        evidence_map = {
            "ev_adv_d": {
                "evidence_id": "ev_adv_d",
                "title": "Historical Archives (2012)",
                "excerpt": "Back in 2012, market revenue was estimated at $45 billion before restructuring.",
                "publication_date": "2012",
                "target_country": "United States",
            }
        }
        result = evaluate_claim(claim, evidence_map)
        self.assertNotEqual(result["verification_status"], "verified")
        self.assertEqual(result["verification_status"], "unverified")
        self.assertIn("Temporal baseline mismatch", result["explanation"])

    def test_adversarial_e_geographic_mismatch_us_vs_india(self):
        """E. A US claim supported by explicitly India-specific evidence must not verify."""
        claim = {
            "claim_id": "clm_adv_e",
            "claim_text": "US healthcare market TAM is $45 billion.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "billion",
            "geography": "United States",
            "evidence_ids": ["ev_adv_e"],
            "is_assumption": False,
        }
        evidence_map = {
            "ev_adv_e": {
                "evidence_id": "ev_adv_e",
                "title": "India Ministry of Health Analysis",
                "excerpt": "India healthcare market size reached $45 billion following national programs.",
                "target_country": "India",
            }
        }
        result = evaluate_claim(claim, evidence_map)
        self.assertNotEqual(result["verification_status"], "verified")
        self.assertEqual(result["verification_status"], "unverified")
        self.assertIn("Geographic scope mismatch", result["explanation"])

    def test_adversarial_f_matching_numbers_attached_to_different_metrics(self):
        """F. Matching numbers attached to different metrics (e.g. 15% CAGR vs 15% tax rate) must not verify."""
        claim = {
            "claim_id": "clm_adv_f",
            "claim_text": "Projected annual growth rate is 15% CAGR.",
            "category": "growth_rate",
            "numeric_value": 15.0,
            "unit": "%",
            "evidence_ids": ["ev_adv_f"],
            "is_assumption": False,
        }
        evidence_map = {
            "ev_adv_f": {
                "evidence_id": "ev_adv_f",
                "title": "Fiscal policy report",
                "excerpt": "The administration passed a 15% corporate tax rate alongside a 15% tariff on electronics.",
                "target_country": "United States",
            }
        }
        result = evaluate_claim(claim, evidence_map)
        self.assertNotEqual(result["verification_status"], "verified")
        self.assertEqual(result["verification_status"], "unverified")

    def test_adversarial_g_missing_units(self):
        """G. Raw number without monetary unit or scale indicator must not verify."""
        claim = {
            "claim_id": "clm_adv_g",
            "claim_text": "Market size is $45 billion in annual volume.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "billion",
            "evidence_ids": ["ev_adv_g"],
            "is_assumption": False,
        }
        evidence_map = {
            "ev_adv_g": {
                "evidence_id": "ev_adv_g",
                "title": "Statistical Appendix",
                "excerpt": "Refer to sample 45 in appendix C for survey distribution methodology.",
                "target_country": "United States",
            }
        }
        result = evaluate_claim(claim, evidence_map)
        self.assertNotEqual(result["verification_status"], "verified")
        self.assertEqual(result["verification_status"], "unverified")

    def test_adversarial_h_missing_dates(self):
        """H. Missing dates on a specific target forecast year yields conservative partially_verified status."""
        claim = {
            "claim_id": "clm_adv_h",
            "claim_text": "US EdTech market size will reach $45 billion by 2026.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "billion",
            "geography": "United States",
            "relevant_date": "2026",
            "evidence_ids": ["ev_adv_h"],
            "is_assumption": False,
        }
        evidence_map = {
            "ev_adv_h": {
                "evidence_id": "ev_adv_h",
                "title": "EdTech Market Analysis",
                "excerpt": "The US EdTech market reached $45 billion in market size.",
                "publication_date": None,
                "target_country": "United States",
            }
        }
        result = evaluate_claim(claim, evidence_map)
        self.assertEqual(result["verification_status"], "partially_verified")
        self.assertIn("target year (2026) timeframe was unverified", result["explanation"])

    def test_adversarial_i_conflicting_source_figures(self):
        """I. Conflicting source figures and declining trends yield contradicted status."""
        claim = {
            "claim_id": "clm_adv_i",
            "claim_text": "SaaS industry experiencing 20% annual growth.",
            "category": "growth_rate",
            "numeric_value": 20.0,
            "unit": "%",
            "evidence_ids": ["ev_adv_i"],
            "is_assumption": False,
        }
        evidence_map = {
            "ev_adv_i": {
                "evidence_id": "ev_adv_i",
                "title": "Sector Contraction Report",
                "excerpt": "The enterprise SaaS market showed a sharp drop of 20% down from previous fiscal benchmarks.",
                "target_country": "United States",
            }
        }
        result = evaluate_claim(claim, evidence_map)
        self.assertEqual(result["verification_status"], "contradicted")

    def test_adversarial_j_genuinely_aligned_claim_and_evidence(self):
        """J. A genuinely aligned claim and evidence excerpt receives verified status."""
        claim = {
            "claim_id": "clm_adv_j",
            "claim_text": "US healthcare market TAM will reach $45 billion in 2026.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "billion",
            "geography": "United States",
            "relevant_date": "2026",
            "evidence_ids": ["ev_adv_j"],
            "is_assumption": False,
        }
        evidence_map = {
            "ev_adv_j": {
                "evidence_id": "ev_adv_j",
                "title": "US Healthcare Technology Market Sizing 2024",
                "excerpt": "The US healthcare market TAM is projected to grow to $45 billion by 2026 with rapid digital adoption.",
                "publication_date": "2024",
                "target_country": "United States",
            }
        }
        result = evaluate_claim(claim, evidence_map)
        self.assertEqual(result["verification_status"], "verified")
        self.assertIn("Verified against source", result["explanation"])

    # ──────────────────────────────────────────────────────────────────────────
    # CURRENCY VERIFICATION TESTS (A THROUGH F)
    # ──────────────────────────────────────────────────────────────────────────

    def test_currency_a_usd_vs_inr_conflict(self):
        """a. $45 billion versus ₹45 billion must result in contradicted status."""
        claim = {
            "claim_id": "clm_curr_a",
            "claim_text": "Global market TAM is $45 billion in 2026.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "billion",
            "evidence_ids": ["ev_curr_a"],
            "is_assumption": False,
        }
        evidence_map = {
            "ev_curr_a": {
                "evidence_id": "ev_curr_a",
                "title": "India Sector Report",
                "excerpt": "Total annual market size reached ₹45 billion with strong domestic demand.",
            }
        }
        result = evaluate_claim(claim, evidence_map)
        self.assertEqual(result["verification_status"], "contradicted")
        self.assertIn("Currency conflict", result["explanation"])

    def test_currency_b_usd_vs_eur_conflict(self):
        """b. $45 billion versus €45 billion must result in contradicted status."""
        claim = {
            "claim_id": "clm_curr_b",
            "claim_text": "Global enterprise software market size reached $45 billion.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "billion",
            "evidence_ids": ["ev_curr_b"],
            "is_assumption": False,
        }
        evidence_map = {
            "ev_curr_b": {
                "evidence_id": "ev_curr_b",
                "title": "European Software Overview",
                "excerpt": "The enterprise software segment was valued at €45 billion in recent annual figures.",
            }
        }
        result = evaluate_claim(claim, evidence_map)
        self.assertEqual(result["verification_status"], "contradicted")
        self.assertIn("Currency conflict", result["explanation"])

    def test_currency_c_usd_claim_vs_unstated_currency_evidence(self):
        """c. USD claim versus evidence with no explicit currency yields conservative partially_verified status."""
        claim = {
            "claim_id": "clm_curr_c",
            "claim_text": "Market size will reach $45 billion in annual revenue.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "billion",
            "evidence_ids": ["ev_curr_c"],
            "is_assumption": False,
        }
        evidence_map = {
            "ev_curr_c": {
                "evidence_id": "ev_curr_c",
                "title": "Global Industry Survey",
                "excerpt": "Total market revenue reached 45 billion across commercial sectors.",
            }
        }
        result = evaluate_claim(claim, evidence_map)
        self.assertEqual(result["verification_status"], "partially_verified")
        self.assertIn("currency unit (USD) was unstated", result["explanation"])

    def test_currency_d_matching_usd_claim_and_evidence(self):
        """d. Matching USD claim and USD evidence fully verifies."""
        claim = {
            "claim_id": "clm_curr_d",
            "claim_text": "Healthcare technology TAM is $45 billion.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "billion",
            "evidence_ids": ["ev_curr_d"],
            "is_assumption": False,
        }
        evidence_map = {
            "ev_curr_d": {
                "evidence_id": "ev_curr_d",
                "title": "Healthcare Market Brief 2024",
                "excerpt": "The healthcare market TAM is currently estimated at $45 billion with positive growth.",
            }
        }
        result = evaluate_claim(claim, evidence_map)
        self.assertEqual(result["verification_status"], "verified")
        self.assertIn("Verified against source", result["explanation"])

    def test_currency_e_unrelated_passage_currency_isolated(self):
        """e. Two currencies mentioned in text: local window around matched figure is isolated."""
        claim = {
            "claim_id": "clm_curr_e",
            "claim_text": "Market size is $45 billion.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "billion",
            "evidence_ids": ["ev_curr_e"],
            "is_assumption": False,
        }
        # Text mentions €5M far away, but the relevant market figure is $45 billion
        evidence_map = {
            "ev_curr_e": {
                "evidence_id": "ev_curr_e",
                "title": "Global Tech Brief",
                "excerpt": "Seed grants of €5 million were distributed. In broader sector trends, total market size reached $45 billion.",
            }
        }
        result = evaluate_claim(claim, evidence_map)
        self.assertEqual(result["verification_status"], "verified")

    def test_currency_f_mismatch_never_classified_as_verified(self):
        """f. A currency mismatch must never be classified as verified."""
        claim = {
            "claim_id": "clm_curr_f",
            "claim_text": "TAM is $45 billion.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "billion",
            "evidence_ids": ["ev_curr_f"],
            "is_assumption": False,
        }
        evidence_map = {
            "ev_curr_f": {
                "evidence_id": "ev_curr_f",
                "title": "UK Analysis",
                "excerpt": "Total sector market size is £45 billion.",
            }
        }
        result = evaluate_claim(claim, evidence_map)
        self.assertNotEqual(result["verification_status"], "verified")
        self.assertEqual(result["verification_status"], "contradicted")

    # ══════════════════════════════════════════════════════════════════════════
    # TASK 1: Geographic Claim Verification Regression Tests
    # ══════════════════════════════════════════════════════════════════════════
    def test_task1_a_india_claim_global_evidence(self):
        """A. India-specific claim + Global evidence must NOT be marked verified."""
        claim = {
            "claim_id": "clm_t1_a",
            "claim_text": "India fintech market size is $45 billion.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "billion",
            "geography": "India",
            "relevant_date": "2024",
            "evidence_ids": ["ev_t1_a"],
        }
        evidence_map = {
            "ev_t1_a": {
                "evidence_id": "ev_t1_a",
                "title": "Global Fintech Report",
                "excerpt": "Global fintech market reached $45 billion in 2024.",
                "target_country": "Global",
                "publication_date": "2024",
            }
        }
        res = evaluate_claim(claim, evidence_map)
        self.assertNotEqual(res["verification_status"], "verified")
        self.assertEqual(res["verification_status"], "partially_verified")
        self.assertIn("geographic scope", res["explanation"].lower())

    def test_task1_b_india_claim_india_evidence(self):
        """B. India-specific claim + India-specific evidence -> verified."""
        claim = {
            "claim_id": "clm_t1_b",
            "claim_text": "India fintech market size is $45 billion.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "billion",
            "geography": "India",
            "relevant_date": "2024",
            "evidence_ids": ["ev_t1_b"],
        }
        evidence_map = {
            "ev_t1_b": {
                "evidence_id": "ev_t1_b",
                "title": "India Fintech Report",
                "excerpt": "India fintech market reached $45 billion in 2024.",
                "target_country": "India",
                "publication_date": "2024",
            }
        }
        res = evaluate_claim(claim, evidence_map)
        self.assertEqual(res["verification_status"], "verified")

    def test_task1_c_global_claim_global_evidence(self):
        """C. Global claim + Global evidence -> verified."""
        claim = {
            "claim_id": "clm_t1_c",
            "claim_text": "Global SaaS market size is $100 billion.",
            "category": "market_size",
            "numeric_value": 100.0,
            "unit": "billion",
            "geography": "Global",
            "relevant_date": "2024",
            "evidence_ids": ["ev_t1_c"],
        }
        evidence_map = {
            "ev_t1_c": {
                "evidence_id": "ev_t1_c",
                "title": "Worldwide SaaS Market",
                "excerpt": "Global SaaS market size reached $100 billion in 2024.",
                "target_country": "Global",
                "publication_date": "2024",
            }
        }
        res = evaluate_claim(claim, evidence_map)
        self.assertEqual(res["verification_status"], "verified")

    def test_task1_d_india_claim_us_evidence(self):
        """D. India-specific claim + US evidence -> unverified geographic mismatch."""
        claim = {
            "claim_id": "clm_t1_d",
            "claim_text": "India fintech market size is $45 billion.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "billion",
            "geography": "India",
            "relevant_date": "2024",
            "evidence_ids": ["ev_t1_d"],
        }
        evidence_map = {
            "ev_t1_d": {
                "evidence_id": "ev_t1_d",
                "title": "US Market Sizing",
                "excerpt": "US fintech market size reached $45 billion in 2024.",
                "target_country": "United States",
                "publication_date": "2024",
            }
        }
        res = evaluate_claim(claim, evidence_map)
        self.assertEqual(res["verification_status"], "unverified")
        self.assertIn("geographic scope mismatch", res["explanation"].lower())

    def test_task1_e_missing_evidence_geography(self):
        """E. Missing evidence geography must NOT verify regional claim without regional proof."""
        claim = {
            "claim_id": "clm_t1_e",
            "claim_text": "India fintech market size is $45 billion.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "billion",
            "geography": "India",
            "relevant_date": "2024",
            "evidence_ids": ["ev_t1_e"],
        }
        evidence_map = {
            "ev_t1_e": {
                "evidence_id": "ev_t1_e",
                "title": "Generic Report",
                "excerpt": "Fintech market size was reported at $45 billion.",
                "target_country": None,
                "publication_date": "2024",
            }
        }
        res = evaluate_claim(claim, evidence_map)
        self.assertNotEqual(res["verification_status"], "verified")
        self.assertIn("regional", res["explanation"].lower())

    def test_task1_f_global_evidence_mentioning_india_casually(self):
        """F. Global evidence mentioning India casually cannot verify Indian regional metric."""
        claim = {
            "claim_id": "clm_t1_f",
            "claim_text": "India fintech market size is $45 billion.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "billion",
            "geography": "India",
            "relevant_date": "2024",
            "evidence_ids": ["ev_t1_f"],
        }
        evidence_map = {
            "ev_t1_f": {
                "evidence_id": "ev_t1_f",
                "title": "Global Tech Operations",
                "excerpt": "Global fintech market reached $45 billion; firms maintain operations in India and UK.",
                "target_country": "Global",
                "publication_date": "2024",
            }
        }
        res = evaluate_claim(claim, evidence_map)
        self.assertNotEqual(res["verification_status"], "verified")
        self.assertIn(res["verification_status"], ("partially_verified", "unverified"))

    # ══════════════════════════════════════════════════════════════════════════
    # TASK 2: Temporal Claim Verification Regression Tests
    # ══════════════════════════════════════════════════════════════════════════
    def test_task2_a_claim_2024_evidence_forecast_2030(self):
        """A. Claim year 2024 + evidence forecast year 2030 -> unverified."""
        claim = {
            "claim_id": "clm_t2_a",
            "claim_text": "Market size in 2024 is $45 billion.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "billion",
            "relevant_date": "2024",
            "evidence_ids": ["ev_t2_a"],
        }
        evidence_map = {
            "ev_t2_a": {
                "evidence_id": "ev_t2_a",
                "title": "Future Projections 2030",
                "excerpt": "The market is projected to reach $45 billion by 2030.",
                "publication_date": "2024",
            }
        }
        res = evaluate_claim(claim, evidence_map)
        self.assertEqual(res["verification_status"], "unverified")
        self.assertIn("forecast", res["explanation"].lower())

    def test_task2_b_claim_2024_evidence_year_2023(self):
        """B. Claim year 2024 + evidence year 2023 -> verified (within 2-yr tolerance)."""
        claim = {
            "claim_id": "clm_t2_b",
            "claim_text": "Market size in 2024 was $45 billion.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "billion",
            "relevant_date": "2024",
            "evidence_ids": ["ev_t2_b"],
        }
        evidence_map = {
            "ev_t2_b": {
                "evidence_id": "ev_t2_b",
                "title": "Recent Market Sizing",
                "excerpt": "Market size was $45 billion in 2023.",
                "publication_date": "2023",
            }
        }
        res = evaluate_claim(claim, evidence_map)
        self.assertEqual(res["verification_status"], "verified")

    def test_task2_c_claim_2024_evidence_year_2024(self):
        """C. Claim year 2024 + evidence year 2024 -> verified."""
        claim = {
            "claim_id": "clm_t2_c",
            "claim_text": "Market size in 2024 was $45 billion.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "billion",
            "relevant_date": "2024",
            "evidence_ids": ["ev_t2_c"],
        }
        evidence_map = {
            "ev_t2_c": {
                "evidence_id": "ev_t2_c",
                "title": "2024 Sizing Report",
                "excerpt": "Market size reached $45 billion in 2024.",
                "publication_date": "2024",
            }
        }
        res = evaluate_claim(claim, evidence_map)
        self.assertEqual(res["verification_status"], "verified")

    def test_task2_d_claim_2030_evidence_year_2024(self):
        """D. Claim year 2030 + evidence historical year 2024 -> unverified (> 2 yr diff)."""
        claim = {
            "claim_id": "clm_t2_d",
            "claim_text": "Projected market size for 2030 is $45 billion.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "billion",
            "relevant_date": "2030",
            "evidence_ids": ["ev_t2_d"],
        }
        evidence_map = {
            "ev_t2_d": {
                "evidence_id": "ev_t2_d",
                "title": "2024 Market Size",
                "excerpt": "Historical market size was $45 billion in 2024.",
                "publication_date": "2024",
            }
        }
        res = evaluate_claim(claim, evidence_map)
        self.assertEqual(res["verification_status"], "unverified")

    def test_task2_e_missing_claim_year(self):
        """E. Missing claim year evaluated safely as unknown date."""
        claim = {
            "claim_id": "clm_t2_e",
            "claim_text": "Market size is $45 billion.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "billion",
            "relevant_date": None,
            "evidence_ids": ["ev_t2_e"],
        }
        evidence_map = {
            "ev_t2_e": {
                "evidence_id": "ev_t2_e",
                "title": "Market Size",
                "excerpt": "Market size reached $45 billion in 2024.",
                "publication_date": "2024",
            }
        }
        res = evaluate_claim(claim, evidence_map)
        self.assertEqual(res["verification_status"], "verified")

    def test_task2_f_missing_evidence_year(self):
        """F. Missing evidence year remains unknown rather than fabricated."""
        claim = {
            "claim_id": "clm_t2_f",
            "claim_text": "Market size in 2024 was $45 billion.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "billion",
            "relevant_date": "2024",
            "evidence_ids": ["ev_t2_f"],
        }
        evidence_map = {
            "ev_t2_f": {
                "evidence_id": "ev_t2_f",
                "title": "Market Size",
                "excerpt": "Sector market size was reported at $45 billion.",
                "publication_date": None,
            }
        }
        res = evaluate_claim(claim, evidence_map)
        self.assertEqual(res["verification_status"], "partially_verified")
        self.assertIn("year", res["explanation"].lower())

    def test_task2_g_future_forecast_for_present_day_claim(self):
        """G. Future forecast modality cannot verify present-day observation."""
        claim = {
            "claim_id": "clm_t2_g",
            "claim_text": "Present-day market size is $45 billion.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "billion",
            "relevant_date": "2024",
            "evidence_ids": ["ev_t2_g"],
        }
        evidence_map = {
            "ev_t2_g": {
                "evidence_id": "ev_t2_g",
                "title": "Analyst Forecast",
                "excerpt": "The market is forecast to reach $45 billion by 2029.",
                "publication_date": "2024",
            }
        }
        res = evaluate_claim(claim, evidence_map)
        self.assertEqual(res["verification_status"], "unverified")
        self.assertIn("forecast", res["explanation"].lower())

    # ══════════════════════════════════════════════════════════════════════════
    # TASK 6: Non-Arbitrary Evidence Selection Regression Test
    # ══════════════════════════════════════════════════════════════════════════
    def test_task6_matching_evidence_after_first_three_items(self):
        """Task 6: Matching evidence at index 4 or 5 must NOT be truncated."""
        evidence_list = [
            {"evidence_id": "ev_0", "title": "Competitor Alpha Overview", "excerpt": "Alpha raised Series A.", "url": "https://alpha.com"},
            {"evidence_id": "ev_1", "title": "Competitor Beta Pricing", "excerpt": "Beta charges $99/mo.", "url": "https://beta.com"},
            {"evidence_id": "ev_2", "title": "Regulatory Framework", "excerpt": "Compliance with GDPR.", "url": "https://gdpr.eu"},
            {"evidence_id": "ev_3", "title": "Tech Stack Discussion", "excerpt": "Python and Postgres.", "url": "https://stack.com"},
            {"evidence_id": "ev_4", "title": "Industry Market Size Report", "excerpt": "Total addressable market reached $75 billion in 2024.", "target_country": "India", "publication_date": "2024", "url": "https://market.com"},
        ]
        market_data = {
            "tam": "$75B in 2024",
            "tam_value": 75.0,
            "sam": "$15B in 2024",
            "sam_value": 15.0,
            "som": "$2B in 2024",
            "som_value": 2.0,
        }
        claims = extract_claims_from_market_data(market_data, "India", evidence_list)
        # Find TAM claim
        tam_claim = next((c for c in claims if "tam" in c.get("claim_text", "").lower() or c.get("category") == "market_size"), None)
        self.assertIsNotNone(tam_claim)
        # Check that ev_4 was attached despite being at index 4!
        self.assertIn("ev_4", tam_claim["evidence_ids"])
        
        # Verify the claim
        ev_map = {e["evidence_id"]: e for e in evidence_list}
        res = evaluate_claim(tam_claim, ev_map)
        self.assertEqual(res["verification_status"], "verified")

    # ══════════════════════════════════════════════════════════════════════════
    # PHASE 3C: FINDING 1 — Evidence Passage Key Consistency
    # ══════════════════════════════════════════════════════════════════════════
    def test_finding1_a_snippet_only_evidence_verifies_numeric_claim(self):
        """Finding 1 (A): Evidence containing only 'snippet' must be evaluated and verify numeric claim."""
        claim = {
            "claim_id": "clm_snip_1",
            "claim_text": "Global EdTech market reached $45 billion in 2026.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "Billion",
            "currency": "USD",
            "geography": "Global",
            "relevant_date": "2026",
            "evidence_ids": ["ev_snip_only"],
        }
        evidence_map = {
            "ev_snip_only": {
                "evidence_id": "ev_snip_only",
                "title": "EdTech Industry Research 2026",
                "snippet": "Global EdTech market reached $45 billion in 2026 with strong growth.",
                "publication_date": "2026",
                "target_country": "Global",
            }
        }
        res = evaluate_claim(claim, evidence_map)
        self.assertEqual(res["verification_status"], "verified")

    def test_finding1_b_snippet_only_evidence_contradicts_conflicting_claim(self):
        """Finding 1 (B): Evidence containing only 'snippet' with conflicting number produces contradicted status."""
        claim = {
            "claim_id": "clm_snip_2",
            "claim_text": "Global EdTech market reached $45 billion in 2026.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "Billion",
            "currency": "USD",
            "geography": "Global",
            "relevant_date": "2026",
            "evidence_ids": ["ev_snip_conflict"],
        }
        evidence_map = {
            "ev_snip_conflict": {
                "evidence_id": "ev_snip_conflict",
                "title": "EdTech Market Contraction Report",
                "snippet": "Global EdTech market reached $45 million in 2026, far below expectations.",
                "publication_date": "2026",
                "target_country": "Global",
            }
        }
        res = evaluate_claim(claim, evidence_map)
        self.assertEqual(res["verification_status"], "contradicted")
        self.assertIn("Scale conflict", res["explanation"])

    def test_finding1_c_excerpt_only_evidence_continues_to_verify(self):
        """Finding 1 (C): Evidence containing only 'excerpt' continues to work seamlessly."""
        claim = {
            "claim_id": "clm_exc_1",
            "claim_text": "Global EdTech market reached $45 billion in 2026.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "Billion",
            "currency": "USD",
            "geography": "Global",
            "relevant_date": "2026",
            "evidence_ids": ["ev_exc_only"],
        }
        evidence_map = {
            "ev_exc_only": {
                "evidence_id": "ev_exc_only",
                "title": "EdTech Industry Research 2026",
                "excerpt": "Global EdTech market reached $45 billion in 2026 with strong growth.",
                "publication_date": "2026",
                "target_country": "Global",
            }
        }
        res = evaluate_claim(claim, evidence_map)
        self.assertEqual(res["verification_status"], "verified")

    def test_finding1_d_both_fields_follow_deterministic_precedence(self):
        """Finding 1 (D): When both 'excerpt' and 'snippet' exist, 'excerpt' takes precedence."""
        claim = {
            "claim_id": "clm_both_1",
            "claim_text": "Global EdTech market reached $45 billion in 2026.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "Billion",
            "currency": "USD",
            "geography": "Global",
            "relevant_date": "2026",
            "evidence_ids": ["ev_both"],
        }
        evidence_map = {
            "ev_both": {
                "evidence_id": "ev_both",
                "title": "EdTech Research",
                "excerpt": "Global EdTech market reached $45 billion in 2026.",
                "snippet": "General overview without market sizing figures.",
                "publication_date": "2026",
                "target_country": "Global",
            }
        }
        res = evaluate_claim(claim, evidence_map)
        self.assertEqual(res["verification_status"], "verified")

    def test_finding1_e_empty_or_missing_passage_never_verifies_claim(self):
        """Finding 1 (E): Empty or whitespace-only passage text never accidentally verifies a factual claim."""
        claim = {
            "claim_id": "clm_empty_1",
            "claim_text": "Global EdTech market reached $45 billion in 2026.",
            "category": "market_size",
            "numeric_value": 45.0,
            "unit": "Billion",
            "currency": "USD",
            "geography": "Global",
            "relevant_date": "2026",
            "evidence_ids": ["ev_empty"],
        }
        evidence_map = {
            "ev_empty": {
                "evidence_id": "ev_empty",
                "title": "Empty Source",
                "excerpt": "",
                "snippet": "   ",
                "publication_date": "2026",
                "target_country": "Global",
            }
        }
        res = evaluate_claim(claim, evidence_map)
        self.assertNotEqual(res["verification_status"], "verified")
        self.assertEqual(res["verification_status"], "unverified")

    # ══════════════════════════════════════════════════════════════════════════
    # PHASE 3C: FINDING 2 — Automatic SAM Claim Extraction
    # ══════════════════════════════════════════════════════════════════════════
    def test_finding2_a_sam_present_with_relevant_evidence_verifies(self):
        """Finding 2 (1): SAM value present with relevant evidence evaluates to verified."""
        market_data = {
            "tam": "$45B in 2026",
            "tam_value": 45.0,
            "sam": "$8B in 2026",
            "sam_value": 8.0,
            "som": "$400M in 2026",
            "som_value": 0.4,
        }
        evidence_list = [
            {
                "evidence_id": "ev_sam_1",
                "title": "K-12 Tutoring Market Sizing",
                "excerpt": "Serviceable addressable market (SAM) for online tutoring reached $8 billion in 2026.",
                "publication_date": "2026",
                "target_country": "India",
            }
        ]
        claims = extract_claims_from_market_data(market_data, "India", evidence_list)
        sam_claim = next((c for c in claims if "sam" in c.get("claim_id", "").lower()), None)
        self.assertIsNotNone(sam_claim)
        self.assertEqual(sam_claim["numeric_value"], 8.0)
        self.assertEqual(sam_claim["unit"], "Billion")
        self.assertEqual(sam_claim["geography"], "India")
        self.assertEqual(sam_claim["relevant_date"], "2026")

        ev_map = {e["evidence_id"]: e for e in evidence_list}
        res = evaluate_claim(sam_claim, ev_map)
        self.assertEqual(res["verification_status"], "verified")

    def test_finding2_b_sam_present_without_supporting_evidence_unverified(self):
        """Finding 2 (2): SAM value present without supporting evidence remains unverified."""
        market_data = {
            "tam": "$45B in 2026",
            "tam_value": 45.0,
            "sam": "$8B in 2026",
            "sam_value": 8.0,
        }
        # Evidence only discusses total market ($45B), does NOT contain SAM's $8B
        evidence_list = [
            {
                "evidence_id": "ev_tam_only",
                "title": "Overall Industry Report",
                "excerpt": "Total addressable market reached $45 billion in 2026.",
                "publication_date": "2026",
                "target_country": "India",
            }
        ]
        claims = extract_claims_from_market_data(market_data, "India", evidence_list)
        sam_claim = next((c for c in claims if "sam" in c.get("claim_id", "").lower()), None)
        self.assertIsNotNone(sam_claim)

        ev_map = {e["evidence_id"]: e for e in evidence_list}
        res = evaluate_claim(sam_claim, ev_map)
        self.assertNotEqual(res["verification_status"], "verified")

    def test_finding2_c_sam_value_missing_creates_no_fabricated_claim(self):
        """Finding 2 (3): Missing SAM value does NOT create a fabricated SAM claim."""
        market_data = {
            "tam": "$45B in 2026",
            "tam_value": 45.0,
            "som": "$400M in 2026",
            "som_value": 0.4,
        }
        claims = extract_claims_from_market_data(market_data, "India", [])
        sam_claim = next((c for c in claims if "sam" in c.get("claim_id", "").lower()), None)
        self.assertIsNone(sam_claim)

    def test_finding2_d_sam_using_different_year_from_tam(self):
        """Finding 2 (4): SAM using a different year from TAM is extracted with its own date."""
        market_data = {
            "tam": "$45B in 2024",
            "tam_value": 45.0,
            "sam": "$12B in 2028",
            "sam_value": 12.0,
        }
        claims = extract_claims_from_market_data(market_data, "Global", [])
        tam_claim = next(c for c in claims if "tam" in c["claim_id"])
        sam_claim = next(c for c in claims if "sam" in c["claim_id"])
        self.assertEqual(tam_claim["relevant_date"], "2024")
        self.assertEqual(sam_claim["relevant_date"], "2028")

    def test_finding2_e_sam_using_different_geographic_scope_from_tam(self):
        """Finding 2 (5): SAM using a different geographic scope from TAM preserves its geography."""
        market_data = {
            "tam": "$100B in Global market",
            "tam_value": 100.0,
            "sam": "$15B in India",
            "sam_value": 15.0,
        }
        claims = extract_claims_from_market_data(market_data, "Global", [])
        tam_claim = next(c for c in claims if "tam" in c["claim_id"])
        sam_claim = next(c for c in claims if "sam" in c["claim_id"])
        self.assertEqual(tam_claim["geography"], "Global")
        self.assertEqual(sam_claim["geography"], "India")

    def test_finding2_f_sam_currency_mismatch(self):
        """Finding 2 (6): SAM currency mismatch is detected against evidence currency."""
        market_data = {
            "sam": "€8B in 2026",
            "sam_value": 8.0,
        }
        evidence_list = [
            {
                "evidence_id": "ev_usd",
                "title": "US Market Study",
                "excerpt": "Serviceable addressable market (SAM) reached $8 billion in 2026.",
                "publication_date": "2026",
                "target_country": "Global",
            }
        ]
        claims = extract_claims_from_market_data(market_data, "Global", evidence_list)
        sam_claim = next(c for c in claims if "sam" in c["claim_id"])
        self.assertEqual(sam_claim["currency"], "EUR")

        # Evidence is in USD
        evidence_map = {e["evidence_id"]: e for e in evidence_list}
        res = evaluate_claim(sam_claim, evidence_map)
        self.assertNotEqual(res["verification_status"], "verified")
        self.assertEqual(res["verification_status"], "contradicted")
        self.assertIn("Currency conflict", res["explanation"])

    def test_finding2_g_existing_tam_and_som_extraction_remains_unchanged(self):
        """Finding 2 (7): Existing TAM and SOM extraction remains backward compatible."""
        market_data = {
            "tam": "$45B in 2026",
            "tam_value": 45.0,
            "sam": "$8B in 2026",
            "sam_value": 8.0,
            "som": "$400M capture target",
            "som_value": 0.4,
        }
        claims = extract_claims_from_market_data(market_data, "United States", [])
        tam_claim = next(c for c in claims if "tam" in c["claim_id"])
        som_claim = next(c for c in claims if "som" in c["claim_id"])
        self.assertEqual(tam_claim["numeric_value"], 45.0)
        self.assertEqual(tam_claim["is_assumption"], False)
        self.assertEqual(som_claim["numeric_value"], 0.4)
        self.assertEqual(som_claim["is_assumption"], True)
        self.assertEqual(som_claim["verification_status"], "assumption")


if __name__ == "__main__":
    unittest.main()


