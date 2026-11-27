"""
VORA – 9-Agent Multi-Model Startup Validation Pipeline
======================================================
Each agent collects REAL WORLD data from live external sources:

  Agent 1  – Market Intelligence      → DuckDuckGo + Wikipedia + World Bank
  Agent 2  – Competitor Intelligence  → DuckDuckGo + Hacker News + Tavily
  Agent 3  – SWOT Analysis            → GPT-4o reasoning on real data
  Agent 4  – Customer Personas        → DuckDuckGo demographic research
  Agent 5  – Revenue Models           → Market + competitor benchmarks
  Agent 6  – Risk Assessment          → Regulatory + market + competitive risks
  Agent 7  – Idea Refinement          → All data synthesised
  Agent 8  – Funding & Investment     → VC/funding landscape (live data)
  Agent 9  – Viability Scoring        → Weighted scoring on all real data

All agents degrade gracefully if optional API keys are missing.
"""

import json
import re
import logging
import asyncio
import time
from typing import Any, Dict

from tenacity import retry, wait_exponential, stop_after_delay, retry_if_exception_type
from google.api_core.exceptions import ResourceExhausted, ServiceUnavailable
import google.generativeai as genai

import uuid

from config import settings
from models.state import AgentState
from prompts.agent_prompts import (
    MARKET_PROMPT, COMPETITOR_PROMPT, SWOT_PROMPT, PERSONA_PROMPT,
    REVENUE_PROMPT, RISK_PROMPT, REFINEMENT_PROMPT, SCORING_PROMPT,
    FUNDING_PROMPT,
)
from utils.streaming import stream_agent_event
from utils.real_data_collector import (
    gather_market_intelligence,
    gather_competitor_intelligence,
    gather_funding_intelligence,
    gather_regulatory_data,
    duckduckgo_search,
    wikipedia_search,
    wikipedia_search_with_metadata,
    get_world_bank_data,
    get_country_info,
)
from utils.country_resolver import resolve_country
from utils.financial_validator import validate_market_data
from utils.claim_verifier import extract_claims_from_market_data, verify_all_claims

logger = logging.getLogger(__name__)


def _repair_json(text: str) -> Dict:
    """
    Attempt to parse and repair potentially truncated JSON from the LLM.
    Strategy:
      1. Try direct parse (fast path).
      2. Strip markdown fences and retry.
      3. Attempt to close truncated JSON by balancing braces/brackets.
      4. Extract the largest valid JSON object found via regex.
    """
    # Fast path
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Strip markdown code fences
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```[a-zA-Z]*\n?", "", cleaned)
        cleaned = re.sub(r"```$", "", cleaned).strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    # Try to close truncated JSON by balancing braces and brackets
    def _balance(s: str) -> str:
        stack = []
        in_string = False
        escape = False
        result = list(s)
        for ch in s:
            if escape:
                escape = False
                continue
            if ch == "\\" and in_string:
                escape = True
                continue
            if ch == '"':
                in_string = not in_string
                continue
            if not in_string:
                if ch in ('{', '['):
                    stack.append('}' if ch == '{' else ']')
                elif ch in ('}', ']'):
                    if stack and stack[-1] == ch:
                        stack.pop()
        # Remove trailing commas before we close
        balanced = s.rstrip().rstrip(',')
        for closer in reversed(stack):
            balanced += closer
        return balanced

    try:
        repaired = _balance(cleaned)
        return json.loads(repaired)
    except (json.JSONDecodeError, Exception):
        pass

    # Last resort: extract first {...} blob
    match = re.search(r'(\{.*\})', cleaned, re.DOTALL)
    if match:
        try:
            repaired = _balance(match.group(1))
            return json.loads(repaired)
        except Exception:
            pass

    logger.error("_repair_json: all repair strategies failed. Returning {}.")
    return {}


# ──────────────────────────────────────────────────────────────────────────────
# LLM Client  (Gemini)
# ──────────────────────────────────────────────────────────────────────────────
def _configure_gemini() -> None:
    """Configure the Gemini SDK with the API key (idempotent)."""
    genai.configure(api_key=settings.google_api_key)

@retry(
    wait=wait_exponential(multiplier=2, min=10, max=30),
    stop=stop_after_delay(120),
    retry=retry_if_exception_type((ResourceExhausted, ServiceUnavailable, json.JSONDecodeError)),
    reraise=True
)
async def call_llm_json(
    prompt: str,
    system_msg: str = "You are a professional startup analyst. Always respond with valid JSON only.",
    temperature: float = 0.4,
) -> Dict:
    """
    Call Gemini and parse JSON response.
    Returns {} on failure — callers MUST handle empty dicts explicitly.
    """
    if not settings.google_api_key or settings.google_api_key.startswith("your_"):
        raise ValueError("Gemini API key not configured. Please set GOOGLE_API_KEY in backend/.env")

    _configure_gemini()
    model = genai.GenerativeModel(
        model_name=settings.gemini_model,
        system_instruction=system_msg,
        generation_config=genai.GenerationConfig(
            temperature=temperature,
            response_mime_type="application/json",
            max_output_tokens=8192,
        ),
    )
    try:
        response = await model.generate_content_async(prompt)
        content = response.text
        parsed = _repair_json(content)
        if not parsed:
            raise json.JSONDecodeError("Empty result from JSON repair", content, 0)
        return parsed
    except json.JSONDecodeError:
        raise
    except Exception as e:
        logger.error(f"LLM call failed: {type(e).__name__}: {e}")
        raise


# ──────────────────────────────────────────────────────────────────────────────
# Agent 1 – MARKET INTELLIGENCE
# ──────────────────────────────────────────────────────────────────────────────
async def market_agent(state: AgentState) -> AgentState:
    """
    Gathers real-world market data:
    - DuckDuckGo searches for market size, TAM/SAM/SOM, growth rates
    - Wikipedia industry background
    - World Bank economic indicators
    - REST Countries profile
    - Tavily (if key available)
    """
    project_id = state["project_id"]
    await stream_agent_event(project_id, "Market Intelligence", "running",
                             "🌍 Fetching real-world market data from live sources...")

    try:
        # ── Step 1: Collect real-world data ──
        await stream_agent_event(project_id, "Market Intelligence", "running",
                                 "📡 Querying DuckDuckGo, Wikipedia & World Bank APIs...")

        market_intel = await gather_market_intelligence(
            startup_name=state["startup_name"],
            industry=state["industry"],
            target_country=state["target_country"],
            idea=state["idea"],
            tavily_key=settings.tavily_api_key,
            user_id=state["user_id"],
        )

        real_data_text = market_intel["raw_text"]
        world_bank = market_intel["world_bank"]
        country_info = market_intel["country_info"]
        sources_count = market_intel["sources_count"]

        logger.info(f"[Market Agent] Collected {sources_count} real data points")
        await stream_agent_event(project_id, "Market Intelligence", "running",
                                 f"🤖 Analysing {sources_count} real data points with GPT-4o...")

        # ── Step 2: LLM analysis of real data ──
        prompt = MARKET_PROMPT.format(
            startup_name=state["startup_name"],
            idea=state["idea"],
            industry=state["industry"],
            target_customers=state["target_customers"],
            target_country=state["target_country"],
            business_model=state.get("business_model") or "Not specified",
            search_results=real_data_text[:6000],  # cap token usage
            world_bank_data=json.dumps(world_bank, indent=2),
            country_profile=json.dumps(country_info, indent=2),
            data_sources=f"{sources_count} live sources (DuckDuckGo, Wikipedia, World Bank, REST Countries)",
        )

        data = await call_llm_json(prompt)

        # Attach real source metadata
        data["_real_data_sources"] = market_intel.get("queries_used", {})
        data["_world_bank_raw"] = world_bank
        data["_country_info"] = country_info
        data["_sources_count"] = sources_count
        data["_data_timestamp"] = market_intel.get("data_timestamp", "")

        # ── Step 3: Deterministic Financial & Market Validation ──
        fin_validation = validate_market_data(data)
        data["validation"] = fin_validation

        # ── Step 4: Claim Extraction & Evidence-Based Verification ──
        effective_country = market_intel.get("resolved_country") or state.get("target_country", "Global")
        evidence_items = market_intel.get("evidence", [])
        extracted_claims = extract_claims_from_market_data(data, effective_country, evidence_items)
        verified_claims = verify_all_claims(extracted_claims, evidence_items)

        await stream_agent_event(project_id, "Market Intelligence", "completed",
                                 f"✅ Market analysis done — {sources_count} live data points used",
                                 {"tam": data.get("tam"), "growth_rate": data.get("growth_rate")})
        return {
            **state,
            "target_country": effective_country,
            "market_data": data,
            "sources": market_intel.get("sources", []),
            "evidence": evidence_items,
            "claims": verified_claims,
            "financial_validation": fin_validation,
            "completed_agents": ["market_agent"],
        }

    except ValueError as ve:
        # API key not configured
        logger.error(f"Market agent config error: {ve}")
        await stream_agent_event(project_id, "Market Intelligence", "failed", f"❌ {str(ve)}")
        return {**state, "errors": [f"Market agent: {str(ve)}"], "completed_agents": []}
    except Exception as e:
        logger.error(f"Market agent error: {e}", exc_info=True)
        await stream_agent_event(project_id, "Market Intelligence", "failed", f"❌ Error: {str(e)}")
        return {**state, "errors": [f"Market agent: {str(e)}"], "completed_agents": []}


# ──────────────────────────────────────────────────────────────────────────────
# Agent 2 – COMPETITOR INTELLIGENCE
# ──────────────────────────────────────────────────────────────────────────────
async def competitor_agent(state: AgentState) -> AgentState:
    """
    Gathers real competitor data:
    - DuckDuckGo searches for actual competing companies
    - Hacker News for startup activity & launches
    - Tavily for premium intel (if key available)
    """
    project_id = state["project_id"]
    await stream_agent_event(project_id, "Competitor Intelligence", "running",
                             "🔍 Mapping competitive landscape with live data...")

    try:
        await stream_agent_event(project_id, "Competitor Intelligence", "running",
                                 "📡 Searching DuckDuckGo & Hacker News for real competitors...")

        competitor_res = await gather_competitor_intelligence(
            startup_name=state["startup_name"],
            industry=state["industry"],
            target_country=state["target_country"],
            idea=state["idea"],
            tavily_key=settings.tavily_api_key,
            user_id=state["user_id"],
        )
        competitor_text = competitor_res.text if hasattr(competitor_res, "text") else str(competitor_res)
        collector_ev = competitor_res.evidence if hasattr(competitor_res, "evidence") else []

        # Additional searches for specific competitor data
        extra_searches = await asyncio.gather(
            duckduckgo_search(f"{state['industry']} companies revenue 2024 market share", max_results=4, user_id=state["user_id"]),
            duckduckgo_search(f"best {state['industry']} apps platforms 2024 review", max_results=3, user_id=state["user_id"]),
            return_exceptions=True
        )

        extra_text = ""
        all_competitor_evidence = list(collector_ev)
        for result_set in extra_searches:
            if isinstance(result_set, list):
                for r in result_set:
                    if isinstance(r, dict):
                        if r.get("evidence_id"):
                            all_competitor_evidence.append(r)
                        if r.get("snippet"):
                            extra_text += f"\n• {r['title']}: {r['snippet'][:250]}"

        full_competitor_text = competitor_text + "\n\n=== ADDITIONAL CONTEXT ===\n" + extra_text

        await stream_agent_event(project_id, "Competitor Intelligence", "running",
                                 "🤖 Analysing real competitor data with GPT-4o...")

        prompt = COMPETITOR_PROMPT.format(
            startup_name=state["startup_name"],
            idea=state["idea"],
            industry=state["industry"],
            target_customers=state["target_customers"],
            target_country=state["target_country"],
            search_results=full_competitor_text[:6000],
        )

        data = await call_llm_json(prompt)

        competitors_found = len(data.get("competitors", []))
        competitor_sources = [e["url"] for e in all_competitor_evidence if isinstance(e, dict) and e.get("url")]

        # Extract competitor claims and audit against evidence
        competitor_claims = []
        import shortuuid
        for comp in (data.get("competitors") or [])[:5]:
            c_name = comp.get("name")
            if c_name:
                funding_str = comp.get("funding")
                if funding_str:
                    competitor_claims.append({
                        "claim_id": f"clm_comp_fund_{shortuuid.uuid()[:6]}",
                        "claim_text": f"Competitor {c_name} funding: {funding_str}",
                        "category": "competitor",
                        "geography": state.get("target_country"),
                        "evidence_ids": [e["evidence_id"] for e in all_competitor_evidence if "evidence_id" in e][:2],
                        "verification_status": "unverified",
                        "is_assumption": False,
                        "explanation": "Competitor funding estimate from competitive landscape analysis."
                    })
        verified_comp_claims = verify_all_claims(competitor_claims, all_competitor_evidence)
        await stream_agent_event(project_id, "Competitor Intelligence", "completed",
                                 f"✅ Identified {competitors_found} real competitors",
                                 {"count": competitors_found})
        return {
            **state,
            "competitor_data": data,
            "sources": competitor_sources,
            "evidence": all_competitor_evidence,
            "claims": verified_comp_claims,
            "completed_agents": ["competitor_agent"],
        }

    except ValueError as ve:
        logger.error(f"Competitor agent config error: {ve}")
        await stream_agent_event(project_id, "Competitor Intelligence", "failed", f"❌ {str(ve)}")
        return {**state, "errors": [f"Competitor agent: {str(ve)}"], "completed_agents": []}
    except Exception as e:
        logger.error(f"Competitor agent error: {e}", exc_info=True)
        await stream_agent_event(project_id, "Competitor Intelligence", "failed", f"❌ Error: {str(e)}")
        return {**state, "errors": [f"Competitor agent: {str(e)}"], "completed_agents": []}


# ──────────────────────────────────────────────────────────────────────────────
# Agent 3 – SWOT ANALYSIS
# ──────────────────────────────────────────────────────────────────────────────
async def swot_agent(state: AgentState) -> AgentState:
    """
    Generates data-driven SWOT based on real market + competitor data.
    Fetches additional regulatory context for threats.
    """
    project_id = state["project_id"]
    await stream_agent_event(project_id, "SWOT Analysis", "running",
                             "📊 Running SWOT on real market + competitor data...")

    try:
        # Fetch additional regulatory data for threats
        reg_res = await gather_regulatory_data(
            industry=state["industry"],
            target_country=state["target_country"],
            tavily_key=settings.tavily_api_key,
            user_id=state["user_id"],
        )
        reg_text = reg_res.text if hasattr(reg_res, "text") else str(reg_res)
        swot_evidence = list(reg_res.evidence) if hasattr(reg_res, "evidence") else []
        swot_sources = list(reg_res.sources) if hasattr(reg_res, "sources") else []

        # Extra trend data
        trend_results = await duckduckgo_search(
            f"{state['industry']} challenges risks barriers 2024", max_results=4, user_id=state["user_id"]
        )
        trend_text = ""
        if isinstance(trend_results, list):
            for r in trend_results:
                if isinstance(r, dict):
                    if r.get("evidence_id"):
                        swot_evidence.append(r)
                    if r.get("url") and r["url"] not in swot_sources:
                        swot_sources.append(r["url"])
                    if r.get("snippet"):
                        trend_text += f"\n• {r.get('title','')}: {r.get('snippet','')[:200]}"

        prompt = SWOT_PROMPT.format(
            startup_name=state["startup_name"],
            idea=state["idea"],
            industry=state["industry"],
            target_customers=state["target_customers"],
            target_country=state["target_country"],
            market_data=json.dumps(state.get("market_data") or {}, indent=2)[:2000],
            competitor_data=json.dumps(state.get("competitor_data") or {}, indent=2)[:2000],
            regulatory_context=reg_text[:1500],
            industry_challenges=trend_text[:800],
        )

        data = await call_llm_json(prompt)

        # Tag SWOT threats as qualitative risk assumptions
        swot_claims = []
        for threat in (data.get("threats") or [])[:3]:
            if isinstance(threat, str) and threat.strip():
                swot_claims.append({
                    "claim_id": f"clm_swot_{uuid.uuid4().hex[:8]}",
                    "claim_text": threat.strip()[:200],
                    "category": "threat",
                    "geography": state.get("target_country"),
                    "evidence_ids": [e["evidence_id"] for e in swot_evidence if isinstance(e, dict) and "evidence_id" in e][:2],
                    "verification_status": "unverified",
                    "is_assumption": True,
                    "explanation": "Qualitative threat identified in SWOT analysis."
                })
        verified_swot_claims = verify_all_claims(swot_claims, swot_evidence) if swot_claims else []

        await stream_agent_event(project_id, "SWOT Analysis", "completed",
                                 "✅ SWOT analysis grounded in real data")
        return {
            **state,
            "swot_data": data,
            "sources": swot_sources,
            "evidence": swot_evidence,
            "claims": verified_swot_claims,
            "completed_agents": ["swot_agent"]
        }

    except ValueError as ve:
        logger.error(f"SWOT agent config error: {ve}")
        await stream_agent_event(project_id, "SWOT Analysis", "failed", f"❌ {str(ve)}")
        return {**state, "errors": [f"SWOT agent: {str(ve)}"], "completed_agents": []}
    except Exception as e:
        logger.error(f"SWOT agent error: {e}", exc_info=True)
        await stream_agent_event(project_id, "SWOT Analysis", "failed", f"❌ Error: {str(e)}")
        return {**state, "errors": [f"SWOT agent: {str(e)}"], "completed_agents": []}


# ──────────────────────────────────────────────────────────────────────────────
# Agent 4 – CUSTOMER PERSONAS
# ──────────────────────────────────────────────────────────────────────────────
async def persona_agent(state: AgentState) -> AgentState:
    """
    Creates realistic customer personas backed by real demographic data.
    Fetches country demographics from World Bank + DuckDuckGo.
    """
    project_id = state["project_id"]
    await stream_agent_event(project_id, "Customer Personas", "running",
                             "👥 Researching real customer demographics...")

    try:
        # Fetch real demographic and customer behavior data
        demo_results = await asyncio.gather(
            duckduckgo_search(
                f"{state['target_customers']} demographics {state['target_country']} 2024", max_results=4, user_id=state["user_id"]
            ),
            duckduckgo_search(
                f"{state['industry']} customer behavior user survey 2024", max_results=4, user_id=state["user_id"]
            ),
            wikipedia_search_with_metadata(f"{state['target_customers']} demographics"),
            return_exceptions=True
        )

        demo_text = ""
        persona_evidence = []
        persona_sources = []
        for r in demo_results:
            if isinstance(r, list):
                for item in r:
                    if isinstance(item, dict):
                        if item.get("evidence_id"):
                            persona_evidence.append(item)
                        if item.get("url") and item["url"] not in persona_sources:
                            persona_sources.append(item["url"])
                        if item.get("snippet"):
                            demo_text += f"\n• {item.get('title','')}: {item.get('snippet','')[:250]}"
            elif isinstance(r, dict):
                w_ev = r.get("evidence") or []
                for item in w_ev:
                    if isinstance(item, dict):
                        if item.get("evidence_id"):
                            persona_evidence.append(item)
                        if item.get("url") and item["url"] not in persona_sources:
                            persona_sources.append(item["url"])
                if r.get("raw_text"):
                    demo_text += f"\n\nWikipedia Context: {r['raw_text'][:400]}"

        prompt = PERSONA_PROMPT.format(
            startup_name=state["startup_name"],
            idea=state["idea"],
            industry=state["industry"],
            target_customers=state["target_customers"],
            target_country=state["target_country"],
            demographic_research=demo_text[:2000],
        )

        data = await call_llm_json(prompt)
        personas = data.get("personas", [])

        # Personas are qualitative representations/assumptions
        persona_claims = []
        for p in (personas or [])[:3]:
            if isinstance(p, dict) and p.get("name"):
                persona_claims.append({
                    "claim_id": f"clm_persona_{uuid.uuid4().hex[:8]}",
                    "claim_text": f"Customer persona model: {p.get('name')} ({p.get('role', 'User')}) in {state.get('target_country')}",
                    "category": "persona",
                    "geography": state.get("target_country"),
                    "evidence_ids": [e["evidence_id"] for e in persona_evidence if isinstance(e, dict) and "evidence_id" in e][:2],
                    "verification_status": "assumption",
                    "is_assumption": True,
                    "explanation": "Target customer persona is a structured qualitative assumption."
                })

        await stream_agent_event(project_id, "Customer Personas", "completed",
                                 f"✅ {len(personas)} data-backed personas generated",
                                 {"count": len(personas)})
        return {
            **state,
            "personas": personas,
            "sources": persona_sources,
            "evidence": persona_evidence,
            "claims": persona_claims,
            "completed_agents": ["persona_agent"]
        }

    except ValueError as ve:
        logger.error(f"Persona agent config error: {ve}")
        await stream_agent_event(project_id, "Customer Personas", "failed", f"❌ {str(ve)}")
        return {**state, "errors": [f"Persona agent: {str(ve)}"], "completed_agents": []}
    except Exception as e:
        logger.error(f"Persona agent error: {e}", exc_info=True)
        await stream_agent_event(project_id, "Customer Personas", "failed", f"❌ Error: {str(e)}")
        return {**state, "errors": [f"Persona agent: {str(e)}"], "completed_agents": []}


# ──────────────────────────────────────────────────────────────────────────────
# Agent 5 – REVENUE MODELS
# ──────────────────────────────────────────────────────────────────────────────
async def revenue_agent(state: AgentState) -> AgentState:
    """
    Analyses revenue models using real competitor pricing data.
    Searches for industry-standard pricing benchmarks.
    """
    project_id = state["project_id"]
    await stream_agent_event(project_id, "Revenue Models", "running",
                             "💰 Researching real pricing & revenue benchmarks...")

    try:
        # Gather real pricing/revenue data
        pricing_results = await asyncio.gather(
            duckduckgo_search(
                f"{state['industry']} startup pricing model SaaS subscription 2024", max_results=4, user_id=state["user_id"]
            ),
            duckduckgo_search(
                f"{state['industry']} revenue monetization strategy 2024", max_results=3, user_id=state["user_id"]
            ),
            duckduckgo_search(
                f"{state['industry']} average revenue per user ARPU 2024", max_results=3, user_id=state["user_id"]
            ),
            return_exceptions=True
        )

        pricing_text = ""
        revenue_evidence = []
        revenue_sources = []
        for result_set in pricing_results:
            if isinstance(result_set, list):
                for r in result_set:
                    if isinstance(r, dict):
                        if r.get("evidence_id"):
                            revenue_evidence.append(r)
                        if r.get("url") and r["url"] not in revenue_sources:
                            revenue_sources.append(r["url"])
                        if r.get("snippet"):
                            pricing_text += f"\n• {r.get('title','')}: {r.get('snippet','')[:250]}"

        prompt = REVENUE_PROMPT.format(
            startup_name=state["startup_name"],
            idea=state["idea"],
            industry=state["industry"],
            target_customers=state["target_customers"],
            business_model=state.get("business_model") or "Not specified",
            market_data=json.dumps(state.get("market_data") or {}, indent=2)[:2000],
            pricing_research=pricing_text[:2000],
        )

        data = await call_llm_json(prompt)
        models = data.get("revenue_models", [])

        # Extract revenue model projections as assumptions/estimates
        revenue_claims = []
        for m in (models or [])[:3]:
            if isinstance(m, dict):
                m_name = m.get("pricing_strategy") or m.get("model_name") or "Revenue Model"
                arpu = m.get("projected_arpu") or m.get("price_point")
                if arpu:
                    revenue_claims.append({
                        "claim_id": f"clm_rev_{uuid.uuid4().hex[:8]}",
                        "claim_text": f"Projected revenue pricing ({m_name}): {arpu}",
                        "category": "revenue_model",
                        "geography": state.get("target_country"),
                        "evidence_ids": [e["evidence_id"] for e in revenue_evidence if isinstance(e, dict) and "evidence_id" in e][:2],
                        "verification_status": "assumption",
                        "is_assumption": True,
                        "explanation": "Revenue projection and pricing assumption derived from benchmark models."
                    })

        await stream_agent_event(project_id, "Revenue Models", "completed",
                                 f"✅ {len(models)} revenue models evaluated with real benchmarks",
                                 {"count": len(models)})
        return {
            **state,
            "revenue_models": models,
            "sources": revenue_sources,
            "evidence": revenue_evidence,
            "claims": revenue_claims,
            "completed_agents": ["revenue_agent"]
        }

    except ValueError as ve:
        logger.error(f"Revenue agent config error: {ve}")
        await stream_agent_event(project_id, "Revenue Models", "failed", f"❌ {str(ve)}")
        return {**state, "errors": [f"Revenue agent: {str(ve)}"], "completed_agents": []}
    except Exception as e:
        logger.error(f"Revenue agent error: {e}", exc_info=True)
        await stream_agent_event(project_id, "Revenue Models", "failed", f"❌ Error: {str(e)}")
        return {**state, "errors": [f"Revenue agent: {str(e)}"], "completed_agents": []}


# ──────────────────────────────────────────────────────────────────────────────
# Agent 6 – RISK ASSESSMENT
# ──────────────────────────────────────────────────────────────────────────────
async def risk_agent(state: AgentState) -> AgentState:
    """
    Identifies real risks based on:
    - Live regulatory research (DuckDuckGo)
    - World Bank country risk indicators
    - Competitor threat signals
    - Industry-specific failure patterns
    """
    project_id = state["project_id"]
    await stream_agent_event(project_id, "Risk Assessment", "running",
                             "⚠️ Assessing real-world risks from live data...")

    try:
        # Gather regulatory + failure data
        reg_task = gather_regulatory_data(
            industry=state["industry"],
            target_country=state["target_country"],
            tavily_key=settings.tavily_api_key,
            user_id=state["user_id"],
        )
        failure_task = duckduckgo_search(
            f"{state['industry']} startup failure reasons challenges 2024", max_results=4, user_id=state["user_id"]
        )
        risk_task = duckduckgo_search(
            f"{state['industry']} market risks threats {state['target_country']} 2024", max_results=4, user_id=state["user_id"]
        )
        wb_task = get_world_bank_data(state["target_country"], ["inflation", "ease_of_business", "fdi_inflows"])

        reg_data, failure_results, risk_results, wb_risk = await asyncio.gather(
            reg_task, failure_task, risk_task, wb_task, return_exceptions=True
        )

        risk_context = ""
        risk_evidence = []
        risk_sources = []

        if hasattr(reg_data, "evidence") and isinstance(reg_data.evidence, list):
            risk_evidence.extend(reg_data.evidence)
        if hasattr(reg_data, "sources") and isinstance(reg_data.sources, list):
            risk_sources.extend(reg_data.sources)
        if isinstance(reg_data, str):
            risk_context += f"\n{reg_data[:1500]}"

        for r_list in (failure_results, risk_results):
            if isinstance(r_list, list):
                for r in r_list:
                    if isinstance(r, dict):
                        if r.get("evidence_id"):
                            risk_evidence.append(r)
                        if r.get("url") and r["url"] not in risk_sources:
                            risk_sources.append(r["url"])
                        if r.get("snippet"):
                            risk_context += f"\n• {r.get('title','')}: {r.get('snippet','')[:250]}"

        wb_risk_text = ""
        if isinstance(wb_risk, dict):
            if "_evidence" in wb_risk and isinstance(wb_risk["_evidence"], list):
                risk_evidence.extend(wb_risk["_evidence"])
            for k, v in wb_risk.items():
                if isinstance(v, dict):
                    wb_risk_text += f"\n• {v.get('indicator', k)}: {v.get('value')} ({v.get('year', '')})"

        prompt = RISK_PROMPT.format(
            startup_name=state["startup_name"],
            idea=state["idea"],
            industry=state["industry"],
            target_country=state["target_country"],
            market_data=json.dumps(state.get("market_data") or {}, indent=2)[:800],
            competitor_data=json.dumps(state.get("competitor_data") or {}, indent=2)[:800],
            risk_context=risk_context[:1500],
            country_risk_indicators=wb_risk_text[:300],
        )

        data = await call_llm_json(prompt)
        flags = data.get("risk_flags", [])

        risk_claims = []
        for rf in (flags or [])[:3]:
            if isinstance(rf, dict) and rf.get("risk"):
                risk_claims.append({
                    "claim_id": f"clm_risk_{uuid.uuid4().hex[:8]}",
                    "claim_text": f"Risk assessment: {rf.get('risk')} (Severity: {rf.get('severity', 'Moderate')})",
                    "category": "risk",
                    "geography": state.get("target_country"),
                    "evidence_ids": [e["evidence_id"] for e in risk_evidence if isinstance(e, dict) and "evidence_id" in e][:2],
                    "verification_status": "assumption",
                    "is_assumption": True,
                    "explanation": f"Risk assessment assumption: {rf.get('mitigation', '')[:100]}"
                })

        await stream_agent_event(project_id, "Risk Assessment", "completed",
                                 f"✅ {len(flags)} risks identified from real data",
                                 {"count": len(flags)})
        return {
            **state,
            "risk_flags": flags,
            "sources": risk_sources,
            "evidence": risk_evidence,
            "claims": risk_claims,
            "completed_agents": ["risk_agent"]
        }

    except ValueError as ve:
        logger.error(f"Risk agent config error: {ve}")
        await stream_agent_event(project_id, "Risk Assessment", "failed", f"❌ {str(ve)}")
        return {**state, "errors": [f"Risk agent: {str(ve)}"], "completed_agents": []}
    except Exception as e:
        logger.error(f"Risk agent error: {e}", exc_info=True)
        await stream_agent_event(project_id, "Risk Assessment", "failed", f"❌ Error: {str(e)}")
        return {**state, "errors": [f"Risk agent: {str(e)}"], "completed_agents": []}


# ──────────────────────────────────────────────────────────────────────────────
# Agent 7 – IDEA REFINEMENT
# ──────────────────────────────────────────────────────────────────────────────
async def refinement_agent(state: AgentState) -> AgentState:
    """
    Generates actionable refinements based on all real data collected.
    Searches for successful pivots and analogous case studies.
    """
    project_id = state["project_id"]
    await stream_agent_event(project_id, "Idea Refinement", "running",
                             "💡 Finding real case studies for refinement suggestions...")

    try:
        # Search for real pivots and success stories
        pivot_results = await asyncio.gather(
            duckduckgo_search(
                f"{state['industry']} startup pivot success case study 2024", max_results=4, user_id=state["user_id"]
            ),
            duckduckgo_search(
                f"how to improve {state['industry']} startup product market fit", max_results=4, user_id=state["user_id"]
            ),
            return_exceptions=True
        )

        pivot_text = ""
        refinement_evidence = []
        refinement_sources = []
        for result_set in pivot_results:
            if isinstance(result_set, list):
                for r in result_set:
                    if isinstance(r, dict):
                        if r.get("evidence_id"):
                            refinement_evidence.append(r)
                        if r.get("url") and r["url"] not in refinement_sources:
                            refinement_sources.append(r["url"])
                        if r.get("snippet"):
                            pivot_text += f"\n• {r.get('title','')}: {r.get('snippet','')[:250]}"

        prompt = REFINEMENT_PROMPT.format(
            startup_name=state["startup_name"],
            idea=state["idea"],
            industry=state["industry"],
            target_customers=state["target_customers"],
            target_country=state["target_country"],
            market_data=json.dumps(state.get("market_data") or {}, indent=2)[:800],
            competitor_data=json.dumps(state.get("competitor_data") or {}, indent=2)[:800],
            swot_data=json.dumps(state.get("swot_data") or {}, indent=2)[:600],
            case_studies=pivot_text[:1000],
        )

        data = await call_llm_json(prompt)
        suggestions = data.get("suggestions", [])
        await stream_agent_event(project_id, "Idea Refinement", "completed",
                                 f"✅ {len(suggestions)} actionable refinements from real data",
                                 {"count": len(suggestions)})
        return {
            **state,
            "refinement_suggestions": suggestions,
            "sources": refinement_sources,
            "evidence": refinement_evidence,
            "completed_agents": ["refinement_agent"]
        }

    except ValueError as ve:
        logger.error(f"Refinement agent config error: {ve}")
        await stream_agent_event(project_id, "Idea Refinement", "failed", f"❌ {str(ve)}")
        return {**state, "errors": [f"Refinement agent: {str(ve)}"], "completed_agents": []}
    except Exception as e:
        logger.error(f"Refinement agent error: {e}", exc_info=True)
        await stream_agent_event(project_id, "Idea Refinement", "failed", f"❌ Error: {str(e)}")
        return {**state, "errors": [f"Refinement agent: {str(e)}"], "completed_agents": []}


# ──────────────────────────────────────────────────────────────────────────────
# Agent 8 – FUNDING & INVESTMENT INTELLIGENCE  (NEW dedicated agent)
# ──────────────────────────────────────────────────────────────────────────────
async def funding_agent(state: AgentState) -> AgentState:
    """
    NEW agent — Analyses real-world VC/funding landscape:
    - Live DuckDuckGo searches for funding rounds in this industry
    - Hacker News "Who's Raising" style data
    - World Bank FDI indicators
    - Stage-appropriate funding advice
    """
    project_id = state["project_id"]
    await stream_agent_event(project_id, "Funding Intelligence", "running",
                             "💼 Researching real VC & funding landscape...")

    try:
        funding_res = await gather_funding_intelligence(
            industry=state["industry"],
            target_country=state["target_country"],
            tavily_key=settings.tavily_api_key,
            user_id=state["user_id"],
        )
        funding_text = funding_res.text if hasattr(funding_res, "text") else str(funding_res)
        all_funding_evidence = list(funding_res.evidence) if hasattr(funding_res, "evidence") else []
        funding_sources = list(funding_res.sources) if hasattr(funding_res, "sources") else []

        # Extra: top accelerators/investors in this space
        investor_results = await asyncio.gather(
            duckduckgo_search(
                f"top VCs investors {state['industry']} startup funding 2024", max_results=4, user_id=state["user_id"]
            ),
            duckduckgo_search(
                f"{state['industry']} accelerator incubator programs {state['target_country']} 2024", max_results=3, user_id=state["user_id"]
            ),
            return_exceptions=True
        )

        investor_text = ""
        for result_set in investor_results:
            if isinstance(result_set, list):
                for r in result_set:
                    if isinstance(r, dict):
                        if r.get("evidence_id"):
                            all_funding_evidence.append(r)
                        if r.get("url") and r["url"] not in funding_sources:
                            funding_sources.append(r["url"])
                        if r.get("snippet"):
                            investor_text += f"\n• {r.get('title','')}: {r.get('snippet','')[:250]}"

        wb_fdi = await get_world_bank_data(state["target_country"], ["fdi_inflows", "ease_of_business"])
        if isinstance(wb_fdi, dict) and "_evidence" in wb_fdi:
            all_funding_evidence.extend(wb_fdi["_evidence"])

        wb_text = ""
        for k, v in (wb_fdi or {}).items():
            if isinstance(v, dict):
                wb_text += f"\n• {v.get('indicator', k)}: {v.get('value')} ({v.get('year', '')})"

        full_funding_context = (
            funding_text + "\n\n=== TOP INVESTORS & ACCELERATORS ===\n" + investor_text
            + "\n\n=== COUNTRY FDI DATA ===\n" + wb_text
        )

        prompt = FUNDING_PROMPT.format(
            startup_name=state["startup_name"],
            idea=state["idea"],
            industry=state["industry"],
            target_country=state["target_country"],
            business_model=state.get("business_model") or "Not specified",
            market_data=json.dumps(state.get("market_data") or {}, indent=2)[:1500],
            funding_research=full_funding_context[:5000],
        )

        data = await call_llm_json(prompt)

        # Distinguish sourced funding facts from recommendations/assumptions
        funding_claims = []
        cap_req = data.get("recommended_raise") or data.get("estimated_capital_required")
        if cap_req:
            funding_claims.append({
                "claim_id": f"clm_fund_{uuid.uuid4().hex[:8]}",
                "claim_text": f"Recommended capital raise ({data.get('recommended_stage', 'Early Stage')}): {cap_req}",
                "category": "funding",
                "geography": state.get("target_country"),
                "evidence_ids": [e["evidence_id"] for e in all_funding_evidence if isinstance(e, dict) and "evidence_id" in e][:2],
                "verification_status": "assumption",
                "is_assumption": True,
                "explanation": "Capital requirement is a strategic recommendation based on industry benchmarks."
            })
        seed_round = data.get("average_seed_round")
        if seed_round:
            funding_claims.append({
                "claim_id": f"clm_seed_{uuid.uuid4().hex[:8]}",
                "claim_text": f"Average industry seed round: {seed_round}",
                "category": "funding_benchmark",
                "geography": state.get("target_country"),
                "evidence_ids": [e["evidence_id"] for e in all_funding_evidence if isinstance(e, dict) and "evidence_id" in e][:2],
                "verification_status": "unverified",
                "is_assumption": False,
                "explanation": "Industry benchmark seed round size from market intelligence."
            })
        verified_fund_claims = verify_all_claims(funding_claims, all_funding_evidence) if funding_claims else []

        await stream_agent_event(project_id, "Funding Intelligence", "completed",
                                 "✅ Funding landscape analysis complete",
                                 {"funding_stage": data.get("recommended_stage", "Seed")})
        return {
            **state,
            "funding_data": data,
            "sources": funding_sources,
            "evidence": all_funding_evidence,
            "claims": verified_fund_claims,
            "completed_agents": ["funding_agent"]
        }

    except ValueError as ve:
        logger.error(f"Funding agent config error: {ve}")
        await stream_agent_event(project_id, "Funding Intelligence", "failed", f"❌ {str(ve)}")
        return {**state, "errors": [f"Funding agent: {str(ve)}"], "completed_agents": []}
    except Exception as e:
        logger.error(f"Funding agent error: {e}", exc_info=True)
        await stream_agent_event(project_id, "Funding Intelligence", "failed", f"❌ Error: {str(e)}")
        return {**state, "errors": [f"Funding agent: {str(e)}"], "completed_agents": []}


# ──────────────────────────────────────────────────────────────────────────────
# Agent 9 – VIABILITY SCORING
# ──────────────────────────────────────────────────────────────────────────────
async def scoring_agent(state: AgentState) -> AgentState:
    """
    Final scoring agent — produces a DYNAMIC viability score:
    - Uses ALL real data gathered by the 8 preceding agents
    - Score varies meaningfully based on actual market signals
    - Every startup gets a unique score based on its specific data
    - Audits factual claims vs assumptions vs contradicted evidence
    """
    project_id = state["project_id"]
    await stream_agent_event(project_id, "Viability Scoring", "running",
                             "🎯 Computing viability score from all real-world data...")

    try:
        # Summarise key signals for scoring
        market_data = state.get("market_data") or {}
        competitor_data = state.get("competitor_data") or {}
        swot_data = state.get("swot_data") or {}
        revenue_models = state.get("revenue_models") or []
        risk_flags = state.get("risk_flags") or []
        funding_data = state.get("funding_data") or {}
        errors = state.get("errors") or []
        claims = state.get("claims") or []
        fin_validation = state.get("financial_validation") or {}

        verified_claims = [c for c in claims if isinstance(c, dict) and c.get("verification_status") == "verified"]
        unverified_claims = [c for c in claims if isinstance(c, dict) and c.get("verification_status") == "unverified"]
        contradicted_claims = [c for c in claims if isinstance(c, dict) and c.get("verification_status") == "contradicted"]
        assumptions = [c for c in claims if isinstance(c, dict) and (c.get("is_assumption") or c.get("verification_status") == "assumption")]

        is_math_valid = fin_validation.get("is_valid", True) if fin_validation else True

        # Compute data richness score to inform LLM
        data_signals = {
            "market_data_available": bool(market_data),
            "competitor_data_available": bool(competitor_data),
            "swot_data_available": bool(swot_data),
            "revenue_models_count": len(revenue_models),
            "risk_flags_count": len(risk_flags),
            "funding_data_available": bool(funding_data),
            "world_bank_data": bool(market_data.get("_world_bank_raw")),
            "sources_count": len(state.get("sources") or []),
            "evidence_count": len(state.get("evidence") or []),
            "claims_total": len(claims),
            "claims_verified_count": len(verified_claims),
            "claims_unverified_count": len(unverified_claims),
            "claims_contradicted_count": len(contradicted_claims),
            "claims_assumptions_count": len(assumptions),
            "mathematical_consistency": is_math_valid,
            "failed_agents": errors,
            "completed_agents": state.get("completed_agents", []),
        }

        prompt = SCORING_PROMPT.format(
            startup_name=state["startup_name"],
            idea=state["idea"],
            industry=state["industry"],
            target_country=state.get("target_country", ""),
            market_data=json.dumps(market_data, indent=2)[:2000],
            competitor_data=json.dumps(competitor_data, indent=2)[:2000],
            swot_data=json.dumps(swot_data, indent=2)[:1000],
            revenue_models=json.dumps(revenue_models, indent=2)[:1000],
            risk_flags=json.dumps(risk_flags, indent=2)[:1000],
            funding_data=json.dumps(funding_data, indent=2)[:800],
            data_signals=json.dumps(data_signals, indent=2),
        )

        from services.doc_theme import CATEGORY_MAX_DICT
        MAX_CATS = CATEGORY_MAX_DICT

        data = {}
        for attempt in range(2):
            data = await call_llm_json(prompt)
            breakdown = data.get("score_breakdown", {})
            if isinstance(breakdown, dict) and all(k in breakdown for k in MAX_CATS.keys()):
                break
            if attempt == 0:
                logger.warning(f"Missing or invalid breakdown: {breakdown}. Retrying...")

        breakdown = data.get("score_breakdown", {})
        if not isinstance(breakdown, dict):
            breakdown = {}
        score_explanations = data.get("score_explanations", {})
        if not isinstance(score_explanations, dict):
            score_explanations = {}
        
        processed_breakdown = {}
        for k, max_v in MAX_CATS.items():
            raw_val = breakdown.get(k)
            if raw_val is None:
                score_explanations[k] = f"Score assigned 0 as the data for this category was insufficient or missing."
                processed_breakdown[k] = 0
            else:
                try:
                    val = int(raw_val)
                    processed_breakdown[k] = max(0, min(val, max_v))
                except (ValueError, TypeError):
                    score_explanations[k] = f"Score assigned 0 as the value provided was unparseable or invalid."
                    processed_breakdown[k] = 0

        # TASK 8: Deterministic Safeguards
        # Safeguard 1: Contradicted core market claims must not silently inflate market_size
        contradicted_market = [
            c for c in contradicted_claims
            if isinstance(c, dict) and c.get("category") == "market_size"
        ]
        if contradicted_market:
            orig_ms = processed_breakdown.get("market_size", 25)
            if orig_ms > 8:
                processed_breakdown["market_size"] = 8
                orig_exp = score_explanations.get("market_size", "")
                score_explanations["market_size"] = (
                    f"[Deterministic Safeguard: Market size score capped at 8/25 because core market claim(s) "
                    f"were contradicted by empirical evidence.] {orig_exp}".strip()
                )

        score = sum(processed_breakdown.values())

        # Safeguard 2: Financial mathematical invalidity caps verdict at Potential (max 64)
        if not is_math_valid and score >= 65:
            score = 64
            warn_str = "; ".join(fin_validation.get("warnings", ["Ordering violation"]))
            score_explanations["mathematical_consistency"] = (
                f"[Deterministic Safeguard: Overall viability score capped at 64 ('Potential') "
                f"due to mathematical inconsistency in financial sizing: {warn_str}.]"
            )

        if score >= 80:
            verdict = "Exceptional"
        elif score >= 65:
            verdict = "Strong"
        elif score >= 50:
            verdict = "Potential"
        else:
            verdict = "Weak"

        llm_score = data.get("overall_score", 0)
        if llm_score != score:
            logger.warning(f"Consistency warning: LLM total {llm_score} != computed {score}. Using computed.")

        summary = data.get("executive_summary", "")
        action_plan = data.get("action_plan", [])

        # Document material evidentiary status in score_explanations
        if contradicted_claims:
            score_explanations["evidentiary_alert"] = (
                f"High-Risk Evidence Discrepancy: {len(contradicted_claims)} claim(s) directly contradicted by empirical sources."
            )
        elif unverified_claims:
            score_explanations["evidentiary_note"] = (
                f"Caution: {len(unverified_claims)} empirical claim(s) remain unverified against collected sources."
            )
        if not is_math_valid and "mathematical_consistency" not in score_explanations:
            score_explanations["mathematical_consistency"] = (
                f"Market sizing consistency warning: {'; '.join(fin_validation.get('warnings', ['Discrepancy detected']))}."
            )

        # Sanity check: ensure score is meaningfully derived from real data
        if score == 50 and not market_data:
            logger.warning("Score is 50 and market_data is empty — LLM may have used default. Flagging.")

        await stream_agent_event(project_id, "Viability Scoring", "completed",
                                 f"✅ Viability Score: {score}/100 — {verdict}",
                                 {"score": score, "verdict": verdict, "breakdown": processed_breakdown})

        return {
            **state,
            "overall_score": score,
            "verdict": verdict,
            "score_breakdown": processed_breakdown,
            "score_explanations": score_explanations,
            "executive_summary": summary,
            "action_plan": action_plan,
            "completed_agents": ["scoring_agent"],
        }

    except ValueError as ve:
        logger.error(f"Scoring agent config error: {ve}")
        await stream_agent_event(project_id, "Viability Scoring", "failed", f"❌ {str(ve)}")
        return {**state, "errors": [f"Scoring agent: {str(ve)}"], "completed_agents": []}
    except Exception as e:
        logger.error(f"Scoring agent error: {e}", exc_info=True)
        await stream_agent_event(project_id, "Viability Scoring", "failed", f"❌ Error: {str(e)}")
        return {**state, "errors": [f"Scoring agent: {str(e)}"], "completed_agents": []}


# ──────────────────────────────────────────────────────────────────────────────
# AGENT 10 – PITCH DECK GENERATOR
# ──────────────────────────────────────────────────────────────────────────────
async def pitch_deck_agent(state: AgentState) -> AgentState:
    """
    Generates a 10-slide pitch deck structure from the compiled report data.
    Ensures unsupported numerical claims are clearly labelled as estimates.
    """
    project_id = state["project_id"]
    await stream_agent_event(project_id, "Pitch Deck Generator", "running",
                             "🎯 Designing 10-slide investor pitch deck...")

    try:
        from prompts.agent_prompts import PITCH_DECK_PROMPT

        # Summarise key signals for pitch deck context
        market_data = state.get("market_data") or {}
        competitor_data = state.get("competitor_data") or {}
        swot_data = state.get("swot_data") or {}
        revenue_models = state.get("revenue_models") or []
        risk_flags = state.get("risk_flags") or []
        funding_data = state.get("funding_data") or {}
        personas = state.get("personas") or []
        claims = state.get("claims") or []

        unverified_claims = [c for c in claims if isinstance(c, dict) and c.get("verification_status") in ("unverified", "contradicted")]
        assumptions = [c for c in claims if isinstance(c, dict) and (c.get("is_assumption") or c.get("verification_status") == "assumption")]

        report_context_dict = {
            "market": market_data,
            "competition": competitor_data,
            "swot": swot_data,
            "revenue": revenue_models,
            "risk": risk_flags,
            "funding": funding_data,
            "personas": personas,
            "executive_summary": state.get("executive_summary", ""),
            "action_plan": state.get("action_plan", []),
            "unverified_figures_notice": f"{len(unverified_claims)} unverified claims; {len(assumptions)} model assumptions."
        }

        prompt = PITCH_DECK_PROMPT.format(
            startup_name=state["startup_name"],
            idea=state["idea"],
            industry=state["industry"],
            report_context=json.dumps(report_context_dict, indent=2)[:10000]
        )

        data = await call_llm_json(prompt)
        slides = data.get("slides", [])

        # Post-process slides: Ensure slides do not silently present unverified projections as verified facts
        has_unverified = bool(unverified_claims or assumptions)
        top_sources = (state.get("sources") or [])[:3]

        for s in slides:
            if isinstance(s, dict):
                title = (s.get("title") or "").lower()
                content = s.get("content") or ""
                # If slide discusses Market Opportunity, Financial Projections, or Funding Ask
                if any(k in title for k in ("market", "financial", "projection", "funding", "traction")):
                    if has_unverified and not any(tag in content for tag in ("[Estimate", "[Assumption", "[Unverified", "projections")):
                        s["content"] = content.rstrip() + "\n• Note: Financial and market figures include startup projections / unverified estimates."
                if top_sources and "references" not in s:
                    s["references"] = top_sources

        await stream_agent_event(project_id, "Pitch Deck Generator", "completed",
                                 f"✅ Generated {len(slides)}-slide pitch deck",
                                 {"count": len(slides)})

        return {
            **state,
            "pitch_deck": slides,
            "completed_agents": ["pitch_deck_agent"],
        }

    except Exception as e:
        logger.error(f"Pitch Deck agent error: {e}", exc_info=True)
        await stream_agent_event(project_id, "Pitch Deck Generator", "failed", f"❌ Error: {str(e)}")
        return {**state, "errors": [f"Pitch Deck agent: {str(e)}"], "completed_agents": []}
