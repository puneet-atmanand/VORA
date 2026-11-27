"""
Offline Unit Tests: Country Resolution & World Bank Country Mapping
===================================================================
Tests requirement:
1. US aliases resolve to United States (alpha2: US, wb_code: US).
2. Indian aliases resolve to India (alpha2: IN, wb_code: IN).
3. Additional countries (Germany, France, Japan, UK) resolve correctly.
4. Invalid country names do NOT resolve to India; they return is_valid=False with clear error.
5. Global-market handling behaves as documented (wb_code: "WLD", is_global: True).
6. World Bank requests use the intended country code.
7. Mock HTTP requests: ZERO real external API calls.
"""
import asyncio
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

import os
import sys

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Disable Redis connection attempts for offline tests
from config import settings
settings.redis_url = ""

from utils.country_resolver import resolve_country, CountryResolutionResult
from utils.real_data_collector import get_world_bank_data, get_country_info


class TestCountryResolution(unittest.TestCase):

    def test_us_aliases_resolve_to_united_states(self):
        aliases = [
            "US",
            "usa",
            "U.S.",
            "u.s.a.",
            "United States",
            "UNITED STATES",
            "United States of America",
            "united states of america",
            "America",
        ]
        for alias in aliases:
            with self.subTest(alias=alias):
                res: CountryResolutionResult = resolve_country(alias)
                self.assertTrue(res.is_valid, f"Failed for alias: {alias}")
                self.assertEqual(res.standard_name, "United States")
                self.assertEqual(res.alpha2, "US")
                self.assertEqual(res.alpha3, "USA")
                self.assertEqual(res.wb_code, "US")
                self.assertFalse(res.is_global)
                self.assertIsNone(res.error)

    def test_indian_aliases_resolve_to_india(self):
        aliases = [
            "India",
            "INDIA",
            "india",
            "IN",
            "in",
            "IND",
            "ind",
            "Bharat",
            "bharat",
            "Republic of India",
        ]
        for alias in aliases:
            with self.subTest(alias=alias):
                res: CountryResolutionResult = resolve_country(alias)
                self.assertTrue(res.is_valid, f"Failed for alias: {alias}")
                self.assertEqual(res.standard_name, "India")
                self.assertEqual(res.alpha2, "IN")
                self.assertEqual(res.alpha3, "IND")
                self.assertEqual(res.wb_code, "IN")
                self.assertFalse(res.is_global)
                self.assertIsNone(res.error)

    def test_additional_countries_resolve_correctly(self):
        test_cases = [
            ("Germany", "Germany", "DE", "DEU", "DE"),
            ("de", "Germany", "DE", "DEU", "DE"),
            ("France", "France", "FR", "FRA", "FR"),
            ("fra", "France", "FR", "FRA", "FR"),
            ("Japan", "Japan", "JP", "JPN", "JP"),
            ("jp", "Japan", "JP", "JPN", "JP"),
            ("United Kingdom", "United Kingdom", "GB", "GBR", "GB"),
            ("UK", "United Kingdom", "GB", "GBR", "GB"),
            ("u.k.", "United Kingdom", "GB", "GBR", "GB"),
            ("Canada", "Canada", "CA", "CAN", "CA"),
            ("Singapore", "Singapore", "SG", "SGP", "SG"),
            ("Brazil", "Brazil", "BR", "BRA", "BR"),
            ("Australia", "Australia", "AU", "AUS", "AU"),
        ]
        for raw_input, expected_name, expected_a2, expected_a3, expected_wb in test_cases:
            with self.subTest(input=raw_input):
                res = resolve_country(raw_input)
                self.assertTrue(res.is_valid, f"Failed for {raw_input}")
                self.assertEqual(res.standard_name, expected_name)
                self.assertEqual(res.alpha2, expected_a2)
                self.assertEqual(res.alpha3, expected_a3)
                self.assertEqual(res.wb_code, expected_wb)

    def test_invalid_countries_do_not_resolve_to_india(self):
        invalid_inputs = [
            "Atlantis",
            "Elbonia",
            "12345",
            "Narnia",
            "UnknownLand",
            "xyz_country",
            "Not A Country",
            "",
            None,
        ]
        for invalid in invalid_inputs:
            with self.subTest(invalid=invalid):
                res = resolve_country(invalid)
                self.assertFalse(res.is_valid, f"Invalid country '{invalid}' was marked valid!")
                self.assertNotEqual(
                    res.standard_name,
                    "India",
                    f"CRITICAL BUG: Invalid country '{invalid}' silently resolved to India!",
                )
                self.assertNotEqual(
                    res.wb_code,
                    "IN",
                    f"CRITICAL BUG: Invalid country '{invalid}' silently received World Bank code 'IN'!",
                )
                self.assertIsNotNone(res.error)

    def test_global_market_handling(self):
        global_inputs = ["Global", "global", "Worldwide", "worldwide", "World", "international", "wld", "all"]
        for g_input in global_inputs:
            with self.subTest(input=g_input):
                res = resolve_country(g_input)
                self.assertTrue(res.is_valid)
                self.assertTrue(res.is_global)
                self.assertEqual(res.standard_name, "Global")
                self.assertEqual(res.wb_code, "WLD")
                self.assertIsNone(res.error)

    def test_get_country_info_for_global(self):
        info = asyncio.run(get_country_info("Global"))
        self.assertEqual(info.get("name"), "Global")
        self.assertEqual(info.get("iso2"), "WLD")
        self.assertEqual(info.get("population"), 0)

    def test_get_country_info_for_invalid_returns_empty(self):
        info = asyncio.run(get_country_info("Atlantis"))
        self.assertEqual(info, {})
        self.assertNotEqual(info.get("name"), "India")

    @patch("httpx.AsyncClient.get")
    def test_world_bank_uses_intended_country_code(self, mock_get):
        # Configure mock HTTP response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            {"page": 1, "pages": 1, "per_page": 3, "total": 1},
            [{"indicator": {"id": "NY.GDP.MKTP.CD", "value": "GDP"}, "value": 25000000000000, "date": "2024"}]
        ]
        mock_get.return_value = mock_response

        # Test US alias uses 'US' in URL
        data = asyncio.run(get_world_bank_data("United States of America", indicators=["gdp"]))
        self.assertIn("gdp", data)
        called_url = mock_get.call_args[0][0]
        self.assertIn("/country/US/indicator/", called_url)
        self.assertNotIn("/country/IN/", called_url)

        # Test Global uses 'WLD' in URL
        mock_get.reset_mock()
        data_global = asyncio.run(get_world_bank_data("Worldwide", indicators=["gdp"]))
        self.assertIn("gdp", data_global)
        called_url_global = mock_get.call_args[0][0]
        self.assertIn("/country/WLD/indicator/", called_url_global)
        self.assertNotIn("/country/IN/", called_url_global)

        # Test India uses 'IN' in URL
        mock_get.reset_mock()
        data_india = asyncio.run(get_world_bank_data("Bharat", indicators=["gdp"]))
        self.assertIn("gdp", data_india)
        called_url_india = mock_get.call_args[0][0]
        self.assertIn("/country/IN/indicator/", called_url_india)

        # Test invalid country does NOT contact World Bank and returns empty
        mock_get.reset_mock()
        data_invalid = asyncio.run(get_world_bank_data("Atlantis", indicators=["gdp"]))
        self.assertEqual(data_invalid, {})
        mock_get.assert_not_called()

    def test_startup_input_country_validation(self):
        from models.schemas import StartupInput
        from pydantic import ValidationError

        # Valid US alias normalizes to standard_name
        req_us = StartupInput(
            startup_name="TestStartup",
            idea="This is a test idea description with sufficient characters.",
            industry="HealthTech",
            target_customers="Patients",
            target_country="USA",
        )
        self.assertEqual(req_us.target_country, "United States")

        # Valid Indian alias normalizes to standard_name
        req_in = StartupInput(
            startup_name="TestStartup",
            idea="This is a test idea description with sufficient characters.",
            industry="FinTech",
            target_customers="Merchants",
            target_country="Bharat",
        )
        self.assertEqual(req_in.target_country, "India")

        # Global market preserved
        req_global = StartupInput(
            startup_name="TestStartup",
            idea="This is a test idea description with sufficient characters.",
            industry="AI",
            target_customers="Developers",
            target_country="Global",
        )
        self.assertEqual(req_global.target_country, "Global")

        # Invalid country strictly rejected with ValidationError
        with self.assertRaises(ValidationError) as ctx:
            StartupInput(
                startup_name="TestStartup",
                idea="This is a test idea description with sufficient characters.",
                industry="AI",
                target_customers="Developers",
                target_country="Atlantis",
            )
        self.assertIn("Unrecognized country or market", str(ctx.exception))

    def test_validate_api_endpoint_rejects_invalid_country_before_tasks(self):
        from fastapi import HTTPException
        from models.schemas import StartupInput
        from api.validation import validate_startup

        # Bypass pydantic validation directly to test API endpoint defense-in-depth
        invalid_input = StartupInput.model_construct(
            startup_name="TestStartup",
            idea="This is a test idea description with sufficient characters.",
            industry="AI",
            target_customers="Developers",
            target_country="Atlantis",
        )

        bg_tasks = MagicMock()
        mock_user = {"sub": "user_test_123"}

        with self.assertRaises(HTTPException) as ctx:
            asyncio.run(validate_startup(
                startup_input=invalid_input,
                background_tasks=bg_tasks,
                current_user=mock_user,
            ))
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertIn("Atlantis", ctx.exception.detail)
        # Ensure NO background tasks were launched
        bg_tasks.add_task.assert_not_called()

    def test_geo_expansion_rejects_invalid_country_before_tasks(self):
        from fastapi import HTTPException
        from api.geo import GeoExpansionInput, analyze_geo_expansion
        from pydantic import ValidationError

        # Schema rejects invalid country in target_countries list
        with self.assertRaises(ValidationError):
            GeoExpansionInput(
                project_id="proj_123",
                target_countries=["Germany", "Narnia"],
            )

        # API endpoint rejects constructed input with 400 before starting background tasks
        invalid_input = GeoExpansionInput.model_construct(
            project_id="proj_123",
            target_countries=["Germany", "Narnia"],
        )
        mock_user = {"sub": "user_test_123"}

        with self.assertRaises(HTTPException) as ctx:
            asyncio.run(analyze_geo_expansion(
                payload=invalid_input,
                current_user=mock_user,
            ))
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertIn("Narnia", ctx.exception.detail)

    def test_collectors_reject_invalid_country_offline(self):
        from utils.real_data_collector import (
            gather_market_intelligence,
            gather_competitor_intelligence,
            gather_funding_intelligence,
            gather_regulatory_data,
        )

        for collector in (
            gather_market_intelligence(startup_name="S", industry="AI", target_country="Atlantis", idea="Idea"),
            gather_competitor_intelligence(startup_name="S", industry="AI", target_country="Atlantis", idea="Idea"),
            gather_funding_intelligence(industry="AI", target_country="Atlantis"),
            gather_regulatory_data(industry="AI", target_country="Atlantis"),
        ):
            with self.assertRaises(ValueError) as ctx:
                asyncio.run(collector)
            self.assertIn("Unrecognized country or market", str(ctx.exception))

    @patch("utils.streaming.stream_agent_event", new_callable=AsyncMock)
    @patch("agents.graph.parallel_phase1", new_callable=AsyncMock)
    @patch("agents.agents.market_agent", new_callable=AsyncMock)
    def test_full_graph_aborts_on_invalid_country(self, mock_market, mock_phase1, mock_stream):
        """Task 4: Full LangGraph abort integration test verifying termination at END on invalid country."""
        from agents.graph import build_validation_graph

        real_graph = build_validation_graph()

        initial_state = {
            "project_id": "proj_abort_test_123",
            "user_id": "usr_test_123",
            "startup_name": "Atlantis Robotics",
            "idea": "Autonomous underwater robots for oceanic seabed mapping",
            "industry": "Robotics",
            "target_customers": "Marine Researchers",
            "target_country": "Atlantis",  # Invalid country!
            "business_model": "Hardware + Subscription",
            "sources": [],
            "evidence": [],
            "claims": [],
            "errors": [],
            "messages": [],
            "completed_agents": [],
        }

        final_state = asyncio.run(real_graph.ainvoke(initial_state))

        # 1. State must capture error and abort note
        self.assertIn("errors", final_state)
        self.assertTrue(any("invalid country" in str(e).lower() for e in final_state["errors"]))
        self.assertIn("Atlantis", str(final_state["errors"]))

        # 2. Pipeline must not complete any agents
        self.assertEqual(final_state["completed_agents"], [])

        # 3. Downstream phase1 and market agent nodes must NEVER have been called
        mock_phase1.assert_not_called()
        mock_market.assert_not_called()


if __name__ == "__main__":
    unittest.main()
