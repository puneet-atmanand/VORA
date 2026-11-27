"""
Offline Unit Tests: Evidence Preservation & Source URL Flow
===========================================================
Tests requirement:
1. EvidenceItem model validation.
2. Search collectors preserve unique evidence ID, original provider URL, title,
   excerpt, publisher, publication date, timestamp, source type, and target country.
3. Missing fields represented as null/None, never invented.
4. Missing-source handling: when external provider returns empty or fails, evidence
   handling is graceful and doesn't crash or fabricate evidence.
5. Evidence travels through workflow and `sources` contains URLs, not empty!
6. All external calls mocked; ZERO real network calls.
"""
import os
import sys
import unittest
from unittest.mock import patch, MagicMock, AsyncMock

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from config import settings
settings.redis_url = ""

from models.schemas import EvidenceItem, ReportData
from utils.real_data_collector import (
    _ddg_search_sync,
    _extract_publisher,
    gather_market_intelligence,
    get_hn_startup_news,
    news_search,
)
from agents.graph import _merge_state_result


class TestEvidencePreservation(unittest.TestCase):

    def test_evidence_item_schema_validation(self):
        ev = EvidenceItem(
            evidence_id="ev_test_123",
            url="https://example.com/article",
            title="EdTech Market Report 2024",
            excerpt="Global EdTech reached $142B in 2023.",
            publisher="example.com",
            publication_date="2024-01-15",
            retrieval_timestamp="2026-10-27T10:00:00",
            source_type="search_result",
            target_country="United States",
        )
        self.assertEqual(ev.evidence_id, "ev_test_123")
        self.assertEqual(ev.url, "https://example.com/article")
        self.assertEqual(ev.publisher, "example.com")
        self.assertEqual(ev.publication_date, "2024-01-15")

    def test_evidence_item_missing_fields_represented_as_none(self):
        # Mandatory: evidence_id, retrieval_timestamp, source_type
        # Optional: url, title, excerpt, publisher, publication_date, target_country
        ev = EvidenceItem(
            evidence_id="ev_minimal_1",
            retrieval_timestamp="2026-10-27T10:00:00",
            source_type="search_result",
        )
        self.assertIsNone(ev.url)
        self.assertIsNone(ev.title)
        self.assertIsNone(ev.excerpt)
        self.assertIsNone(ev.publisher)
        self.assertIsNone(ev.publication_date)
        self.assertIsNone(ev.target_country)

    def test_extract_publisher(self):
        self.assertEqual(_extract_publisher("https://www.reuters.com/business/tech", "Web"), "reuters.com")
        self.assertEqual(_extract_publisher("https://techcrunch.com/2024/05/startup", "Web"), "techcrunch.com")
        self.assertEqual(_extract_publisher("https://api.worldbank.org/v2/country/US", "Web"), "api.worldbank.org")
        self.assertEqual(_extract_publisher("", "Fallback"), "Fallback")
        self.assertEqual(_extract_publisher(None, "Fallback"), "Fallback")

    @patch("utils.real_data_collector.duckduckgo_search")
    @patch("utils.real_data_collector.get_world_bank_data")
    @patch("utils.real_data_collector.get_country_info")
    @patch("utils.real_data_collector.wikipedia_search_multi")
    @patch("utils.real_data_collector.get_hn_startup_news")
    def test_gather_market_intelligence_preserves_evidence_and_sources(
        self, mock_hn, mock_wiki, mock_country, mock_wb, mock_ddg
    ):
        mock_ddg.return_value = [
            {
                "evidence_id": "ev_ddg_1",
                "title": "EdTech Market Size 2024",
                "url": "https://marketresearch.example.com/edtech",
                "snippet": "The US EdTech market is projected to reach $45B by 2026.",
                "publisher": "marketresearch.example.com",
                "publication_date": None,
                "retrieval_timestamp": "2026-10-27T10:00:00",
                "source_type": "search_result",
                "source": "DuckDuckGo",
            }
        ]
        mock_wb.return_value = {
            "gdp": {"value": 25000000000000, "year": "2024", "indicator": "GDP"},
            "_evidence": [
                {
                    "evidence_id": "ev_wb_gdp_US",
                    "url": "https://api.worldbank.org/v2/country/US/indicator/NY.GDP.MKTP.CD",
                    "title": "World Bank: GDP (United States)",
                    "excerpt": "GDP: 25000000000000 (Year: 2024)",
                    "publisher": "World Bank Open Data",
                    "publication_date": "2024",
                    "retrieval_timestamp": "2026-10-27T10:00:00",
                    "source_type": "government_api",
                    "target_country": "United States",
                    "source": "World Bank",
                }
            ]
        }
        mock_country.return_value = {"name": "United States", "population": 340000000}
        mock_wiki.return_value = (
            "Educational technology summary.",
            [
                {
                    "evidence_id": "ev_wiki_1",
                    "url": "https://en.wikipedia.org/wiki/Educational_technology",
                    "title": "Wikipedia: Educational technology",
                    "excerpt": "Educational technology is...",
                    "publisher": "Wikipedia",
                    "publication_date": None,
                    "retrieval_timestamp": "2026-10-27T10:00:00",
                    "source_type": "encyclopedia",
                    "source": "Wikipedia",
                }
            ]
        )
        mock_hn.return_value = []

        import asyncio
        result = asyncio.run(
            gather_market_intelligence(
                startup_name="TestStartup",
                industry="EdTech",
                target_country="United States",
                idea="AI tutoring for students",
            )
        )

        # Check evidence preservation
        self.assertIn("evidence", result)
        evidence_list = result["evidence"]
        self.assertGreaterEqual(len(evidence_list), 3)

        # Check sources list contains real URLs and is NOT empty
        self.assertIn("sources", result)
        sources = result["sources"]
        self.assertIn("https://marketresearch.example.com/edtech", sources)
        self.assertIn("https://api.worldbank.org/v2/country/US/indicator/NY.GDP.MKTP.CD", sources)
        self.assertIn("https://en.wikipedia.org/wiki/Educational_technology", sources)

        # Ensure no fabricated dates or publishers
        ddg_ev = next(e for e in evidence_list if e["evidence_id"] == "ev_ddg_1")
        self.assertIsNone(ddg_ev["publication_date"])  # Must be None, not fabricated!
        self.assertEqual(ddg_ev["publisher"], "marketresearch.example.com")

        # Check formatted prompt raw_text includes URL citations
        raw_text = result["raw_text"]
        self.assertIn("[URL: https://marketresearch.example.com/edtech]", raw_text)

    def test_missing_sources_handling(self):
        # When all external sources return empty, evidence list is empty without fabricating fake URLs
        state = {
            "project_id": "p1",
            "sources": [],
            "evidence": [],
            "completed_agents": [],
        }
        empty_agent_out = {
            "market_data": {"tam": "Unknown"},
            "sources": [],
            "evidence": [],
            "completed_agents": ["market_agent"],
        }
        new_state = dict(state)
        _merge_state_result(new_state, empty_agent_out, state)
        self.assertEqual(new_state["sources"], [])
        self.assertEqual(new_state["evidence"], [])

    def test_evidence_merging_deduplicates_by_id_and_url(self):
        state = {
            "sources": ["https://source1.com"],
            "evidence": [
                {"evidence_id": "ev_1", "url": "https://source1.com", "title": "Source 1"}
            ],
            "completed_agents": ["agent1"],
        }
        agent2_out = {
            "sources": ["https://source1.com", "https://source2.com"],
            "evidence": [
                {"evidence_id": "ev_1", "url": "https://source1.com", "title": "Source 1 Duplicate"},
                {"evidence_id": "ev_2", "url": "https://source2.com", "title": "Source 2"},
            ],
            "completed_agents": ["agent2"],
        }
        new_state = dict(state)
        _merge_state_result(new_state, agent2_out, state)

        # Sources should have 2 unique items
        self.assertEqual(len(new_state["sources"]), 2)
        self.assertEqual(new_state["sources"], ["https://source1.com", "https://source2.com"])

        # Evidence should have 2 unique items
        self.assertEqual(len(new_state["evidence"]), 2)
        self.assertEqual(new_state["evidence"][0]["evidence_id"], "ev_1")
        self.assertEqual(new_state["evidence"][1]["evidence_id"], "ev_2")

    @patch("utils.real_data_collector.duckduckgo_search")
    @patch("utils.real_data_collector.get_hn_startup_news")
    def test_competitor_evidence_preservation(self, mock_hn, mock_ddg):
        import asyncio
        from utils.real_data_collector import gather_competitor_intelligence, CollectorResult

        mock_ddg.return_value = [
            {
                "evidence_id": "ev_comp_1",
                "title": "Top Competitor A raises $10M",
                "url": "https://techcrunch.com/2024/competitor-a",
                "snippet": "Competitor A announced a $10M Series A round.",
                "publisher": "techcrunch.com",
                "source_type": "duckduckgo",
                "retrieval_timestamp": "2026-10-27T10:00:00",
            }
        ]
        mock_hn.return_value = []

        result = asyncio.run(gather_competitor_intelligence(
            startup_name="TestStartup",
            industry="FinTech",
            target_country="United States",
            idea="Payment gateway",
        ))

        # Check return type is CollectorResult
        self.assertIsInstance(result, CollectorResult)
        # Check string slicing works
        self.assertIsInstance(result[:50], str)
        # Check tuple unpacking works
        text, evidence = result
        self.assertIsInstance(text, str)
        self.assertIsInstance(evidence, list)

        # Check evidence preservation
        self.assertEqual(len(result.evidence), 1)
        self.assertEqual(result.evidence[0]["evidence_id"], "ev_comp_1")
        self.assertEqual(result.evidence[0]["url"], "https://techcrunch.com/2024/competitor-a")
        self.assertIn("https://techcrunch.com/2024/competitor-a", result.sources)

    @patch("utils.real_data_collector.duckduckgo_search")
    @patch("utils.real_data_collector.get_hn_startup_news")
    def test_funding_evidence_preservation(self, mock_hn, mock_ddg):
        import asyncio
        from utils.real_data_collector import gather_funding_intelligence, CollectorResult

        mock_ddg.return_value = [
            {
                "evidence_id": "ev_fund_1",
                "title": "VC Funding rounds in AI 2024",
                "url": "https://news.crunchbase.com/ai-funding",
                "snippet": "AI seed funding rounds averaged $2.5M in 2024.",
                "publisher": "crunchbase.com",
                "source_type": "duckduckgo",
                "retrieval_timestamp": "2026-10-27T10:00:00",
            },
            {
                "evidence_id": "ev_fund_2",
                "title": "Top AI Seed Investors",
                "url": "https://dealroom.co/ai-investors",
                "snippet": "Active AI seed investors in 2024.",
                "publisher": "dealroom.co",
                "source_type": "duckduckgo",
                "retrieval_timestamp": "2026-10-27T10:00:00",
            }
        ]
        mock_hn.return_value = []

        result = asyncio.run(gather_funding_intelligence(
            industry="AI",
            target_country="United States",
        ))

        self.assertIsInstance(result, CollectorResult)
        self.assertGreaterEqual(len(result.evidence), 2)
        self.assertIn("https://news.crunchbase.com/ai-funding", result.sources)
        self.assertIn("https://dealroom.co/ai-investors", result.sources)

    @patch("utils.real_data_collector.wikipedia_search_with_metadata")
    @patch("utils.real_data_collector.duckduckgo_search")
    def test_regulatory_evidence_preservation(self, mock_ddg, mock_wiki):
        import asyncio
        from utils.real_data_collector import gather_regulatory_data, CollectorResult

        mock_wiki.return_value = {"raw_text": "", "evidence": []}
        mock_ddg.return_value = [
            {
                "evidence_id": "ev_reg_1",
                "title": "HealthTech HIPAA Compliance Guidelines",
                "url": "https://hhs.gov/hipaa-guidance",
                "snippet": "HHS released updated telehealth guidelines.",
                "publisher": "hhs.gov",
                "source_type": "duckduckgo",
                "retrieval_timestamp": "2026-10-27T10:00:00",
            }
        ]

        result = asyncio.run(gather_regulatory_data(
            industry="HealthTech",
            target_country="United States",
        ))

        self.assertIsInstance(result, CollectorResult)
        self.assertEqual(len(result.evidence), 1)
        self.assertEqual(result.evidence[0]["evidence_id"], "ev_reg_1")
        self.assertIn("https://hhs.gov/hipaa-guidance", result.sources)

    @patch("utils.real_data_collector.wikipedia_search_with_metadata")
    @patch("utils.real_data_collector.duckduckgo_search")
    def test_missing_urls_preserved_without_fabrication(self, mock_ddg, mock_wiki):
        import asyncio
        from utils.real_data_collector import gather_regulatory_data

        mock_wiki.return_value = {"raw_text": "", "evidence": []}
        mock_ddg.return_value = [
            {
                "evidence_id": "ev_no_url",
                "title": "Internal Memo",
                "url": None,
                "snippet": "Excerpt without URL.",
                "source_type": "duckduckgo",
                "retrieval_timestamp": "2026-10-27T10:00:00",
            }
        ]

        result = asyncio.run(gather_regulatory_data(
            industry="EdTech",
            target_country="United States",
        ))

        self.assertEqual(len(result.evidence), 1)
        self.assertIsNone(result.evidence[0]["url"])  # Never fabricated!
        self.assertEqual(result.sources, [])  # No URL added to sources list

    @patch("utils.real_data_collector.wikipedia_search_with_metadata")
    @patch("utils.real_data_collector.duckduckgo_search")
    def test_empty_and_malformed_provider_responses_handled_cleanly(self, mock_ddg, mock_wiki):
        import asyncio
        from utils.real_data_collector import gather_regulatory_data

        mock_wiki.return_value = {"raw_text": "", "evidence": []}

        # Empty response
        mock_ddg.return_value = []
        result_empty = asyncio.run(gather_regulatory_data(industry="EdTech", target_country="United States"))
        self.assertEqual(result_empty.evidence, [])
        self.assertEqual(result_empty.sources, [])

        # Malformed response (non-dicts, broken structures)
        mock_ddg.return_value = ["not a dict", None, 12345, {"broken": "no title or snippet"}]
        result_malformed = asyncio.run(gather_regulatory_data(industry="EdTech", target_country="United States"))
        self.assertIsInstance(result_malformed.evidence, list)

    @patch("agents.agents.call_llm_json", new_callable=AsyncMock)
    @patch("agents.agents.gather_competitor_intelligence", new_callable=AsyncMock)
    @patch("agents.agents.duckduckgo_search", new_callable=AsyncMock)
    def test_collector_evidence_survives_agent_execution(self, mock_ddg, mock_gather, mock_llm):
        import asyncio
        from agents.agents import competitor_agent
        from utils.real_data_collector import CollectorResult

        mock_gather.return_value = CollectorResult(
            "Competitor landscape summary text",
            evidence=[{
                "evidence_id": "ev_comp_live_1",
                "url": "https://competitor.com/about",
                "title": "Competitor Live",
                "snippet": "Leading platform.",
            }]
        )
        mock_ddg.return_value = []
        mock_llm.return_value = {
            "competitors": [{"name": "Competitor Live", "funding": "$10M"}],
        }

        state = {
            "project_id": "proj_test_survive",
            "user_id": "usr_1",
            "startup_name": "Antigravity Startup",
            "idea": "AI copilot",
            "industry": "AI",
            "target_customers": "Devs",
            "target_country": "United States",
            "sources": [],
            "evidence": [],
            "claims": [],
        }

        new_state = asyncio.run(competitor_agent(state))
        self.assertIn("ev_comp_live_1", [e["evidence_id"] for e in new_state["evidence"]])
        self.assertIn("https://competitor.com/about", new_state["sources"])
        self.assertGreaterEqual(len(new_state["claims"]), 1)

    @patch("agents.agents.call_llm_json", new_callable=AsyncMock)
    def test_scoring_agent_distinguishes_unsupported_claims(self, mock_llm):
        import asyncio
        from agents.agents import scoring_agent

        mock_llm.return_value = {
            "score_breakdown": {
                "market_size": 18,
                "competition": 14,
                "revenue_model": 12,
                "risk_profile": 10,
                "funding_readiness": 8,
                "idea_clarity": 8,
                "differentiation": 4,
            },
            "score_explanations": {
                "market_size": "Large addressable market.",
            },
            "executive_summary": "Promising venture.",
            "action_plan": ["Phase 1"],
        }

        state = {
            "project_id": "p_score",
            "user_id": "u1",
            "startup_name": "S",
            "idea": "Idea",
            "industry": "FinTech",
            "target_country": "United States",
            "market_data": {"tam": "$45B"},
            "claims": [
                {
                    "claim_id": "clm_unverified",
                    "claim_text": "TAM is $45B",
                    "verification_status": "unverified",
                    "is_assumption": False,
                }
            ],
            "financial_validation": {"is_valid": True, "warnings": []},
            "sources": ["https://src.com"],
            "evidence": [],
        }

        res = asyncio.run(scoring_agent(state))
        # Explanation must flag unverified claims
        self.assertIn("evidentiary_note", res["score_explanations"])
        self.assertIn("unverified against collected sources", res["score_explanations"]["evidentiary_note"])

    @patch("agents.agents.call_llm_json", new_callable=AsyncMock)
    def test_pitch_deck_agent_labels_unsupported_figures(self, mock_llm):
        import asyncio
        from agents.agents import pitch_deck_agent

        mock_llm.return_value = {
            "slides": [
                {
                    "slide_number": 3,
                    "title": "Market Opportunity",
                    "content": "• TAM is $45B\n• Fast growing sector",
                }
            ]
        }

        state = {
            "project_id": "p_pitch",
            "user_id": "u1",
            "startup_name": "S",
            "idea": "Idea",
            "industry": "FinTech",
            "target_country": "United States",
            "claims": [
                {
                    "claim_id": "clm_unverified_tam",
                    "claim_text": "TAM is $45B",
                    "verification_status": "unverified",
                }
            ],
            "sources": ["https://source.com/market"],
        }

        res = asyncio.run(pitch_deck_agent(state))
        slide = res["pitch_deck"][0]
        # Content must label unverified projections/estimates
        self.assertIn("projections / unverified estimates", slide["content"])
        self.assertIn("references", slide)

    # ──────────────────────────────────────────────────────────────────────────
    # EVIDENCE OVER-DEDUPLICATION TESTS (A THROUGH E)
    # ──────────────────────────────────────────────────────────────────────────

    def test_dedup_a_two_distinct_evidence_ids_same_url(self):
        """a. Two distinct evidence items with different IDs from the same URL must both be preserved."""
        state = {
            "sources": ["https://worldbank.org/country/US"],
            "evidence": [
                {
                    "evidence_id": "ev_wb_gdp",
                    "url": "https://worldbank.org/country/US",
                    "title": "World Bank: GDP",
                    "excerpt": "United States GDP was $25.4 Trillion.",
                }
            ],
        }
        agent_out = {
            "sources": ["https://worldbank.org/country/US"],
            "evidence": [
                {
                    "evidence_id": "ev_wb_inflation",
                    "url": "https://worldbank.org/country/US",
                    "title": "World Bank: Inflation",
                    "excerpt": "United States inflation rate was 3.1%.",
                }
            ],
        }
        new_state = dict(state)
        _merge_state_result(new_state, agent_out, state)
        self.assertEqual(len(new_state["evidence"]), 2)
        eids = [e["evidence_id"] for e in new_state["evidence"]]
        self.assertIn("ev_wb_gdp", eids)
        self.assertIn("ev_wb_inflation", eids)

    def test_dedup_b_two_distinct_excerpts_same_url(self):
        """b. Two distinct excerpts from the same URL must both be preserved."""
        state = {
            "evidence": [
                {
                    "url": "https://wikipedia.org/wiki/EdTech",
                    "title": "EdTech Wiki",
                    "excerpt": "Educational technology is the combined use of hardware and software.",
                }
            ]
        }
        agent_out = {
            "evidence": [
                {
                    "url": "https://wikipedia.org/wiki/EdTech",
                    "title": "EdTech Wiki",
                    "excerpt": "The global market expanded significantly following remote learning adoption.",
                }
            ]
        }
        new_state = dict(state)
        _merge_state_result(new_state, agent_out, state)
        self.assertEqual(len(new_state["evidence"]), 2)

    def test_dedup_c_identical_evidence_repeated_across_agents(self):
        """c. Identical evidence repeated across agent results must be deduplicated."""
        state = {
            "evidence": [
                {
                    "evidence_id": "ev_repeated_1",
                    "url": "https://source.com/data",
                    "excerpt": "Exact same benchmark excerpt.",
                }
            ]
        }
        agent_out = {
            "evidence": [
                {
                    "evidence_id": "ev_repeated_1",
                    "url": "https://source.com/data",
                    "excerpt": "Exact same benchmark excerpt.",
                }
            ]
        }
        new_state = dict(state)
        _merge_state_result(new_state, agent_out, state)
        self.assertEqual(len(new_state["evidence"]), 1)

    def test_dedup_d_evidence_with_missing_ids(self):
        """d. Evidence with missing IDs is preserved when distinct, and deduplicated when identical."""
        state = {
            "evidence": [
                {
                    "evidence_id": None,
                    "url": "https://reports.com/summary",
                    "excerpt": "Section A on customer demographics.",
                }
            ]
        }
        agent_out = {
            "evidence": [
                {
                    "evidence_id": None,
                    "url": "https://reports.com/summary",
                    "excerpt": "Section A on customer demographics.",  # Duplicate
                },
                {
                    "evidence_id": None,
                    "url": "https://reports.com/summary",
                    "excerpt": "Section B on pricing models.",  # Distinct
                },
            ]
        }
        new_state = dict(state)
        _merge_state_result(new_state, agent_out, state)
        self.assertEqual(len(new_state["evidence"]), 2)
        excerpts = [e["excerpt"] for e in new_state["evidence"]]
        self.assertIn("Section A on customer demographics.", excerpts)
        self.assertIn("Section B on pricing models.", excerpts)

    def test_dedup_e_claims_reference_evidence_from_same_url_different_excerpts(self):
        """e. Claims referencing distinct evidence items from the same URL both resolve."""
        state = {
            "evidence": [
                {
                    "evidence_id": "ev_url_tam",
                    "url": "https://statista.com/market-report",
                    "excerpt": "Total Addressable Market is $50 billion.",
                }
            ],
            "claims": [
                {
                    "claim_id": "clm_tam",
                    "claim_text": "TAM is $50 billion",
                    "evidence_ids": ["ev_url_tam"],
                }
            ],
        }
        agent_out = {
            "evidence": [
                {
                    "evidence_id": "ev_url_cagr",
                    "url": "https://statista.com/market-report",
                    "excerpt": "Compound annual growth rate is projected at 12%.",
                }
            ],
            "claims": [
                {
                    "claim_id": "clm_cagr",
                    "claim_text": "CAGR is 12%",
                    "evidence_ids": ["ev_url_cagr"],
                }
            ],
        }
        new_state = dict(state)
        _merge_state_result(new_state, agent_out, state)
        self.assertEqual(len(new_state["evidence"]), 2)
        self.assertEqual(len(new_state["claims"]), 2)
        ev_map = {e["evidence_id"]: e for e in new_state["evidence"]}
        self.assertIn("ev_url_tam", ev_map)
        self.assertIn("ev_url_cagr", ev_map)

    # ══════════════════════════════════════════════════════════════════════════
    # TASK 3: Stop Fabricating Geographic Metadata Regression Tests
    # ══════════════════════════════════════════════════════════════════════════
    def test_task3_a_generic_web_result_without_country_metadata(self):
        """A. Generic web result without country metadata must retain target_country as None."""
        from utils.real_data_collector import _normalize_collector_evidence
        item = {
            "evidence_id": "ev_t3_a",
            "title": "B2B SaaS Growth Tactics",
            "snippet": "Startups should focus on product-led growth and net retention.",
            "url": "https://saasblog.com/growth",
        }
        normalized = _normalize_collector_evidence(item)
        self.assertIsNone(normalized.get("target_country"))

    def test_task3_b_explicit_india_specific_evidence(self):
        """B. Explicit India evidence preserves or detects India."""
        from utils.real_data_collector import _normalize_collector_evidence
        item = {
            "evidence_id": "ev_t3_b",
            "title": "Fintech in India Reaches 50M Users",
            "snippet": "Digital payments across India saw record adoption.",
            "url": "https://indiatimes.com/fintech",
        }
        normalized = _normalize_collector_evidence(item)
        self.assertEqual(normalized.get("target_country"), "India")

    def test_task3_c_explicit_us_evidence_for_india_startup(self):
        """C. Explicit US-specific evidence collected for an India-focused startup is not overwritten."""
        from utils.real_data_collector import _normalize_collector_evidence
        item = {
            "evidence_id": "ev_t3_c",
            "title": "US Competitor Overview",
            "snippet": "Leading US firm raised $50M in New York.",
            "target_country": "United States",
            "url": "https://techcrunch.com/us-firm",
        }
        normalized = _normalize_collector_evidence(item)
        self.assertEqual(normalized.get("target_country"), "United States")

    def test_task3_d_global_evidence(self):
        """D. Global evidence scope is preserved."""
        from utils.real_data_collector import _normalize_collector_evidence
        item = {
            "evidence_id": "ev_t3_d",
            "title": "Worldwide Market Overview",
            "snippet": "Global market reached $100B in 2024.",
            "target_country": "Global",
            "url": "https://gartner.com/global",
        }
        normalized = _normalize_collector_evidence(item)
        self.assertEqual(normalized.get("target_country"), "Global")

    def test_task3_e_unknown_geography_survives_graph_and_serialization(self):
        """E. Unknown geography remains None through collector normalization and serialization."""
        from utils.real_data_collector import _normalize_collector_evidence
        from models.schemas import EvidenceItem
        item = {
            "evidence_id": "ev_t3_e",
            "title": "Generic Article",
            "snippet": "Tech trends 2024.",
            "url": "https://example.com/trends",
            "retrieval_timestamp": "2024-01-01T00:00:00",
        }
        norm = _normalize_collector_evidence(item)
        ev_schema = EvidenceItem(**norm)
        self.assertIsNone(ev_schema.target_country)

    # ══════════════════════════════════════════════════════════════════════════
    # TASK 7: Collector-Level Evidence Deduplication Regression Tests
    # ══════════════════════════════════════════════════════════════════════════
    def test_task7_collector_preserves_same_url_distinct_excerpts(self):
        """Task 7: Collector must NOT discard distinct excerpts from the same URL."""
        from utils.real_data_collector import _evidence_signature
        item1 = {
            "evidence_id": "ev_tc_1",
            "url": "https://techcrunch.com/market-report",
            "snippet": "TAM reached $50 billion in 2024 across Southeast Asia.",
        }
        item2 = {
            "evidence_id": "ev_tc_2",
            "url": "https://techcrunch.com/market-report",
            "snippet": "Top 3 competitors control only 15% combined market share.",
        }
        sig1 = _evidence_signature(item1)
        sig2 = _evidence_signature(item2)
        self.assertNotEqual(sig1, sig2)

    def test_task7_collector_deduplicates_identical_snippets(self):
        """Task 7: Collector deduplicates identical records."""
        from utils.real_data_collector import _evidence_signature
        item1 = {
            "evidence_id": "ev_rep_1",
            "url": "https://techcrunch.com/market-report",
            "snippet": "TAM reached $50 billion in 2024.",
        }
        item2 = {
            "evidence_id": "ev_rep_2",
            "url": "https://techcrunch.com/market-report",
            "snippet": "TAM reached $50 billion in 2024.",
        }
        sig1 = _evidence_signature(item1)
        sig2 = _evidence_signature(item2)
        self.assertEqual(sig1, sig2)

    # ══════════════════════════════════════════════════════════════════════════
    # TASK 8: Viability Scoring Safeguards Regression Tests
    # ══════════════════════════════════════════════════════════════════════════
    def test_task8_a_contradicted_core_market_claim_caps_market_size(self):
        """A. Contradicted core market claim deterministically caps market_size at 8/25."""
        from unittest.mock import patch, AsyncMock
        from agents.agents import scoring_agent
        state = {
            "project_id": "proj_t8_a",
            "startup_name": "OverhypedStartup",
            "idea": "AI widgets",
            "industry": "AI",
            "target_country": "India",
            "claims": [
                {
                    "claim_id": "c_tam",
                    "claim_text": "TAM is $100B",
                    "category": "market_size",
                    "verification_status": "contradicted",
                    "explanation": "Contradicted by empirical census data",
                }
            ],
            "financial_validation": {"is_valid": True},
        }
        mock_llm_json = {
            "score_breakdown": {
                "market_size": 24,  # Inflated LLM score
                "competition": 18,
                "revenue_model": 14,
                "risk_profile": 14,
                "funding_readiness": 9,
                "idea_clarity": 9,
                "differentiation": 4,
            },
            "score_explanations": {"market_size": "Large booming market."},
            "overall_score": 92,
            "executive_summary": "Great company.",
        }
        with patch("agents.agents.call_llm_json", new_callable=AsyncMock, return_value=mock_llm_json):
            with patch("agents.agents.stream_agent_event", new_callable=AsyncMock):
                import asyncio
                res = asyncio.run(scoring_agent(state))
                # Check that market_size was capped at 8!
                self.assertEqual(res["score_breakdown"]["market_size"], 8)
                self.assertIn("score capped at 8/25", res["score_explanations"]["market_size"].lower())
                self.assertIn("evidentiary_alert", res["score_explanations"])
                self.assertLess(res["overall_score"], 92)

    def test_task8_b_missing_market_evidence_not_arbitrarily_penalized(self):
        """B. Missing market evidence does NOT trigger arbitrary penalty or contradiction cap."""
        from unittest.mock import patch, AsyncMock
        from agents.agents import scoring_agent
        state = {
            "project_id": "proj_t8_b",
            "startup_name": "NicheStartup",
            "idea": "B2B accounting",
            "industry": "Fintech",
            "target_country": "India",
            "claims": [],
            "financial_validation": {"is_valid": True},
        }
        mock_llm_json = {
            "score_breakdown": {
                "market_size": 15,
                "competition": 15,
                "revenue_model": 12,
                "risk_profile": 10,
                "funding_readiness": 7,
                "idea_clarity": 8,
                "differentiation": 3,
            },
            "overall_score": 70,
            "executive_summary": "Solid niche startup.",
        }
        with patch("agents.agents.call_llm_json", new_callable=AsyncMock, return_value=mock_llm_json):
            with patch("agents.agents.stream_agent_event", new_callable=AsyncMock):
                import asyncio
                res = asyncio.run(scoring_agent(state))
                # market_size remains 15 (not capped at 8 or 0)
                self.assertEqual(res["score_breakdown"]["market_size"], 15)
                self.assertEqual(res["overall_score"], 70)

    def test_task8_c_mathematically_invalid_tam_sam_som_caps_verdict_at_potential(self):
        """C. Mathematically invalid financials caps overall score at 64 and verdict at Potential."""
        from unittest.mock import patch, AsyncMock
        from agents.agents import scoring_agent
        state = {
            "project_id": "proj_t8_c",
            "startup_name": "MathFlawedStartup",
            "idea": "Quantum coffee",
            "industry": "Retail",
            "target_country": "India",
            "claims": [],
            "financial_validation": {
                "is_valid": False,
                "warnings": ["Ordering violation: TAM ($10B) < SAM ($20B)"],
            },
        }
        mock_llm_json = {
            "score_breakdown": {
                "market_size": 22,
                "competition": 18,
                "revenue_model": 14,
                "risk_profile": 14,
                "funding_readiness": 9,
                "idea_clarity": 9,
                "differentiation": 4,
            },
            "overall_score": 90,
            "executive_summary": "High potential concept.",
        }
        with patch("agents.agents.call_llm_json", new_callable=AsyncMock, return_value=mock_llm_json):
            with patch("agents.agents.stream_agent_event", new_callable=AsyncMock):
                import asyncio
                res = asyncio.run(scoring_agent(state))
                self.assertLessEqual(res["overall_score"], 64)
                self.assertEqual(res["verdict"], "Potential")
                self.assertIn("mathematical_consistency", res["score_explanations"])

    def test_task8_d_mathematically_valid_factually_unverified_not_penalized_for_math(self):
        """D. Mathematically valid but factually unverified estimates do NOT trigger mathematical cap."""
        from unittest.mock import patch, AsyncMock
        from agents.agents import scoring_agent
        state = {
            "project_id": "proj_t8_d",
            "startup_name": "EarlyIdeaStartup",
            "idea": "New market idea",
            "industry": "Agritech",
            "target_country": "India",
            "claims": [
                {
                    "claim_id": "c1",
                    "claim_text": "TAM is $25B",
                    "category": "market_size",
                    "verification_status": "unverified",
                }
            ],
            "financial_validation": {
                "is_valid": True,
                "mathematically_valid": True,
                "factually_verified": False,
            },
        }
        mock_llm_json = {
            "score_breakdown": {
                "market_size": 18,
                "competition": 16,
                "revenue_model": 12,
                "risk_profile": 12,
                "funding_readiness": 7,
                "idea_clarity": 8,
                "differentiation": 3,
            },
            "overall_score": 76,
            "executive_summary": "Promising agritech.",
        }
        with patch("agents.agents.call_llm_json", new_callable=AsyncMock, return_value=mock_llm_json):
            with patch("agents.agents.stream_agent_event", new_callable=AsyncMock):
                import asyncio
                res = asyncio.run(scoring_agent(state))
                # Overall score is preserved at 76, verdict is Strong
                self.assertEqual(res["overall_score"], 76)
                self.assertEqual(res["verdict"], "Strong")
                self.assertIn("evidentiary_note", res["score_explanations"])

    def test_task8_e_well_supported_market_claims(self):
        """E. Well-supported market claims allow high scores and Exceptional verdict."""
        from unittest.mock import patch, AsyncMock
        from agents.agents import scoring_agent
        state = {
            "project_id": "proj_t8_e",
            "startup_name": "RockSolidStartup",
            "idea": "Logistics optimization",
            "industry": "Logistics",
            "target_country": "India",
            "claims": [
                {
                    "claim_id": "c1",
                    "claim_text": "TAM is $100B in 2024",
                    "category": "market_size",
                    "verification_status": "verified",
                }
            ],
            "financial_validation": {
                "is_valid": True,
                "mathematically_valid": True,
                "factually_verified": True,
            },
        }
        mock_llm_json = {
            "score_breakdown": {
                "market_size": 23,
                "competition": 18,
                "revenue_model": 13,
                "risk_profile": 12,
                "funding_readiness": 8,
                "idea_clarity": 8,
                "differentiation": 4,
            },
            "overall_score": 86,
            "executive_summary": "Top tier logistics startup.",
        }
        with patch("agents.agents.call_llm_json", new_callable=AsyncMock, return_value=mock_llm_json):
            with patch("agents.agents.stream_agent_event", new_callable=AsyncMock):
                import asyncio
                res = asyncio.run(scoring_agent(state))
                self.assertEqual(res["overall_score"], 86)
                self.assertEqual(res["verdict"], "Exceptional")

    def test_task8_f_legacy_report_missing_verification_metadata(self):
        """F. Legacy report without verification metadata passes through cleanly."""
        from unittest.mock import patch, AsyncMock
        from agents.agents import scoring_agent
        state = {
            "project_id": "proj_t8_f",
            "startup_name": "LegacyStartup",
            "idea": "Classic tool",
            "industry": "Software",
            "target_country": "India",
            # No claims, no financial_validation
        }
        mock_llm_json = {
            "score_breakdown": {
                "market_size": 18,
                "competition": 15,
                "revenue_model": 11,
                "risk_profile": 10,
                "funding_readiness": 6,
                "idea_clarity": 7,
                "differentiation": 3,
            },
            "overall_score": 70,
            "executive_summary": "Legacy report tool.",
        }
        with patch("agents.agents.call_llm_json", new_callable=AsyncMock, return_value=mock_llm_json):
            with patch("agents.agents.stream_agent_event", new_callable=AsyncMock):
                import asyncio
                res = asyncio.run(scoring_agent(state))
                self.assertEqual(res["overall_score"], 70)
                self.assertEqual(res["verdict"], "Strong")


if __name__ == "__main__":
    unittest.main()

