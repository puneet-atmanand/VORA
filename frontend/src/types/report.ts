// =============================================
// Report TypeScript Types
// =============================================

export interface MarketData {
    tam?: string;
    sam?: string;
    som?: string;
    tam_value?: number;
    sam_value?: number;
    som_value?: number;
    market_size?: string;
    industry_growth?: string;
    growth_rate?: number;
    five_year_projections?: { year: number; value: number; label: string }[];
    trends?: string[];
    opportunities?: string[];
    confidence_score?: number;
    citations?: string[];
}

export interface Competitor {
    name: string;
    website?: string;
    description?: string;
    type: "direct" | "indirect";
    pricing?: string;
    funding?: string;
    strengths: string[];
    weaknesses: string[];
    target_audience?: string;
    revenue_model?: string;
    market_reach?: string;
    radar_scores?: Record<string, number>;
}

export interface CompetitorData {
    competitors: Competitor[];
    differentiation_gap?: string;
    moat_analysis?: string;
}

export interface SWOTData {
    strengths: string[];
    weaknesses: string[];
    opportunities: string[];
    threats: string[];
}

export interface Persona {
    name: string;
    age: number;
    profession: string;
    income: string;
    pain_points: string[];
    goals: string[];
    buying_behaviour: string;
    preferred_platforms: string[];
    technology_usage: string;
    willingness_to_pay: string;
    avatar_initials: string;
    color_tag: string;
}

export interface RevenueModel {
    type: string;
    fit_score: number;
    advantages: string[];
    disadvantages: string[];
    reasoning: string;
    is_recommended: boolean;
}

export interface RiskFlag {
    title: string;
    severity: "Critical" | "Moderate" | "Watch";
    description: string;
    mitigation: string;
    evidence?: string;
}

export interface RefinementSuggestion {
    category: "Product" | "Business" | "GTM" | "Pricing" | "Acquisition";
    title: string;
    description: string;
    market_reference?: string;
}

export interface ScoreBreakdown {
    market_size: number;
    competition: number;
    revenue_model: number;
    idea_clarity: number;
    timing: number;
    differentiation: number;
    risk_profile?: number;
    funding_readiness?: number;
}

export interface ScoreExplanations {
    market_size?: string;
    competition?: string;
    revenue_model?: string;
    risk_profile?: string;
    funding_readiness?: string;
    idea_clarity?: string;
    differentiation?: string;
}

export interface FundingData {
    estimated_capital_required: string;
    funding_readiness_assessment: string;
    potential_investors: string[];
}

export interface ReportData {
    id?: string;
    project_id: string;
    startup_name: string;
    industry: string;
    target_country: string;
    overall_score: number;
    verdict: "Weak" | "Potential" | "Strong" | "Exceptional";
    executive_summary: string;
    market_data?: MarketData;
    competitor_data?: CompetitorData;
    swot_data?: SWOTData;
    personas: Persona[];
    revenue_models: RevenueModel[];
    risk_flags: RiskFlag[];
    refinement_suggestions: RefinementSuggestion[];
    score_breakdown?: ScoreBreakdown;
    score_explanations?: ScoreExplanations;
    funding_data?: FundingData;
    action_plan: string[];
    sources: string[];
    pitch_deck_data?: any[];
    financial_validation?: any;
    claims?: any[];
    evidence?: any[];
    created_at?: string;
    is_starred?: boolean;
}

export interface ReportListItem {
    id: string;
    project_id: string;
    startup_name: string;
    industry: string;
    overall_score: number;
    verdict: string;
    created_at: string;
    is_starred?: boolean;
}

export interface VersionHistoryItem {
    id: string;
    startup_name: string;
    overall_score: number;
    verdict: string;
    created_at: string;
    version: number;
}

// Agent event from WebSocket
export interface AgentEvent {
    type: "agent_progress" | "connected" | "pong";
    project_id?: string;
    agent?: string;
    status?: "running" | "completed" | "failed" | "pending";
    message?: string;
    data?: Record<string, unknown>;
    timestamp?: string;
}

export type Verdict = "Weak" | "Potential" | "Strong" | "Exceptional";

export const VERDICT_COLORS: Record<Verdict, string> = {
    Exceptional: "#10b981",
    Strong: "#3b82f6",
    Potential: "#f59e0b",
    Weak: "#ef4444",
};

export const VERDICT_BG: Record<Verdict, string> = {
    Exceptional: "bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-500/10 dark:text-emerald-400 dark:border-emerald-500/20",
    Strong:      "bg-blue-50 text-blue-700 border-blue-200 dark:bg-blue-500/10 dark:text-blue-400 dark:border-blue-500/20",
    Potential:   "bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-500/10 dark:text-amber-400 dark:border-amber-500/20",
    Weak:        "bg-red-50 text-red-700 border-red-200 dark:bg-red-500/10 dark:text-red-400 dark:border-red-500/20",
};

export const SEVERITY_COLORS: Record<string, string> = {
    Critical: "bg-red-50 text-red-700 border-red-200 dark:bg-red-500/10 dark:text-red-400 dark:border-red-500/20",
    Moderate: "bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-500/10 dark:text-amber-400 dark:border-amber-500/20",
    Watch:    "bg-blue-50 text-blue-700 border-blue-200 dark:bg-blue-500/10 dark:text-blue-400 dark:border-blue-500/20",
};
