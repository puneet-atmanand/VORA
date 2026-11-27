"""
Offline End-to-End Integration Tests: Compiled LangGraph Workflow
=================================================================
Tests the real compiled LangGraph validation graph with offline dependencies:
1. Valid startup input enters the real workflow.
2. Mocked collectors return structured evidence (including snippet-only records).
3. Evidence survives parallel agent execution and state merging.
4. Passage text, IDs, dates, URLs, currencies, and geographic scopes are preserved.
5. Claims extraction automatically generates TAM, SAM, and SOM claims.
6. Claims reach evaluate_claim() with referenced evidence.
7. Verification statuses (verified, partially_verified, contradicted, assumption) survive downstream.
8. Financial validation warnings remain distinct from factual verification.
9. Contradicted or unverified claims are never silently upgraded.
10. Deterministic scoring safeguards enforce market_size caps.
11. Final state serializes cleanly into Pydantic ReportData schema.
12. PDF report generation preserves verification metadata and warnings.

Zero external HTTP calls, zero live DB / Redis connections, zero AI API quota.
"""
import os
import sys
import unittest
import asyncio
from unittest.mock import patch, AsyncMock

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from models.schemas import ReportData
from models.state import AgentState
from agents.graph import get_validation_graph
from services.pdf_generator import generate_pdf_report
from utils.real_data_collector import CollectorResult


class TestCompiledGraphPipeline(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        # Disable Redis for pure offline testing
        from config import settings
        settings.redis_url = ""

    def _extract_pdf_text(self, pdf_bytes: bytes) -> str:
        """Decompress and extract text strings from ReportLab PDF byte stream."""
        import base64
        import zlib
        import re
        pos = 0
        found = []
        while True:
            s_idx = pdf_bytes.find(b'stream\n', pos)
            if s_idx == -1:
                break
            data_start = s_idx + len(b'stream\n')
            e_idx = pdf_bytes.find(b'endstream', data_start)
            raw = pdf_bytes[data_start:e_idx].strip()
            if not raw.startswith(b'<~'):
                raw = b'<~' + raw
            if not raw.endswith(b'~>'):
                raw = raw + b'~>'
            try:
                decomp = zlib.decompress(base64.a85decode(raw, adobe=True))
                clean_decomp = decomp.replace(b'\\(', b'(').replace(b'\\)', b')')
                found.append(clean_decomp.decode('latin1', errors='ignore'))
                for m in re.finditer(rb'\((.*?)\)', clean_decomp):
                    found.append(m.group(1).decode('latin1', errors='ignore'))
            except Exception:
                pass
            pos = e_idx + 9
        return ' '.join(found)

    @patch("agents.agents.get_world_bank_data", new_callable=AsyncMock)
    @patch("agents.agents.duckduckgo_search", new_callable=AsyncMock)
    @patch("agents.agents.gather_regulatory_data", new_callable=AsyncMock)
    @patch("agents.agents.gather_funding_intelligence", new_callable=AsyncMock)
    @patch("agents.agents.gather_competitor_intelligence", new_callable=AsyncMock)
    @patch("agents.agents.gather_market_intelligence", new_callable=AsyncMock)
    @patch("agents.agents.call_llm_json", new_callable=AsyncMock)
    @patch("agents.graph.staggered_gather")
    async def test_compiled_graph_e2e_evidence_flow_and_verification(
        self,
        mock_gather,
        mock_llm,
        mock_market_collector,
        mock_comp_collector,
        mock_funding_collector,
        mock_reg_collector,
        mock_ddg,
        mock_wb,
    ):
        """
        Verify complete end-to-end path through real compiled LangGraph with mocked collectors.
        Includes at least one evidence object containing 'snippet' rather than 'excerpt'.
        """
        async def fast_gather(*coros, delay=0):
            return await asyncio.gather(*coros, return_exceptions=True)
        mock_gather.side_effect = fast_gather

        mock_ddg.return_value = []
        mock_wb.return_value = {}

        # 1. Mock Collectors with structured evidence
        # IMPORTANT: 'ev_tam_snip' uses ONLY 'snippet' (Finding 1)
        # 'ev_sam_exc' uses 'excerpt' (Finding 2)
        # 'ev_sam_ex2' shares URL with 'ev_sam_exc' but has distinct excerpt
        mock_evidence = [
            {
                "evidence_id": "ev_tam_snip",
                "url": "https://edtechresearch.org/report2026",
                "title": "Global EdTech Market 2026 Census",
                "snippet": "The total addressable market (TAM) for EdTech reached $45 billion in 2026.",
                "target_country": "Global",
                "publication_date": "2026-01-15",
                "source_type": "search_result",
                "publisher": "EdTech Research",
            },
            {
                "evidence_id": "ev_sam_exc",
                "url": "https://samresearch.org/tam-sam",
                "title": "K12 Serviceable Market Sizing",
                "excerpt": "The serviceable addressable market (SAM) is valued at $8 billion in 2026.",
                "target_country": "Global",
                "publication_date": "2026-02-01",
                "source_type": "industry_report",
                "publisher": "SAM Research",
            },
            {
                "evidence_id": "ev_sam_ex2",
                "url": "https://samresearch.org/tam-sam",
                "title": "K12 Serviceable Market Sizing Regional",
                "excerpt": "The serviceable segment continues expanding at double digit rates.",
                "target_country": "Global",
                "publication_date": "2026-02-01",
                "source_type": "industry_report",
                "publisher": "SAM Research",
            },
        ]
        mock_market_collector.return_value = {
            "raw_text": "Live market sizing data from primary research.\n• [Web] TAM: reached $45 billion in 2026.",
            "sources": ["https://edtechresearch.org/report2026", "https://samresearch.org/tam-sam"],
            "evidence": mock_evidence,
            "world_bank": {"gdp": "3.5T", "internet_penetration": "85%"},
            "country_info": {"name": "Global"},
            "resolved_country": "Global",
            "sources_count": len(mock_evidence),
            "queries_used": {"tam": "global edtech market size 2026"},
        }

        comp_ev = [
            {
                "evidence_id": "ev_comp_1",
                "url": "https://news.ycombinator.com/item?id=123",
                "title": "HN EdTech Discussion",
                "snippet": "Incumbents like Duolingo have high retention but focus on languages.",
                "target_country": "Global",
                "publication_date": "2025-11-20",
                "source_type": "news",
                "publisher": "Hacker News",
            }
        ]
        mock_comp_collector.return_value = CollectorResult("Competitor landscape: Duolingo and Khan Academy are major players.", evidence=comp_ev)
        mock_funding_collector.return_value = CollectorResult("Funding landscape", evidence=[])
        mock_reg_collector.return_value = CollectorResult("Regulatory landscape", evidence=[])

        # 2. Mock LLM responses per agent prompt
        async def fake_call_llm(prompt, *args, **kwargs):
            p = prompt.upper()
            if "SCORING EXPERT" in p or "VIABILITY SCORING" in p:
                return {
                    "overall_score": 86,
                    "verdict": "Strong",
                    "score_breakdown": {
                        "market_size": 22,
                        "competition": 17,
                        "revenue_model": 13,
                        "risk_profile": 12,
                        "funding_readiness": 8,
                        "idea_clarity": 9,
                        "differentiation": 5,
                    },
                    "score_explanations": {
                        "market_size": "Well supported by market sizing data.",
                    },
                    "executive_summary": "Highly promising EdTech platform with verified market metrics.",
                    "action_plan": ["Complete core tutor model", "Run pilot with 500 students"],
                }
            elif "MARKET INTELLIGENCE" in p or "MARKET_PROMPT" in p:
                return {
                    "tam": "$45B in 2026",
                    "sam": "$8B in 2026",
                    "som": "$400M in 2026 capture target",
                    "tam_value": 45000000000,
                    "sam_value": 8000000000,
                    "som_value": 400000000,
                    "market_size": "Global EdTech market reached $45 billion in 2026.",
                    "industry_growth": "Growing at 15.5% CAGR",
                    "growth_rate": 15.5,
                    "five_year_projections": [
                        {"year": 2025, "value": 50000000000, "label": "$50B"},
                        {"year": 2026, "value": 57500000000, "label": "$57.5B"},
                        {"year": 2027, "value": 66100000000, "label": "$66.1B"},
                        {"year": 2028, "value": 76000000000, "label": "$76B"},
                        {"year": 2029, "value": 87400000000, "label": "$87.4B"},
                    ],
                    "trends": ["AI Tutors", "Adaptive Learning"],
                    "opportunities": ["B2B University Licensing"],
                }
            elif "COMPETITOR" in p:
                return {
                    "competitors": [
                        {
                            "name": "Duolingo",
                            "type": "direct",
                            "description": "Gamified learning platform",
                            "pricing": "$10/mo",
                            "funding": "$180M",
                            "target_audience": "Consumers",
                            "revenue_model": "Subscription",
                        }
                    ]
                }
            elif "SWOT" in p:
                return {
                    "strengths": ["Proprietary speech engine"],
                    "weaknesses": ["Small early team"],
                    "opportunities": ["Global expansion"],
                    "threats": ["Big tech entry"],
                }
            elif "PERSONA" in p:
                return {
                    "personas": [
                        {
                            "name": "College Student Alex",
                            "pain_points": ["Expensive private tutors"],
                            "willingness_to_pay": "$25/mo",
                        }
                    ]
                }
            elif "REVENUE" in p:
                return {
                    "pricing_strategy": "Freemium with tiering",
                    "projected_arpu": 25.0,
                    "streams": ["Subscription", "Institution License"],
                }
            elif "RISK" in p:
                return {
                    "risk_flags": [
                        {
                            "title": "Model Hallucinations",
                            "severity": "Medium",
                            "description": "Incorrect pedagogical explanations",
                            "mitigation": "Curriculum verification layer",
                        }
                    ]
                }
            elif "REFINEMENT" in p:
                return {
                    "pivots": ["Focus initially on STEM subjects"],
                    "positioning": "Always-available personalized tutor",
                }
            elif "FUNDING" in p:
                return {
                    "recommended_stage": "Seed",
                    "target_raise": "$1.5M",
                    "potential_investors": ["Learn Capital", "Reach Capital"],
                }
            elif "PITCH DECK" in p:
                return {
                    "slides": [{"title": "Vision", "bullets": ["Transforming education"]}]
                }
            return {}

        mock_llm.side_effect = fake_call_llm

        # 3. Build initial state and run the REAL compiled LangGraph
        initial_state: AgentState = {
            "project_id": "proj_e2e_full",
            "user_id": "usr_e2e_1",
            "startup_name": "TutorAI",
            "idea": "Interactive voice tutor for K-12 students",
            "industry": "EdTech",
            "target_customers": "K-12 students and parents",
            "target_country": "Global",
            "business_model": "Subscription",
            "current_stage": "MVP",
            "key_competitors": "Duolingo",
            "unique_differentiator": "Real-time conversational voice tutor",
            "market_data": None,
            "competitor_data": None,
            "swot_data": None,
            "personas": None,
            "revenue_models": None,
            "risk_flags": None,
            "refinement_suggestions": None,
            "funding_data": None,
            "score_breakdown": None,
            "score_explanations": None,
            "overall_score": None,
            "verdict": None,
            "executive_summary": None,
            "action_plan": None,
            "sources": [],
            "evidence": [],
            "claims": [],
            "financial_validation": None,
            "messages": [],
            "errors": [],
            "completed_agents": [],
        }

        graph = get_validation_graph()
        final_state = await graph.ainvoke(initial_state)

        # 4. Verify Execution and Agent Completion
        self.assertIn("market_agent", final_state.get("completed_agents", []))
        self.assertIn("competitor_agent", final_state.get("completed_agents", []))
        self.assertEqual(len(final_state.get("errors", [])), 0)

        # 5. Verify Evidence Preservation & Merging
        evidence_list = final_state.get("evidence", [])
        evidence_ids = {e["evidence_id"] for e in evidence_list}
        self.assertIn("ev_tam_snip", evidence_ids)
        self.assertIn("ev_sam_exc", evidence_ids)
        self.assertIn("ev_sam_ex2", evidence_ids)
        self.assertIn("ev_comp_1", evidence_ids)

        # Distinct excerpts sharing a URL survive deduplication
        sam_url_records = [e for e in evidence_list if e.get("url") == "https://samresearch.org/tam-sam"]
        self.assertEqual(len(sam_url_records), 2)

        # Snippet-only record preserves its passage and metadata
        tam_snip_rec = next(e for e in evidence_list if e["evidence_id"] == "ev_tam_snip")
        self.assertIn("reached $45 billion", tam_snip_rec.get("snippet", ""))
        self.assertEqual(tam_snip_rec.get("target_country"), "Global")
        self.assertEqual(tam_snip_rec.get("publication_date"), "2026-01-15")

        # 6. Verify Claims Extraction (TAM, SAM, SOM)
        claims = final_state.get("claims", [])
        tam_claim = next((c for c in claims if "tam" in c.get("claim_id", "")), None)
        sam_claim = next((c for c in claims if "sam" in c.get("claim_id", "")), None)
        som_claim = next((c for c in claims if "som" in c.get("claim_id", "")), None)

        self.assertIsNotNone(tam_claim, "TAM claim must be extracted automatically")
        self.assertIsNotNone(sam_claim, "SAM claim must be extracted automatically")
        self.assertIsNotNone(som_claim, "SOM claim must be extracted automatically")

        # 7. Verify Claim Verification Statuses
        # TAM claim evaluated using snippet-only evidence and verified
        self.assertEqual(tam_claim["verification_status"], "verified")
        # SAM claim evaluated using excerpt evidence and verified
        self.assertEqual(sam_claim["verification_status"], "verified")
        # SOM claim recognized as assumption
        self.assertEqual(som_claim["verification_status"], "assumption")
        self.assertTrue(som_claim["is_assumption"])

        # 8. Verify Financial Validation & Distinction from Verification
        fin_val = final_state.get("financial_validation")
        self.assertIsNotNone(fin_val)
        self.assertTrue(fin_val.get("is_valid"))
        self.assertTrue(fin_val.get("mathematically_valid"))

        # 9. Verify Deterministic Scoring
        overall_score = final_state.get("overall_score")
        verdict = final_state.get("verdict")
        self.assertEqual(overall_score, 86)
        self.assertEqual(verdict, "Exceptional")

        # 10. Verify Schema Serialization into ReportData
        report_dict = {
            "id": "rep_e2e_123",
            "project_id": "proj_e2e_full",
            "startup_name": "TutorAI",
            "industry": "EdTech",
            "target_country": "Global",
            "overall_score": overall_score,
            "verdict": verdict,
            "executive_summary": final_state.get("executive_summary", ""),
            "market_data": final_state.get("market_data"),
            "competitor_data": final_state.get("competitor_data"),
            "swot_data": final_state.get("swot_data"),
            "personas": final_state.get("personas") or [],
            "revenue_models": final_state.get("revenue_models") or [],
            "risk_flags": final_state.get("risk_flags") or [],
            "refinement_suggestions": final_state.get("refinement_suggestions") or [],
            "funding_data": final_state.get("funding_data"),
            "score_breakdown": final_state.get("score_breakdown"),
            "score_explanations": final_state.get("score_explanations"),
            "action_plan": final_state.get("action_plan") or [],
            "sources": final_state.get("sources") or [],
            "evidence": final_state.get("evidence") or [],
            "claims": final_state.get("claims") or [],
            "financial_validation": final_state.get("financial_validation"),
            "pitch_deck_data": final_state.get("pitch_deck"),
            "created_at": "2026-10-27T12:00:00",
        }
        report_obj = ReportData(**report_dict)
        self.assertEqual(report_obj.startup_name, "TutorAI")
        self.assertEqual(len(report_obj.evidence), 4)
        self.assertGreaterEqual(len(report_obj.claims), 3)

        # 11. Verify PDF Document Generation with Badges
        pdf_bytes = generate_pdf_report(report_dict)
        self.assertIsInstance(pdf_bytes, bytes)
        self.assertGreater(len(pdf_bytes), 1500)

        pdf_text = self._extract_pdf_text(pdf_bytes)
        # TAM diagram label and badge
        self.assertIn("TAM: $45.0B (2026)  [VERIFIED]", pdf_text)
        # SAM diagram label and badge
        self.assertIn("SAM: $8.0B (2026)  [VERIFIED]", pdf_text)
        # SOM diagram label and badge
        self.assertIn("SOM: $400.0M (2026)  [ASSUMPTION]", pdf_text)
        # Evidence ID in registry
        self.assertIn("ev_tam_snip", pdf_text)
        self.assertIn("EdTech Research", pdf_text)

    @patch("agents.agents.get_world_bank_data", new_callable=AsyncMock)
    @patch("agents.agents.duckduckgo_search", new_callable=AsyncMock)
    @patch("agents.agents.gather_regulatory_data", new_callable=AsyncMock)
    @patch("agents.agents.gather_funding_intelligence", new_callable=AsyncMock)
    @patch("agents.agents.gather_competitor_intelligence", new_callable=AsyncMock)
    @patch("agents.agents.gather_market_intelligence", new_callable=AsyncMock)
    @patch("agents.agents.call_llm_json", new_callable=AsyncMock)
    @patch("agents.graph.staggered_gather")
    async def test_compiled_graph_e2e_contradicted_market_safeguard_propagation(
        self,
        mock_gather,
        mock_llm,
        mock_market_collector,
        mock_comp_collector,
        mock_funding_collector,
        mock_reg_collector,
        mock_ddg,
        mock_wb,
    ):
        """
        Verify that when a core market claim is contradicted by collector evidence,
        the deterministic safeguard is applied across the graph and in the final PDF.
        """
        async def fast_gather(*coros, delay=0):
            return await asyncio.gather(*coros, return_exceptions=True)
        mock_gather.side_effect = fast_gather

        mock_ddg.return_value = []
        mock_wb.return_value = {}

        # Collector returns evidence contradicting the market size with sharp decline
        mock_market_collector.return_value = {
            "raw_text": "Market report indicating sector collapse.\n• [Web] Drop of 50%.",
            "sources": ["https://market-crash.org/edtech"],
            "evidence": [
                {
                    "evidence_id": "ev_contra_tam",
                    "url": "https://market-crash.org/edtech",
                    "title": "Sector Crash Analysis",
                    "snippet": "Total addressable market experienced a sharp drop of 50% down from $45 billion benchmarks.",
                    "target_country": "Global",
                    "publication_date": "2026-01-15",
                    "source_type": "industry_report",
                    "publisher": "Sector Monitor",
                }
            ],
            "world_bank": {},
            "country_info": {"name": "Global"},
            "resolved_country": "Global",
            "sources_count": 1,
            "queries_used": {},
        }
        mock_comp_collector.return_value = CollectorResult("Competitor search", evidence=[])
        mock_funding_collector.return_value = CollectorResult("Funding search", evidence=[])
        mock_reg_collector.return_value = CollectorResult("Regulatory search", evidence=[])

        # LLM attempts to give an inflated market_size score of 24/25 and total 92
        async def fake_call_llm(prompt, *args, **kwargs):
            p = prompt.upper()
            if "SCORING EXPERT" in p or "VIABILITY SCORING" in p:
                return {
                    "overall_score": 92,
                    "verdict": "Exceptional",
                    "score_breakdown": {
                        "market_size": 24,  # Inflated!
                        "competition": 18,
                        "revenue_model": 14,
                        "risk_profile": 13,
                        "funding_readiness": 9,
                        "idea_clarity": 9,
                        "differentiation": 5,
                    },
                    "score_explanations": {"market_size": "Huge market asserted."},
                    "executive_summary": "High score requested by LLM.",
                    "action_plan": ["Execute"],
                }
            elif "MARKET INTELLIGENCE" in p:
                return {
                    "tam": "$45B in 2026",
                    "sam": "$8B in 2026",
                    "som": "$400M in 2026",
                    "tam_value": 45000000000,
                    "sam_value": 8000000000,
                    "som_value": 400000000,
                    "market_size": "Asserted $45B market",
                    "growth_rate": 20.0,
                    "industry_growth": "20% growth",
                }
            return {}

        mock_llm.side_effect = fake_call_llm

        initial_state: AgentState = {
            "project_id": "proj_contra_test",
            "user_id": "usr_test_2",
            "startup_name": "OverhypedStartup",
            "idea": "Overhyped concept",
            "industry": "EdTech",
            "target_customers": "Everyone",
            "target_country": "Global",
            "business_model": "SaaS",
            "current_stage": "Idea",
            "key_competitors": "None",
            "unique_differentiator": "AI magic",
            "market_data": None,
            "competitor_data": None,
            "swot_data": None,
            "personas": None,
            "revenue_models": None,
            "risk_flags": None,
            "refinement_suggestions": None,
            "funding_data": None,
            "score_breakdown": None,
            "score_explanations": None,
            "overall_score": None,
            "verdict": None,
            "executive_summary": None,
            "action_plan": None,
            "sources": [],
            "evidence": [],
            "claims": [],
            "financial_validation": None,
            "messages": [],
            "errors": [],
            "completed_agents": [],
        }

        graph = get_validation_graph()
        final_state = await graph.ainvoke(initial_state)

        # Verify claim contradiction
        tam_claim = next((c for c in final_state.get("claims", []) if "tam" in c.get("claim_id", "")), None)
        self.assertIsNotNone(tam_claim)
        self.assertEqual(tam_claim["verification_status"], "contradicted")

        # Verify deterministic scoring safeguard: market_size capped at 8 (down from 24)
        score_breakdown = final_state.get("score_breakdown", {})
        self.assertEqual(score_breakdown.get("market_size"), 8)

        # Total recalculated: 20 + 8 + 18 + 15 + 15 = 76 (down from 92!)
        self.assertEqual(final_state.get("overall_score"), 76)
        self.assertNotEqual(final_state.get("verdict"), "Exceptional")

        # Verify PDF displays [CONTRADICTED]
        report_dict = {
            "id": "rep_contra_123",
            "project_id": "proj_contra_test",
            "startup_name": "OverhypedStartup",
            "industry": "EdTech",
            "target_country": "Global",
            "overall_score": 76,
            "verdict": "Moderate",
            "executive_summary": "Contradiction detected.",
            "market_data": final_state.get("market_data"),
            "claims": final_state.get("claims"),
            "evidence": final_state.get("evidence"),
            "score_breakdown": final_state.get("score_breakdown"),
        }
        pdf_bytes = generate_pdf_report(report_dict)
        pdf_text = self._extract_pdf_text(pdf_bytes)
        self.assertIn("[CONTRADICTED]", pdf_text)

    async def test_compiled_graph_invalid_country_aborts_at_orchestrator(self):
        """
        Verify that an invalid country string aborts pipeline execution safely
        at orchestrator conditional edge without invoking downstream agents.
        """
        invalid_state: AgentState = {
            "project_id": "proj_invalid_geo",
            "user_id": "usr_test_3",
            "startup_name": "AtlantisApp",
            "idea": "Underwater apps",
            "industry": "Maritime",
            "target_customers": "Mermaids",
            "target_country": "Atlantis",  # Invalid country!
            "business_model": "Barter",
            "current_stage": "Idea",
            "key_competitors": "Poseidon",
            "unique_differentiator": "Subsea",
            "market_data": None,
            "competitor_data": None,
            "swot_data": None,
            "personas": None,
            "revenue_models": None,
            "risk_flags": None,
            "refinement_suggestions": None,
            "funding_data": None,
            "score_breakdown": None,
            "score_explanations": None,
            "overall_score": None,
            "verdict": None,
            "executive_summary": None,
            "action_plan": None,
            "sources": [],
            "evidence": [],
            "claims": [],
            "financial_validation": None,
            "messages": [],
            "errors": [],
            "completed_agents": [],
        }

        graph = get_validation_graph()
        final_state = await graph.ainvoke(invalid_state)

        # Must route directly to END without running market_agent
        self.assertNotIn("market_agent", final_state.get("completed_agents", []))
        self.assertTrue(any("invalid" in str(e).lower() for e in final_state.get("errors", [])))
        self.assertEqual(final_state.get("target_country"), "Unknown")


if __name__ == "__main__":
    unittest.main()
