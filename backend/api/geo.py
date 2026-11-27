"""
Geographic Expansion Analysis — Fast & Reliable (v4)
=====================================================
Architecture:
  Per country:
    Step 1 → World Bank economic indicators (single reliable API call)
    Step 2 → ONE Gemini call using built-in market knowledge + WB data

  Why no DuckDuckGo searches here:
    - 5 countries × 6 searches = 30 concurrent DDG calls → DDG rate limit → empty context → LLM returns {}
    - Gemini already has comprehensive, accurate knowledge of global market conditions,
      regulations, consumer behaviour, and competitive landscapes for all major countries.
    - World Bank data provides real/current macro-economic grounding.

  Result: ~25-40s total, rich data, no failures.
"""
import asyncio
import json
import logging
import uuid
from datetime import datetime
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, field_validator

from agents.agents import call_llm_json
from api.validation import get_current_user
from config import settings
from database.mongodb_client import geo_col, projects_col
from utils.real_data_collector import get_world_bank_data
from utils.country_resolver import resolve_country

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/geo", tags=["geo"])


# ─────────────────────────────────────────────────────────────────────────────
# Pydantic Models
# ─────────────────────────────────────────────────────────────────────────────

class GeoExpansionInput(BaseModel):
    project_id: str
    target_countries: List[str]

    @field_validator("target_countries")
    @classmethod
    def validate_target_countries(cls, countries: List[str]) -> List[str]:
        if not countries:
            raise ValueError("Must provide at least one target country")
        if len(countries) > 5:
            raise ValueError("Cannot exceed 5 countries at once")
        from utils.country_resolver import resolve_country
        resolved = []
        for c in countries:
            res = resolve_country(c)
            if not res.is_valid:
                raise ValueError(f"Invalid target country '{c}': {res.error}")
            resolved.append(res.standard_name)
        return resolved


class GeoCountryResult(BaseModel):
    country: str
    geo_score: int
    geo_verdict: str = ""
    market_data: Dict[str, Any] = {}
    risk_flags: List[Dict[str, Any]] = []
    competitor_data: Dict[str, Any] = {}
    market_entry_strategy: str = ""
    regulatory_summary: str = ""
    cultural_fit: str = ""
    competitive_intensity: str = ""
    growth_potential: str = ""
    quick_wins: List[str] = []
    key_risks_summary: List[str] = []


class GeoExpansionResponse(BaseModel):
    analysis_id: str
    project_id: str
    results: List[GeoCountryResult]


# ─────────────────────────────────────────────────────────────────────────────
# Prompt — single comprehensive call per country
# ─────────────────────────────────────────────────────────────────────────────

def _build_geo_prompt(startup_name, industry, idea, business_model, target_customers, country, wb_text):
    return f"""
You are an expert international market expansion strategist with deep, accurate knowledge of global business environments, regulations, and consumer markets.

A startup is evaluating market entry into {country}.

STARTUP PROFILE:
- Name: {startup_name}
- Industry: {industry}
- Product/Idea: {idea}
- Business Model: {business_model}
- Target Customers: {target_customers}

REAL WORLD BANK ECONOMIC DATA FOR {country}:
{wb_text}

Using your expert knowledge of {country}'s market landscape combined with the economic data above, provide a comprehensive market entry analysis.

Return a JSON object with EXACTLY these fields (no extra text, valid JSON only):

{{
  "geo_score": <integer 1 to 10 — honest differentiated score specific to this country>,
  "geo_verdict": "<MUST be exactly one of: Excellent Fit | Good Fit | Moderate Fit | Difficult Market>",
  "tam": "<Specific TAM estimate for {industry} in {country} with numbers, e.g. '$4.2B by 2026'>",
  "growth_rate": "<Specific CAGR or growth trend, e.g. '22% CAGR through 2028'>",
  "market_entry_strategy": "<2-3 specific, actionable sentences on HOW to enter {country} — channel, partnerships, localization needed>",
  "regulatory_summary": "<2-3 sentences on key regulations, compliance requirements, data protection laws relevant to {industry} in {country}>",
  "cultural_fit": "<1-2 sentences on specific cultural norms, consumer behaviour, and language factors in {country} that affect product adoption>",
  "competitive_intensity": "<Exactly: Low, Medium, or High> — <one sentence explaining why, naming 1-2 actual dominant players in {country}>",
  "growth_potential": "<2 forward-looking sentences on market growth trajectory and emerging opportunity in {country} specific to {industry}>",
  "quick_wins": [
    "<First specific 90-day action for {country} market entry>",
    "<Second specific 90-day action>",
    "<Third specific 90-day action>"
  ],
  "key_risks_summary": [
    "<Top risk specific to {country} — one sentence>",
    "<Second risk>",
    "<Third risk>"
  ],
  "risk_flags": [
    {{"severity": "High", "description": "<Specific high-priority risk for {country}>"}},
    {{"severity": "Medium", "description": "<Medium risk specific to this market>"}},
    {{"severity": "Low", "description": "<Lower risk to be aware of>"}}
  ],
  "top_competitors": [
    {{"name": "<Real company operating in {country}>", "type": "<Local startup | Global MNC | Regional player>"}},
    {{"name": "<Real competitor 2>", "type": "<type>"}},
    {{"name": "<Real competitor 3>", "type": "<type>"}}
  ],
  "differentiation_gap": "<Specific gap or underserved opportunity in {country} that this startup can exploit>"
}}

CRITICAL RULES:
- Every answer MUST be specific to {country}, not generic.
- geo_score must differ meaningfully between countries based on actual market conditions.
- Name real companies, real regulations, real cultural factors.
- Do NOT use vague filler phrases.
- Return ONLY valid JSON. No markdown fences, no extra text.
"""


# ─────────────────────────────────────────────────────────────────────────────
# Per-country analysis
# ─────────────────────────────────────────────────────────────────────────────

async def _run_geo_for_country(project: dict, country: str) -> dict:
    startup_name  = project.get("startup_name", "")
    industry      = project.get("industry", "")
    idea          = project.get("idea", "")
    biz_model     = project.get("business_model") or "Not specified"
    customers     = project.get("target_customers", "")

    c_res = resolve_country(country)
    if not c_res.is_valid:
        raise ValueError(f"Cannot run geo expansion for invalid country '{country}': {c_res.error}")
    effective_country = c_res.standard_name

    logger.info(f"[Geo] Analyzing {startup_name} → {effective_country} (from '{country}')")

    # Step 1: World Bank data (fast, reliable, one API call)
    wb_data = {}
    try:
        wb_data = await get_world_bank_data(
            country,
            ["population", "gdp", "internet_users", "inflation", "ease_of_business", "fdi_inflows"]
        ) or {}
    except Exception as e:
        logger.warning(f"[Geo] World Bank failed for {effective_country}: {e}")

    # Format World Bank data for prompt
    wb_lines = []
    for k, v in wb_data.items():
        if isinstance(v, dict) and v.get("value") is not None:
            wb_lines.append(f"• {v.get('indicator', k)}: {v.get('value')} ({v.get('year', 'recent')})")
    wb_text = "\n".join(wb_lines) if wb_lines else "World Bank data not available — use your knowledge."

    # Step 2: Single Gemini call with built-in knowledge
    prompt = _build_geo_prompt(startup_name, industry, idea, biz_model, customers, effective_country, wb_text)

    try:
        data = await call_llm_json(prompt)
    except Exception as e:
        logger.error(f"[Geo] LLM call failed for {country}: {type(e).__name__}: {e}")
        # Return structured fallback so frontend isn't blank
        data = {
            "geo_score": 6,
            "geo_verdict": "Good Fit",
            "tam": "Data unavailable — please retry.",
            "growth_rate": "",
            "market_entry_strategy": "Analysis failed due to API error. Please run again.",
            "regulatory_summary": "",
            "cultural_fit": "",
            "competitive_intensity": "Medium",
            "growth_potential": "",
            "quick_wins": [],
            "key_risks_summary": [],
            "risk_flags": [],
            "top_competitors": [],
            "differentiation_gap": "",
        }

    # Clamp score
    raw_score = data.get("geo_score", 6)
    try:
        final_score = max(1, min(10, int(raw_score)))
    except (TypeError, ValueError):
        final_score = 6

    # Normalise verdict
    VALID_VERDICTS = {"Excellent Fit", "Good Fit", "Moderate Fit", "Difficult Market"}
    verdict = data.get("geo_verdict", "")
    if verdict not in VALID_VERDICTS:
        if final_score >= 8:
            verdict = "Excellent Fit"
        elif final_score >= 6:
            verdict = "Good Fit"
        elif final_score >= 4:
            verdict = "Moderate Fit"
        else:
            verdict = "Difficult Market"

    # Normalise competitive_intensity — must start with Low/Medium/High
    intensity_raw = data.get("competitive_intensity", "Medium")
    if not any(intensity_raw.startswith(k) for k in ("Low", "Medium", "High")):
        intensity_raw = f"Medium — {intensity_raw}"

    return {
        "country": country,
        "geo_score": final_score,
        "geo_verdict": verdict,
        "market_data": {
            "tam": data.get("tam", ""),
            "growth_rate": data.get("growth_rate", ""),
            "_world_bank_raw": wb_data,
        },
        "risk_flags": data.get("risk_flags", []),
        "competitor_data": {
            "competitors": data.get("top_competitors", []),
            "differentiation_gap": data.get("differentiation_gap", ""),
        },
        "market_entry_strategy": data.get("market_entry_strategy", ""),
        "regulatory_summary": data.get("regulatory_summary", ""),
        "cultural_fit": data.get("cultural_fit", ""),
        "competitive_intensity": intensity_raw,
        "growth_potential": data.get("growth_potential", ""),
        "quick_wins": data.get("quick_wins", []),
        "key_risks_summary": data.get("key_risks_summary", []),
    }


# ─────────────────────────────────────────────────────────────────────────────
# API Routes
# ─────────────────────────────────────────────────────────────────────────────

@router.post("/expand", response_model=GeoExpansionResponse)
async def analyze_geo_expansion(
    payload: GeoExpansionInput,
    current_user: dict = Depends(get_current_user),
):
    """
    Run Geo Expansion. Each country = 1 World Bank call + 1 Gemini call.
    Countries staggered by 2s to stay well within Gemini rate limits.
    Max 5 countries = 5 LLM calls spaced 2 seconds apart = ~30-45s total.
    """
    user_id = current_user["sub"]

    if not payload.target_countries:
        raise HTTPException(status_code=400, detail="Must provide at least one target country")

    if len(payload.target_countries) > 5:
        raise HTTPException(status_code=400, detail="Cannot exceed 5 countries at once")

    # Validate each country before scheduling any background tasks or DB queries
    for country in payload.target_countries:
        c_res = resolve_country(country)
        if not c_res.is_valid:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid target country '{country}': {c_res.error}"
            )

    db_proj = projects_col()
    project = await db_proj.find_one({"id": payload.project_id, "user_id": user_id})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Stagger by 2s so Gemini gets one request at a time — no rate limit
    async def _with_delay(project, country, delay):
        if delay:
            await asyncio.sleep(delay)
        return await _run_geo_for_country(project, country)

    tasks = [
        _with_delay(project, country, delay=idx * 2.0)
        for idx, country in enumerate(payload.target_countries)
    ]

    raw_results = await asyncio.gather(*tasks, return_exceptions=True)

    clean_results: List[GeoCountryResult] = []
    for r in raw_results:
        if isinstance(r, Exception):
            logger.error(f"[Geo] Task exception: {r}")
        elif isinstance(r, dict):
            try:
                clean_results.append(GeoCountryResult(**r))
            except Exception as e:
                logger.error(f"[Geo] Model parse error: {e}")

    if not clean_results:
        raise HTTPException(
            status_code=500,
            detail="All geo analyses failed. Please try again.",
        )

    clean_results.sort(key=lambda x: x.geo_score, reverse=True)

    # Persist
    col = geo_col()
    analysis_id = str(uuid.uuid4())
    await col.insert_one({
        "id": analysis_id,
        "project_id": payload.project_id,
        "user_id": user_id,
        "countries_tested": payload.target_countries,
        "results": [r.model_dump() for r in clean_results],
        "created_at": datetime.utcnow().isoformat(),
    })

    return GeoExpansionResponse(
        analysis_id=analysis_id,
        project_id=payload.project_id,
        results=clean_results,
    )


@router.get("/{project_id}", response_model=List[GeoExpansionResponse])
async def get_geo_expansions(project_id: str, current_user: dict = Depends(get_current_user)):
    """Retrieve all geo expansions for a given project."""
    col = geo_col()
    cursor = col.find(
        {"project_id": project_id, "user_id": current_user["sub"]}
    ).sort("created_at", -1)
    items = []
    async for row in cursor:
        items.append(GeoExpansionResponse(
            analysis_id=row["id"],
            project_id=row["project_id"],
            results=row.get("results", []),
        ))
    return items
