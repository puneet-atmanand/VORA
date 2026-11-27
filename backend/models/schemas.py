from typing import Optional, List, Dict, Any
from pydantic import BaseModel, EmailStr, Field, field_validator
from datetime import datetime
import uuid


# =============================================
# AUTH SCHEMAS
# =============================================

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    name: str = Field(min_length=1, max_length=100)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=8)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]


class UserProfile(BaseModel):
    id: str
    email: str
    name: Optional[str]
    avatar_url: Optional[str]
    created_at: Optional[str]


# =============================================
# VALIDATION SCHEMAS
# =============================================

class StartupInput(BaseModel):
    startup_name: str = Field(min_length=1, max_length=100)
    idea: str = Field(min_length=20, max_length=2000)
    industry: str = Field(min_length=1, max_length=100)
    target_customers: str = Field(min_length=1, max_length=500)
    target_country: str = Field(min_length=1, max_length=100)
    business_model: Optional[str] = Field(default=None, max_length=500)
    
    # Advanced Options
    current_stage: Optional[str] = Field(default=None, max_length=100)
    key_competitors: Optional[str] = Field(default=None, max_length=500)
    unique_differentiator: Optional[str] = Field(default=None, max_length=1000)

    @field_validator("target_country")
    @classmethod
    def validate_target_country(cls, v: str) -> str:
        from utils.country_resolver import resolve_country
        res = resolve_country(v)
        if not res.is_valid:
            raise ValueError(res.error or f"Invalid target country: '{v}'.")
        return res.standard_name


class ValidationResponse(BaseModel):
    project_id: str
    status: str
    message: str


# =============================================
# AGENT PROGRESS SCHEMA (streamed via WS)
# =============================================

class AgentProgressEvent(BaseModel):
    project_id: str
    agent: str
    status: str          # 'running' | 'completed' | 'failed'
    message: Optional[str] = None
    data: Optional[Dict[str, Any]] = None
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())


# =============================================
# MARKET DATA SCHEMA
# =============================================

class MarketData(BaseModel):
    tam: Optional[str] = None          # e.g., "$45B"
    sam: Optional[str] = None
    som: Optional[str] = None
    tam_value: Optional[float] = None  # numeric for charts
    sam_value: Optional[float] = None
    som_value: Optional[float] = None
    market_size: Optional[str] = None
    industry_growth: Optional[str] = None
    growth_rate: Optional[float] = None
    gdp_context: Optional[str] = None
    internet_penetration: Optional[str] = None
    five_year_projections: Optional[List[Dict]] = None
    trends: Optional[List[str]] = None
    opportunities: Optional[List[str]] = None
    confidence_score: Optional[int] = None
    data_quality: Optional[str] = None
    citations: Optional[List[str]] = None


# =============================================
# COMPETITOR SCHEMA
# =============================================

class Competitor(BaseModel):
    name: str
    website: Optional[str] = None
    description: Optional[str] = None
    type: str = "direct"  # 'direct' | 'indirect'
    pricing: Optional[str] = None
    funding: Optional[str] = None
    strengths: List[str] = []
    weaknesses: List[str] = []
    target_audience: Optional[str] = None
    revenue_model: Optional[str] = None
    market_reach: Optional[str] = None
    radar_scores: Optional[Dict[str, int]] = None


class CompetitorData(BaseModel):
    competitors: List[Competitor] = []
    differentiation_gap: Optional[str] = None
    moat_analysis: Optional[str] = None


# =============================================
# SWOT SCHEMA
# =============================================

class SWOTData(BaseModel):
    strengths: List[str] = []
    weaknesses: List[str] = []
    opportunities: List[str] = []
    threats: List[str] = []


# =============================================
# PERSONA SCHEMA
# =============================================

class Persona(BaseModel):
    name: str = "Unknown"
    age: Optional[int] = None
    profession: Optional[str] = None
    income: Optional[str] = None
    pain_points: List[str] = []
    goals: List[str] = []
    buying_behaviour: Optional[str] = None
    preferred_platforms: List[str] = []
    technology_usage: Optional[str] = None
    willingness_to_pay: Optional[str] = None
    avatar_initials: str = "??"
    color_tag: str = "#7c3aed"  # hex color


# =============================================
# REVENUE MODEL SCHEMA
# =============================================

class RevenueModel(BaseModel):
    type: str = "Unknown"      # 'SaaS' | 'Subscription' | etc.
    fit_score: int = 5         # 1-10
    advantages: List[str] = []
    disadvantages: List[str] = []
    reasoning: Optional[str] = None
    is_recommended: bool = False


# =============================================
# RISK FLAG SCHEMA
# =============================================

class RiskFlag(BaseModel):
    title: Optional[str] = "Unknown Risk"
    severity: Optional[str] = "Moderate"  # 'Critical' | 'Moderate' | 'Watch'
    description: Optional[str] = None
    mitigation: Optional[str] = None
    evidence: Optional[str] = None


# =============================================
# REFINEMENT SCHEMA
# =============================================

class RefinementSuggestion(BaseModel):
    category: Optional[str] = "General"  # 'Product' | 'Business' | 'GTM' | 'Pricing' | 'Acquisition'
    title: Optional[str] = None
    description: Optional[str] = None
    market_reference: Optional[str] = None


# =============================================
# SCORE BREAKDOWN SCHEMA
# =============================================

class ScoreBreakdown(BaseModel):
    market_size: Optional[int] = 0        # 0-25
    competition: Optional[int] = 0        # 0-20
    revenue_model: Optional[int] = 0      # 0-15
    risk_profile: Optional[int] = 0       # 0-15
    funding_readiness: Optional[int] = 0  # 0-10
    idea_clarity: Optional[int] = 0       # 0-10
    differentiation: Optional[int] = 0   # 0-5
    # Legacy fields for backwards compat
    timing: Optional[int] = 0


# =============================================
# FUNDING DATA SCHEMA (Agent 8)
# =============================================

class FundingInvestorItem(BaseModel):
    name: Optional[str] = None
    website: Optional[str] = None
    focus: Optional[str] = None
    notable_portfolio: Optional[str] = None


class FundingData(BaseModel):
    recommended_stage: Optional[str] = None
    recommended_raise: Optional[str] = None
    use_of_funds: Optional[List[str]] = []
    top_investors: Optional[List[Dict[str, Any]]] = []
    accelerators: Optional[List[Dict[str, Any]]] = []
    funding_landscape: Optional[str] = None
    average_seed_round: Optional[str] = None
    exit_potential: Optional[str] = None
    investor_sentiment: Optional[str] = None
    grant_opportunities: Optional[List[str]] = []
    timeline_to_fundraise: Optional[str] = None
    key_metrics_investors_want: Optional[List[str]] = []


# =============================================
# EVIDENCE & CLAIM VERIFICATION SCHEMAS
# =============================================

class EvidenceItem(BaseModel):
    evidence_id: str
    url: Optional[str] = None
    title: Optional[str] = None
    excerpt: Optional[str] = None
    snippet: Optional[str] = None
    publisher: Optional[str] = None
    publication_date: Optional[str] = None
    retrieval_timestamp: Optional[str] = None
    source_type: str = "search_result"
    target_country: Optional[str] = None
    raw_metadata: Optional[Dict[str, Any]] = None


class FactualClaim(BaseModel):
    claim_id: str
    claim_text: str
    category: str = "market_size"
    numeric_value: Optional[float] = None
    unit: Optional[str] = None
    currency: Optional[str] = None
    geography: Optional[str] = None
    relevant_date: Optional[str] = None
    evidence_ids: List[str] = []
    verification_status: str = "unverified"  # verified | partially_verified | contradicted | unverified | assumption
    explanation: str = ""
    is_assumption: bool = False
    mathematically_valid: Optional[bool] = None


class MarketFinancialValidation(BaseModel):
    is_valid: bool = True
    status: str = "valid"  # valid | invalid | inconsistent | unable_to_validate
    tam_sam_som_valid: Optional[bool] = None
    projections_valid: Optional[bool] = None
    mathematically_valid: bool = True
    factually_verified: bool = False
    flags: List[str] = []
    warnings: List[str] = []
    original_values: Dict[str, Any] = {}
    computed_metrics: Dict[str, Any] = {}


# =============================================
# FULL REPORT SCHEMA
# =============================================

class ReportData(BaseModel):
    id: Optional[str] = None
    project_id: str
    startup_name: str
    industry: str
    target_country: str
    overall_score: int
    verdict: str
    executive_summary: str
    market_data: Optional[MarketData] = None
    competitor_data: Optional[CompetitorData] = None
    swot_data: Optional[SWOTData] = None
    personas: List[Persona] = []
    revenue_models: List[RevenueModel] = []
    risk_flags: List[RiskFlag] = []
    refinement_suggestions: List[RefinementSuggestion] = []
    funding_data: Optional[Dict[str, Any]] = None   # Agent 8 output
    score_breakdown: Optional[ScoreBreakdown] = None
    score_explanations: Optional[Dict[str, str]] = None  # Explainability Layer
    action_plan: List[str] = []
    sources: List[str] = []
    evidence: Optional[List[EvidenceItem]] = []
    claims: Optional[List[FactualClaim]] = []
    financial_validation: Optional[MarketFinancialValidation] = None
    pitch_deck_data: Optional[List[Dict[str, Any]]] = None
    created_at: Optional[str] = None
    is_starred: bool = False


class ReportListItem(BaseModel):
    id: str
    project_id: str
    startup_name: str
    industry: str
    overall_score: int
    verdict: str
    created_at: str
    is_starred: bool = False


# =============================================
# SHARE LINK SCHEMA
# =============================================

class ShareLinkResponse(BaseModel):
    slug: str
    share_url: str
    expires_at: Optional[str] = None
