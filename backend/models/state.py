from typing import TypedDict, Optional, List, Dict, Any, Annotated
import operator


class AgentState(TypedDict):
    # Input
    project_id: str
    user_id: str
    startup_name: str
    idea: str
    industry: str
    target_customers: str
    target_country: str
    business_model: Optional[str]
    current_stage: Optional[str]
    key_competitors: Optional[str]
    unique_differentiator: Optional[str]

    # Agent outputs (accumulated)
    market_data: Optional[Dict[str, Any]]
    competitor_data: Optional[Dict[str, Any]]
    swot_data: Optional[Dict[str, Any]]
    personas: Optional[List[Dict[str, Any]]]
    revenue_models: Optional[List[Dict[str, Any]]]
    risk_flags: Optional[List[Dict[str, Any]]]
    refinement_suggestions: Optional[List[Dict[str, Any]]]
    funding_data: Optional[Dict[str, Any]]        # Agent 8 – Funding Intelligence
    score_breakdown: Optional[Dict[str, Any]]
    score_explanations: Optional[Dict[str, str]]   # Per-dimension "why" explanations (Explainability Layer)
    overall_score: Optional[int]
    verdict: Optional[str]
    executive_summary: Optional[str]
    action_plan: Optional[List[str]]
    sources: Optional[List[str]]
    evidence: Optional[List[Dict[str, Any]]]
    claims: Optional[List[Dict[str, Any]]]
    financial_validation: Optional[Dict[str, Any]]
    pitch_deck: Optional[List[Dict[str, str]]]

    # Control flow
    messages: Annotated[List[str], operator.add]
    errors: Annotated[List[str], operator.add]
    completed_agents: Annotated[List[str], operator.add]
