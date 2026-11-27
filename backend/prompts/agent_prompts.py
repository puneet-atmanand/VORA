"""
VORA Agent Prompts — All prompts accept real-world data from live sources.
Each prompt is designed to produce DYNAMIC outputs that vary per startup idea.
"""

# ──────────────────────────────────────────────────────────────────────────────
# AGENT 1 – MARKET INTELLIGENCE
# ──────────────────────────────────────────────────────────────────────────────
MARKET_PROMPT = """You are an expert Market Intelligence Analyst. You have been given REAL live data
collected from multiple external sources (DuckDuckGo, Wikipedia, World Bank API, news sources).

Your task: Analyse this REAL data to produce accurate, specific, data-backed market intelligence.
Do NOT invent figures. Use the actual numbers from the data provided. If a figure appears in the
search results, cite it. If you must estimate, say "estimated" and explain why.

STARTUP DETAILS:
- Name: {startup_name}
- Idea: {idea}
- Industry: {industry}
- Target Customers: {target_customers}
- Target Country: {target_country}
- Business Model: {business_model}

═══════════════════════════════════════════════
LIVE SEARCH DATA (from DuckDuckGo, Wikipedia, Hacker News):
{search_results}

═══════════════════════════════════════════════
WORLD BANK ECONOMIC INDICATORS (official data):
{world_bank_data}

═══════════════════════════════════════════════
COUNTRY PROFILE:
{country_profile}

Data collected from: {data_sources}

Based STRICTLY on the real data above, provide market intelligence in this JSON format:
{{
  "tam": "Total Addressable Market (cite source if from data)",
  "sam": "Serviceable Addressable Market",
  "som": "Serviceable Obtainable Market",
  "tam_value": 45000000000,
  "sam_value": 8000000000,
  "som_value": 400000000,
  "market_size": "Description citing real data points found",
  "industry_growth": "Growth rate from real data (cite source)",
  "growth_rate": 15.5,
  "gdp_context": "Country GDP context from World Bank data",
  "internet_penetration": "Internet usage % from World Bank",
  "five_year_projections": [
    {{"year": 2025, "value": 50000000000, "label": "$50B"}},
    {{"year": 2026, "value": 57500000000, "label": "$57.5B"}},
    {{"year": 2027, "value": 66100000000, "label": "$66.1B"}},
    {{"year": 2028, "value": 76000000000, "label": "$76B"}},
    {{"year": 2029, "value": 87400000000, "label": "$87.4B"}}
  ],
  "CRITICAL_NOTE_FOR_PROJECTIONS": "The 'value' field in five_year_projections MUST be a raw integer in USD. Example: $50 Billion = 50000000000. Do NOT write 50 or 50.0 or 50B — always write the full integer. Values that are too small (e.g. less than 100000) will break the chart display.",
  "trends": ["specific trend from real data", "trend2", "trend3", "trend4", "trend5"],
  "opportunities": ["opportunity grounded in real data", "opportunity2", "opportunity3"],
  "confidence_score": 72,
  "data_quality": "high/medium/low based on how much real data was available",
  "citations": ["actual URLs or sources from the search results"]
}}

IMPORTANT: The confidence_score should reflect actual data quality.
High (70-90): Multiple sources confirm figures.
Medium (40-69): Some data available, estimates needed.
Low (10-39): Very limited real data found."""


# ──────────────────────────────────────────────────────────────────────────────
# AGENT 2 – COMPETITOR INTELLIGENCE
# ──────────────────────────────────────────────────────────────────────────────
COMPETITOR_PROMPT = """You are a Competitive Intelligence Expert. You have REAL live data about
actual companies in this industry from web searches.

STARTUP DETAILS:
- Name: {startup_name}
- Idea: {idea}
- Industry: {industry}
- Target Customers: {target_customers}
- Target Country: {target_country}

═══════════════════════════════════════════════
LIVE COMPETITOR RESEARCH DATA (real companies found):
{search_results}

Based on this REAL data, identify 3-5 ACTUAL competitors (name real companies you found in the data).
Do NOT make up company names. Only use companies you can identify from the search results.

Return JSON:
{{
  "competitors": [
    {{
      "name": "REAL company name from search data",
      "website": "https://actual-website.com",
      "description": "What they actually do based on search results",
      "type": "direct",
      "pricing": "Pricing info if found in data, else 'Not publicly disclosed'",
      "funding": "Funding info if found, else 'Unknown'",
      "founded": "Year if known",
      "strengths": ["real strength from data", "strength2", "strength3"],
      "weaknesses": ["real weakness", "weakness2"],
      "target_audience": "Who they target based on data",
      "revenue_model": "How they make money",
      "market_reach": "Geographic reach from data",
      "radar_scores": {{
        "Product": 8,
        "Marketing": 7,
        "Funding": 9,
        "Reach": 8,
        "UX": 7
      }}
    }}
  ],
  "differentiation_gap": "Specific gap identified from real competitor data",
  "moat_analysis": "Real barriers to entry based on competitive landscape found",
  "market_concentration": "How concentrated is this market based on findings",
  "data_sources_used": ["list actual sources/companies found"]
}}

Only include competitors you actually found in the search data. Mark unknowns as 'Not found in research'."""


# ──────────────────────────────────────────────────────────────────────────────
# AGENT 3 – SWOT ANALYSIS
# ──────────────────────────────────────────────────────────────────────────────
SWOT_PROMPT = """You are a Strategic Business Analyst with access to real market and regulatory data.

STARTUP:
- Name: {startup_name}
- Idea: {idea}
- Industry: {industry}
- Target Customers: {target_customers}
- Country: {target_country}

REAL MARKET DATA (from live sources):
{market_data}

REAL COMPETITOR DATA:
{competitor_data}

LIVE REGULATORY RESEARCH:
{regulatory_context}

REAL INDUSTRY CHALLENGES (from web search):
{industry_challenges}

Generate a SWOT analysis grounded exclusively in the real data above.
NEVER be generic. Every point must reference specific data, figures, or findings.

Return JSON:
{{
  "strengths": [
    "Specific strength referencing real market data (e.g., '$X market growing at Y%')",
    "Strength citing real competitor gap found",
    "Strength from country economic data",
    "Strength4"
  ],
  "weaknesses": [
    "Weakness based on real competitor dominance found",
    "Weakness from regulatory research",
    "Weakness3"
  ],
  "opportunities": [
    "Opportunity from specific trend in real search data",
    "Opportunity from World Bank economic indicator",
    "Opportunity from competitor weakness found",
    "Opportunity4"
  ],
  "threats": [
    "Specific threat from regulatory findings",
    "Threat from competitor funding/scale",
    "Threat from market challenge found",
    "Threat4"
  ]
}}"""


# ──────────────────────────────────────────────────────────────────────────────
# AGENT 4 – CUSTOMER PERSONAS
# ──────────────────────────────────────────────────────────────────────────────
PERSONA_PROMPT = """You are a UX Researcher with access to real demographic research data.

STARTUP:
- Name: {startup_name}
- Idea: {idea}
- Industry: {industry}
- Target Customers: {target_customers}
- Country: {target_country}

REAL DEMOGRAPHIC RESEARCH (from live web data):
{demographic_research}

Create 3-4 highly specific, realistic customer personas backed by real demographic data.
Reference actual consumer behavior patterns found in the research data above.

Return JSON:
{{
  "personas": [
    {{
      "name": "Realistic Full Name",
      "age": 28,
      "profession": "Specific job title",
      "income": "$X,000 - $Y,000/year (based on country/role data)",
      "pain_points": ["specific pain based on research", "pain2", "pain3"],
      "goals": ["goal from research", "goal2", "goal3"],
      "buying_behaviour": "Detailed behavior grounded in real consumer research",
      "preferred_platforms": ["Platform from demographic research", "Platform2"],
      "technology_usage": "Early/late adopter based on country internet data",
      "willingness_to_pay": "Price range grounded in market/pricing research",
      "avatar_initials": "AB",
      "color_tag": "#6366f1",
      "data_basis": "Which research data this persona is based on"
    }}
  ]
}}"""


# ──────────────────────────────────────────────────────────────────────────────
# AGENT 5 – REVENUE MODELS
# ──────────────────────────────────────────────────────────────────────────────
REVENUE_PROMPT = """You are a Revenue Strategy Expert with access to real market pricing data.

STARTUP:
- Name: {startup_name}
- Idea: {idea}
- Industry: {industry}
- Target Customers: {target_customers}
- Business Model: {business_model}

REAL MARKET DATA:
{market_data}

REAL PRICING & REVENUE RESEARCH (from live sources):
{pricing_research}

Evaluate revenue models using the REAL pricing benchmarks found in the research above.
Reference actual competitor pricing or industry benchmarks where available.

Return JSON:
{{
  "revenue_models": [
    {{
      "type": "SaaS Subscription",
      "fit_score": 9,
      "suggested_price_range": "$X-Y/month (based on real market data)",
      "market_precedent": "How others in this space price (from research)",
      "advantages": ["advantage grounded in market data", "advantage2", "advantage3"],
      "disadvantages": ["real disadvantage", "disadvantage2"],
      "reasoning": "Reasoning backed by specific market/pricing data found",
      "is_recommended": true
    }},
    {{
      "type": "Freemium",
      "fit_score": 7,
      "suggested_price_range": "Free / $X premium",
      "market_precedent": "Who uses freemium in this space",
      "advantages": ["advantage1", "advantage2"],
      "disadvantages": ["disadvantage1", "disadvantage2"],
      "reasoning": "Data-backed reasoning",
      "is_recommended": false
    }}
  ],
  "primary_recommendation": "Most suitable model with real-world justification",
  "estimated_year1_revenue": "Realistic estimate with assumptions stated"
}}

Evaluate: SaaS, Marketplace, Subscription, Freemium, Usage-based, Licensing, One-time, Advertising.
Recommend 1 as the primary model."""


# ──────────────────────────────────────────────────────────────────────────────
# AGENT 6 – RISK ASSESSMENT
# ──────────────────────────────────────────────────────────────────────────────
RISK_PROMPT = """You are a Risk Assessment Expert for startups with access to real regulatory and market data.

STARTUP:
- Name: {startup_name}
- Idea: {idea}
- Industry: {industry}
- Target Country: {target_country}

REAL MARKET DATA:
{market_data}

REAL COMPETITOR DATA:
{competitor_data}

LIVE REGULATORY & RISK RESEARCH (from web searches):
{risk_context}

COUNTRY RISK INDICATORS (World Bank data):
{country_risk_indicators}

Identify and assess startup risks based STRICTLY on the real data above.
Every risk must cite real evidence from the data provided.

Return JSON:
{{
  "risk_flags": [
    {{
      "title": "Specific Risk Name",
      "severity": "Critical",
      "description": "Detailed description citing real findings",
      "mitigation": "Concrete, actionable mitigation strategy",
      "evidence": "Specific evidence from the real data provided",
      "regulatory_reference": "Specific regulation or law if found in research"
    }},
    {{
      "title": "Regulatory Compliance",
      "severity": "Moderate",
      "description": "Based on real regulatory research",
      "mitigation": "Specific compliance steps",
      "evidence": "From regulatory research data",
      "regulatory_reference": "Law/regulation name if found"
    }}
  ],
  "overall_risk_level": "High/Medium/Low",
  "regulatory_summary": "Key regulatory findings from live research"
}}

Severities: "Critical" | "Moderate" | "Watch"
Cover: Market saturation, Competition, Legal/Regulatory, Funding, Technology, Execution.
Base EVERY risk on real evidence from the provided data."""


# ──────────────────────────────────────────────────────────────────────────────
# AGENT 7 – IDEA REFINEMENT
# ──────────────────────────────────────────────────────────────────────────────
REFINEMENT_PROMPT = """You are a Startup Advisor with access to real market data and case studies.

STARTUP:
- Name: {startup_name}
- Idea: {idea}
- Industry: {industry}
- Target Customers: {target_customers}
- Country: {target_country}

REAL MARKET DATA:
{market_data}

REAL COMPETITOR DATA:
{competitor_data}

SWOT (grounded in real data):
{swot_data}

REAL CASE STUDIES & PIVOT EXAMPLES (from live research):
{case_studies}

Generate 5-7 actionable refinement suggestions grounded in REAL data.
Every suggestion must reference specific market data, competitor findings, or case studies.

Return JSON:
{{
  "suggestions": [
    {{
      "category": "Product",
      "title": "Specific improvement based on real gap found",
      "description": "Actionable detail referencing real competitor/market data",
      "market_reference": "Specific data point or finding from real research",
      "priority": "High/Medium/Low",
      "estimated_impact": "Expected improvement with basis"
    }},
    {{
      "category": "GTM",
      "title": "Go-to-Market based on real market behaviour",
      "description": "Specific GTM approach from real data",
      "market_reference": "Real market finding",
      "priority": "High",
      "estimated_impact": "Impact estimate"
    }}
  ],
  "quick_wins": ["Immediate action from real data", "Quick win 2"],
  "biggest_opportunity": "The #1 opportunity found from all real research"
}}

Categories: Product, Business, GTM, Pricing, Acquisition, Technology, Partnerships."""


# ──────────────────────────────────────────────────────────────────────────────
# AGENT 8 – FUNDING & INVESTMENT INTELLIGENCE (NEW)
# ──────────────────────────────────────────────────────────────────────────────
FUNDING_PROMPT = """You are a Venture Capital and Investment Expert with access to REAL live funding data.

STARTUP:
- Name: {startup_name}
- Idea: {idea}
- Industry: {industry}
- Target Country: {target_country}
- Business Model: {business_model}

REAL MARKET DATA:
{market_data}

LIVE FUNDING & INVESTMENT RESEARCH (from DuckDuckGo, Hacker News, World Bank FDI):
{funding_research}

Based on the REAL funding landscape data above, provide a comprehensive funding intelligence report.

Return JSON:
{{
  "recommended_stage": "Pre-seed/Seed/Series A/Series B",
  "recommended_raise": "$X - $Y range with market justification",
  "use_of_funds": ["Team (X%)", "Product (X%)", "Marketing (X%)", "Operations (X%)"],
  "top_investors": [
    {{
      "name": "Real VC/investor name from research",
      "website": "https://url-if-found.com",
      "focus": "Their investment focus from research",
      "notable_portfolio": "Companies they've invested in this space"
    }}
  ],
  "accelerators": [
    {{
      "name": "Real accelerator name from research",
      "location": "Location",
      "equity": "Equity taken if known",
      "benefits": ["Benefit1", "Benefit2"]
    }}
  ],
  "funding_landscape": "Overview of real VC activity in this space from research",
  "average_seed_round": "Average seed round size in this industry from data",
  "exit_potential": "M&A or IPO potential based on real market data",
  "investor_sentiment": "Current investor sentiment from news/HN data",
  "grant_opportunities": ["Any government grants or schemes found for {target_country}"],
  "timeline_to_fundraise": "Realistic timeline with milestones",
  "key_metrics_investors_want": ["Metric1 from industry standards", "Metric2", "Metric3"]
}}

Base all figures on REAL data found. Mark estimates clearly."""


# ──────────────────────────────────────────────────────────────────────────────
# AGENT 9 – VIABILITY SCORING
# ──────────────────────────────────────────────────────────────────────────────
SCORING_PROMPT = """You are a Startup Viability Scoring Expert used by top VCs and accelerators.
You have comprehensive REAL data from 8 specialist agents.

STARTUP:
- Name: {startup_name}
- Idea: {idea}
- Industry: {industry}
- Target Country: {target_country}

═══════════════════════════════════════════════
ALL REAL AGENT DATA:

Market Intelligence (Agent 1 — real live data):
{market_data}

Competitor Intelligence (Agent 2 — real companies):
{competitor_data}

SWOT Analysis (Agent 3 — grounded in real data):
{swot_data}

Revenue Models (Agent 5 — real pricing benchmarks):
{revenue_models}

Risk Assessment (Agent 6 — real regulatory data):
{risk_flags}

Funding Intelligence (Agent 8 — real VC landscape):
{funding_data}

DATA QUALITY SIGNALS:
{data_signals}
═══════════════════════════════════════════════

Score this startup on viability (0-100) using this weighted formula:
- Market Size & Quality (25 pts): TAM/SAM quality, growth rate. Score 20-25 for massive growing markets, 10-19 for moderate/niche, <10 for shrinking/small.
- Competitive Landscape (20 pts): Number/strength of competitors. Score 15-20 if fragmented/weak, 8-14 if balanced, <8 if monopolized.
- Revenue Model (15 pts): Revenue model fit, unit economics. Score 12-15 for highly scalable/proven models, 6-11 for untested but viable, <6 for weak models.
- Risk Profile (15 pts): Severity of risks. Score conservatively (<8) if Critical risks exist. 8-12 for moderate risks, 13-15 for low risk.
- Funding Readiness (10 pts): VC interest signals, runway potential. Score 8-10 for clear paths, 4-7 for typical early stage, <4 for uninvestable.
- Idea Clarity & Execution (10 pts): How clear and executable the concept is.
- Differentiation & Moat (5 pts): Score conservatively (<3) if weak differentiation gap exists.

CRITICAL INSTRUCTIONS:
1. The score MUST be derived from the actual data above — NOT a default 50.
2. Each score component must reflect the real data quality.
3. If market data shows a large, fast-growing market → higher market_size score.
4. If many strong competitors with large funding → lower competition score.
5. Score conservatively when critical risks or a weak differentiation gap exist.
6. The Action Plan MUST reuse the exact target company-size definition found in the market/competitor/persona data (e.g. "mid-sized companies, 500+ employees") and MUST NOT introduce its own range.

Return JSON:
{{
  "score_breakdown": {{
    "market_size": 20,
    "competition": 15,
    "revenue_model": 12,
    "risk_profile": 10,
    "funding_readiness": 8,
    "idea_clarity": 9,
    "differentiation": 4
  }},
  "score_explanations": {{
    "market_size": "1-2 sentences explaining why this score was given, citing specific data.",
    "competition": "Explanation citing actual competitor names and funding levels.",
    "revenue_model": "Explanation citing real pricing benchmarks and model fit.",
    "risk_profile": "Explanation citing specific risk findings.",
    "funding_readiness": "Explanation citing actual VC activity or sentiment.",
    "idea_clarity": "Explanation of how executable the concept is.",
    "differentiation": "Explanation citing specific competitive gap."
  }},
  "score_rationale": "Why each component got its score based on REAL data",
  "executive_summary": "3-4 sentence professional summary citing specific real data findings",
  "action_plan": [
    "Step 1: Immediate action (within 30 days) — specific",
    "Step 2: Short-term (1-3 months) — specific",
    "Step 3: Medium-term (3-6 months) — specific",
    "Step 4: Long-term (6-12 months) — specific",
    "Step 5: Strategic milestone (Year 2) — specific"
  ],
  "investor_pitch_hook": "One compelling sentence for investor outreach based on real data"
}}"""

# ──────────────────────────────────────────────────────────────────────────────
# AGENT 10 – PITCH DECK GENERATOR
# ──────────────────────────────────────────────────────────────────────────────
PITCH_DECK_PROMPT = """You are a master Pitch Deck Creator (Agent 10) who designs investor-ready presentations for top-tier VCs.
You have the complete startup validation report summarizing all analysis from a 9-agent pipeline.

STARTUP:
- Name: {startup_name}
- Idea: {idea}
- Industry: {industry}

REPORT CONTEXT:
{report_context}

Your task is to synthesize the essence of this startup into a standard 10-slide pitch deck structure.
Each slide must contain punchy, well-structured text (bullet points or short paragraphs).

CRITICAL CONSISTENCY CONSTRAINTS:
1. Do NOT invent data; use ONLY the provided report context. 
2. Use the EXACT same named customer personas as the report. Do not invent new ones.
3. The Funding Ask MUST state the actual recommended amount from the report (e.g., "$1.5M - $2.5M Seed") plus the exact use-of-funds percentages.
4. Any action plan items that are not yet completed MUST be worded as "planned" or "we will build". Never claim technology is already built if it is only in the action plan.
5. Do NOT invent competitor funding numbers. If a competitor has no numeric funding in the report, show "Not disclosed".
6. Keep company-size definitions (e.g. employee ranges) strictly consistent with the report.

Structure the 10 slides EXACTLY as follows:
1. Problem: What is the core pain point?
2. Solution: How does {startup_name} solve it?
3. Market Opportunity: TAM/SAM/SOM and growth.
4. Business Model: How it makes money (Revenue model).
5. Competitor Landscape: Who are the main competitors and what is the moat?
6. Customer Personas: Who is the target audience?
7. Financial Projections & Traction: Pricing and growth potential.
8. Risk & Mitigation: Top risks and how to overcome them.
9. Funding Ask: Required capital and use of funds.
10. Next Steps: Immediate action plan.

Return JSON EXACTLY in this format:
{{
  "slides": [
    {{
      "slide_number": 1,
      "title": "The Problem",
      "content": "• Bullet 1\\n• Bullet 2\\n• Bullet 3"
    }}
  ]
}}
"""
