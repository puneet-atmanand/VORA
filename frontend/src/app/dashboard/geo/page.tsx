"use client";

import { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
    Globe, Map, Target, AlertCircle, CheckCircle2, Loader2,
    ShieldAlert, TrendingUp, Zap, Building2, Users, Lightbulb,
    ArrowRight, RotateCcw, ChevronDown, ChevronUp
} from "lucide-react";
import { reportsApi, geoApi } from "@/lib/api";
import { CustomSelect } from "@/components/ui/custom-select";

// ─── Types ────────────────────────────────────────────────────────────────────
type CountryResult = {
    country: string;
    geo_score: number;
    geo_verdict: string;
    market_data: any;
    risk_flags: any[];
    competitor_data?: any;
    market_entry_strategy: string;
    regulatory_summary: string;
    cultural_fit: string;
    competitive_intensity: string;
    growth_potential: string;
    quick_wins: string[];
    key_risks_summary: string[];
};

// ─── Constants ────────────────────────────────────────────────────────────────
const ALL_COUNTRIES = [
    "USA", "UK", "Canada", "Australia", "Singapore", "Japan",
    "Germany", "France", "Brazil", "Mexico", "India", "Nigeria",
    "UAE", "South Korea", "Indonesia", "South Africa", "Israel",
    "Netherlands", "Sweden", "Kenya",
];

const VERDICT_CONFIG: Record<string, { color: string; bg: string; border: string; dot: string }> = {
    "Excellent Fit": { color: "text-emerald-600 dark:text-emerald-400", bg: "bg-emerald-500/10", border: "border-emerald-500/20", dot: "bg-emerald-500 dark:bg-emerald-400" },
    "Good Fit": { color: "text-teal-600 dark:text-teal-400", bg: "bg-teal-500/10", border: "border-teal-500/20", dot: "bg-teal-500 dark:bg-teal-400" },
    "Moderate Fit": { color: "text-amber-600 dark:text-yellow-400", bg: "bg-yellow-500/10", border: "border-yellow-500/20", dot: "bg-amber-500 dark:bg-yellow-400" },
    "Difficult Market": { color: "text-red-600 dark:text-red-400", bg: "bg-red-500/10", border: "border-red-500/20", dot: "bg-red-500 dark:bg-red-400" },
};

const INTENSITY_CONFIG: Record<string, { color: string; bg: string }> = {
    "Low": { color: "text-emerald-600 dark:text-emerald-400", bg: "bg-emerald-500/15" },
    "Medium": { color: "text-amber-600 dark:text-yellow-400", bg: "bg-yellow-500/15" },
    "High": { color: "text-red-600 dark:text-red-400", bg: "bg-red-500/15" },
};

function getVerdict(v: string, score?: number) {
    if (VERDICT_CONFIG[v]) return VERDICT_CONFIG[v];
    // derive from score if verdict string is missing
    if (score !== undefined) {
        if (score >= 8) return VERDICT_CONFIG["Excellent Fit"];
        if (score >= 6) return VERDICT_CONFIG["Good Fit"];
        if (score >= 4) return VERDICT_CONFIG["Moderate Fit"];
        return VERDICT_CONFIG["Difficult Market"];
    }
    return VERDICT_CONFIG["Moderate Fit"];
}

function deriveVerdict(v: string, score: number): string {
    if (v && VERDICT_CONFIG[v]) return v;
    if (score >= 8) return "Excellent Fit";
    if (score >= 6) return "Good Fit";
    if (score >= 4) return "Moderate Fit";
    return "Difficult Market";
}

function getIntensityKey(s: string): string {
    if (!s) return "Medium";
    const upper = s.toUpperCase();
    if (upper.startsWith("LOW")) return "Low";
    if (upper.startsWith("HIGH")) return "High";
    return "Medium";
}

// ─── Country Card ─────────────────────────────────────────────────────────────
function CountryCard({ r, rank }: { r: CountryResult; rank: number }) {
    const [expanded, setExpanded] = useState(false);
    const verdict = deriveVerdict(r.geo_verdict, r.geo_score);
    const cfg = getVerdict(verdict, r.geo_score);
    const wb = r.market_data?._world_bank_raw || {};
    const pop = wb.population?.value ? (wb.population.value / 1_000_000).toFixed(1) + "M" : null;
    const gdp = wb.gdp?.value ? "$" + (wb.gdp.value / 1e9).toFixed(1) + "B" : null;
    const internet = wb.internet_users?.value ? parseFloat(wb.internet_users.value).toFixed(1) + "%" : null;
    const intKey = getIntensityKey(r.competitive_intensity ?? "");
    const intCfg = INTENSITY_CONFIG[intKey];

    // Split "High — because XYZ" or "High: because XYZ"
    const rawIntensity = r.competitive_intensity ?? "";
    const intensityParts = rawIntensity.split(/[—\-–:]/);
    const intensityLabel = intensityParts[0]?.trim() || intKey;
    const intensityNote = intensityParts.slice(1).join(" ").trim();

    // TAM from either market_data.tam or market_data direct
    const tamDisplay = r.market_data?.tam || r.market_data?.market_size || "";
    const growthDisplay = r.market_data?.growth_rate || "";

    return (
        <motion.div
            initial={{ opacity: 0, y: 24 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4, delay: rank * 0.07 }}
            className="w-full rounded-2xl border border-[color:var(--color-border)] bg-[color:var(--color-surface)] overflow-hidden shadow-sm hover:shadow-md transition-all duration-300"
        >
            {/* ── Header ── */}
            <div className={`p-5 border-b border-[color:var(--color-border)]  ${cfg.bg} flex items-start justify-between gap-4`}>
                <div className="flex items-center gap-3">
                    {/* rank badge */}
                    <div className="w-8 h-8 rounded-full bg-[color:var(--color-canvas)] border border-[color:var(--color-border)] flex items-center justify-center text-xs font-bold text-[color:var(--color-text-secondary)] shrink-0">
                        #{rank + 1}
                    </div>
                    <div>
                        <h3 className="text-2xl font-bold text-[color:var(--color-text-primary)] leading-none">{r.country}</h3>
                        <div className={`mt-1.5 flex items-center gap-1.5 text-xs font-bold  ${cfg.color}`}>
                            <span className={`w-1.5 h-1.5 rounded-full ${cfg.dot} shrink-0`} />
                            {verdict}
                        </div>
                    </div>
                </div>

                {/* Score ring */}
                <div className="flex flex-col items-center shrink-0">
                    <div className={`w-14 h-14 rounded-full border-2 ${cfg.border} ${cfg.bg} flex flex-col items-center justify-center`}>
                        <span className={`text-lg font-bold ${cfg.color} leading-none`}>{r.geo_score}</span>
                        <span className="text-[9px] text-[color:var(--color-text-secondary)] font-bold">/10</span>
                    </div>
                    <span className="text-[9px] text-[color:var(--color-text-secondary)] mt-1 uppercase font-bold tracking-widest">Geo Score</span>
                </div>
            </div>

            {/* ── World Bank stats row ── */}
            {(pop || gdp || internet) && (
                <div className="grid grid-cols-3 divide-x divide-[color:var(--color-border)] border-b border-[color:var(--color-border)] bg-[color:var(--color-canvas)]">
                    {[
                        { label: "Population", val: pop },
                        { label: "GDP", val: gdp },
                        { label: "Internet", val: internet },
                    ].map((s) => s.val && (
                        <div key={s.label} className="py-3 text-center">
                            <div className="text-[9px] text-[color:var(--color-text-secondary)] uppercase font-bold mb-0.5">{s.label}</div>
                            <div className="text-sm font-mono font-bold text-teal-400">{s.val}</div>
                        </div>
                    ))}
                </div>
            )}

            {/* ── Core content ── */}
            <div className="p-5 space-y-4">

                {/* Growth Potential */}
                {r.growth_potential && (
                    <div className="space-y-1.5">
                        <div className="flex items-center gap-1.5 text-[10px] text-[color:var(--color-text-secondary)] uppercase font-bold tracking-widest">
                            <TrendingUp className="w-3 h-3 text-teal-400" />
                            Market Opportunity
                        </div>
                        <p className="text-sm text-[color:var(--color-text-primary)] leading-relaxed">{r.growth_potential}</p>
                    </div>
                )}

                {/* TAM + Growth Rate */}
                <div className="grid grid-cols-1 gap-2">
                    {tamDisplay && (
                        <div className="bg-[color:var(--color-canvas)] rounded-xl px-4 py-3 border border-[color:var(--color-border)]">
                            <span className="text-[9px] text-[color:var(--color-text-secondary)] uppercase font-bold tracking-wider block mb-0.5">Total Addressable Market (TAM)</span>
                            <p className="text-sm font-medium text-[color:var(--color-text-primary)]">{tamDisplay}</p>
                        </div>
                    )}
                    {growthDisplay && (
                        <div className="bg-[color:var(--color-canvas)] rounded-xl px-4 py-3 border border-[color:var(--color-border)]">
                            <span className="text-[9px] text-[color:var(--color-text-secondary)] uppercase font-bold tracking-wider block mb-0.5">Growth Rate</span>
                            <p className="text-sm font-medium text-emerald-600 dark:text-emerald-400">{growthDisplay}</p>
                        </div>
                    )}
                </div>

                {/* Market Entry Strategy */}
                {r.market_entry_strategy && (
                    <div className="space-y-1.5">
                        <div className="flex items-center gap-1.5 text-[10px] text-[color:var(--color-text-secondary)] uppercase font-bold tracking-widest">
                            <Target className="w-3 h-3 text-blue-400" />
                            Market Entry Strategy
                        </div>
                        <p className="text-sm text-[color:var(--color-text-primary)] leading-relaxed">{r.market_entry_strategy}</p>
                    </div>
                )}

                {/* Competitive Intensity + Cultural Fit side by side */}
                <div className="grid grid-cols-2 gap-3">
                    {r.competitive_intensity && (
                        <div className={`rounded-xl p-3 border border-[color:var(--color-border)]  ${intCfg.bg} space-y-1`}>
                            <div className="text-[9px] text-[color:var(--color-text-secondary)] uppercase font-bold tracking-widest flex items-center gap-1">
                                <Building2 className="w-3 h-3" />Competition
                            </div>
                            <div className={`text-sm font-bold ${intCfg.color}`}>{intensityLabel}</div>
                            {intensityNote && <p className="text-[11px] text-[color:var(--color-text-secondary)] leading-snug">{intensityNote}</p>}
                        </div>
                    )}
                    {r.cultural_fit && (
                        <div className="rounded-xl p-3 border border-[color:var(--color-border)]  bg-purple-500/5 space-y-1">
                            <div className="text-[9px] text-[color:var(--color-text-secondary)] uppercase font-bold tracking-widest flex items-center gap-1">
                                <Users className="w-3 h-3 text-purple-400" />Cultural Fit
                            </div>
                            <p className="text-[11px] text-[color:var(--color-text-secondary)] leading-snug">{r.cultural_fit}</p>
                        </div>
                    )}
                </div>

                {/* Quick Wins */}
                {r.quick_wins && r.quick_wins.length > 0 && (
                    <div className="space-y-1.5">
                        <div className="flex items-center gap-1.5 text-[10px] text-[color:var(--color-text-secondary)] uppercase font-bold tracking-widest">
                            <Zap className="w-3 h-3 text-yellow-400" />
                            First 90-Day Quick Wins
                        </div>
                        <ul className="space-y-1.5">
                            {r.quick_wins.map((win, i) => (
                                <li key={i} className="flex items-start gap-2 text-sm text-[color:var(--color-text-primary)]">
                                    <ArrowRight className="w-3.5 h-3.5 text-yellow-400 mt-0.5 shrink-0" />
                                    {win}
                                </li>
                            ))}
                        </ul>
                    </div>
                )}

                {/* Expand / Collapse toggle */}
                <button
                    onClick={() => setExpanded(e => !e)}
                    className="w-full mt-1 flex items-center justify-center gap-1.5 text-xs text-[color:var(--color-text-secondary)] hover:text-[color:var(--color-text-primary)] transition-colors py-1.5 rounded-lg hover:bg-[color:var(--color-canvas)]"
                >
                    {expanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                    {expanded ? "Show less" : "Show regulatory & full risk details"}
                </button>

                <AnimatePresence>
                    {expanded && (
                        <motion.div
                            initial={{ opacity: 0, height: 0 }}
                            animate={{ opacity: 1, height: "auto" }}
                            exit={{ opacity: 0, height: 0 }}
                            className="space-y-4 overflow-hidden pt-1"
                        >
                            {/* Regulatory Summary */}
                            <div className="space-y-1.5">
                                <div className="flex items-center gap-1.5 text-[10px] text-[color:var(--color-text-secondary)] uppercase font-bold tracking-widest">
                                    <ShieldAlert className="w-3 h-3 text-orange-400" />
                                    Regulatory Landscape
                                </div>
                                {r.regulatory_summary ? (
                                    <p className="text-sm text-[color:var(--color-text-primary)] leading-relaxed">{r.regulatory_summary}</p>
                                ) : (
                                    <p className="text-sm text-[color:var(--color-text-secondary)] italic">Regulatory data not available for this country.</p>
                                )}
                            </div>

                            {/* Key Risks summary */}
                            <div className="space-y-1.5">
                                <div className="flex items-center gap-1.5 text-[10px] text-[color:var(--color-text-secondary)] uppercase font-bold tracking-widest">
                                    <AlertCircle className="w-3 h-3 text-red-400" />
                                    Key Risks
                                </div>
                                {r.key_risks_summary && r.key_risks_summary.length > 0 ? (
                                    <ul className="space-y-2">
                                        {r.key_risks_summary.map((risk, i) => (
                                            <li key={i} className="flex items-start gap-2 bg-red-500/5 border border-red-500/10 rounded-lg px-3 py-2 text-sm text-[color:var(--color-text-primary)]">
                                                <span className="w-1.5 h-1.5 rounded-full bg-red-500 shrink-0 mt-1.5" />
                                                {risk}
                                            </li>
                                        ))}
                                    </ul>
                                ) : (
                                    <p className="text-sm text-[color:var(--color-text-secondary)] italic">No key risks identified.</p>
                                )}
                            </div>

                            {/* Full risk flags */}
                            <div className="space-y-1.5">
                                <div className="flex items-center gap-1.5 text-[10px] text-[color:var(--color-text-secondary)] uppercase font-bold tracking-widest">
                                    <ShieldAlert className="w-3 h-3 text-yellow-400" />
                                    Detailed Risk Flags {r.risk_flags?.length > 0 && `(${r.risk_flags.length})`}
                                </div>
                                {r.risk_flags && r.risk_flags.length > 0 ? (
                                    <ul className="space-y-2">
                                        {r.risk_flags.map((risk: any, i: number) => (
                                            <li key={i} className="flex items-start gap-3 bg-[color:var(--color-canvas)] border border-[color:var(--color-border)] rounded-lg px-3 py-2.5">
                                                <span className={`w-2 h-2 rounded-full shrink-0 mt-1.5 ${(risk.severity ?? "").toLowerCase() === "high" ? "bg-red-500" :
                                                    (risk.severity ?? "").toLowerCase() === "medium" ? "bg-yellow-500" : "bg-gray-500"
                                                    }`} />
                                                <div>
                                                    <span className="text-[10px] font-bold uppercase tracking-wide text-[color:var(--color-text-secondary)]">{risk.severity || "Note"}: </span>
                                                    <span className="text-sm text-[color:var(--color-text-primary)]">{risk.description}</span>
                                                </div>
                                            </li>
                                        ))}
                                    </ul>
                                ) : (
                                    <p className="text-sm text-[color:var(--color-text-secondary)] italic">No detailed risk flags found.</p>
                                )}
                            </div>

                            {/* Local Competitors */}
                            <div className="space-y-1.5">
                                <div className="flex items-center justify-between">
                                    <div className="flex items-center gap-1.5 text-[10px] text-[color:var(--color-text-secondary)] uppercase font-bold tracking-widest">
                                        <Building2 className="w-3 h-3 text-pink-400" />
                                        Local Competitors
                                    </div>
                                    {r.competitor_data?.competitors?.length > 0 && (
                                        <span className="text-xs bg-pink-500/10 text-pink-400 px-2 py-0.5 rounded-full font-bold">
                                            {r.competitor_data.competitors.length} found
                                        </span>
                                    )}
                                </div>
                                {r.competitor_data?.competitors?.length > 0 ? (
                                    <>
                                        <ul className="space-y-1.5">
                                            {r.competitor_data.competitors.slice(0, 4).map((comp: any, i: number) => (
                                                <li key={i} className="flex items-start gap-2 text-sm text-[color:var(--color-text-primary)] bg-[color:var(--color-canvas)] border border-[color:var(--color-border)] rounded-lg px-3 py-2">
                                                    <span className="text-pink-500 mt-0.5 shrink-0">•</span>
                                                    <span><strong className="text-[color:var(--color-text-primary)]">{comp.name}</strong>
                                                        {comp.type && <span className="text-[color:var(--color-text-secondary)] text-xs"> — {comp.type}</span>}
                                                    </span>
                                                </li>
                                            ))}
                                        </ul>
                                        {r.competitor_data.differentiation_gap && (
                                            <p className="text-xs text-[color:var(--color-text-secondary)] mt-2 border-t border-[color:var(--color-border)] /50 pt-2">
                                                <span className="font-semibold text-[color:var(--color-text-secondary)]">Differentiation gap:</span> {r.competitor_data.differentiation_gap}
                                            </p>
                                        )}
                                    </>
                                ) : (
                                    <p className="text-sm text-[color:var(--color-text-secondary)] italic">No local competitors identified.</p>
                                )}
                            </div>
                        </motion.div>
                    )}
                </AnimatePresence>
            </div>
        </motion.div>
    );
}

// ─── Main Page ─────────────────────────────────────────────────────────────────
export default function GeoExpansionPage() {
    const [reports, setReports] = useState<any[]>([]);
    const [selectedProject, setSelectedProject] = useState<string>("");
    const [selectedCountries, setSelectedCountries] = useState<string[]>([]);
    const [loading, setLoading] = useState(false);
    const [results, setResults] = useState<CountryResult[]>([]);
    const [error, setError] = useState<string | null>(null);
    const [success, setSuccess] = useState<string | null>(null);

    // Live monitoring log
    const [liveLogs, setLiveLogs] = useState<{ country: string; agent: string; msg: string }[]>([]);

    useEffect(() => {
        reportsApi.list().then(res => setReports(res.data || [])).catch(() => { });
    }, []);

    const toggleCountry = (c: string) => {
        setError(null);
        setSuccess(null);
        if (selectedCountries.includes(c)) {
            setSelectedCountries(prev => prev.filter(x => x !== c));
        } else {
            if (selectedCountries.length >= 5) {
                setError("You can select up to 5 countries at a time.");
                return;
            }
            setSelectedCountries(prev => [...prev, c]);
        }
    };

    const handleRunAnalysis = async () => {
        if (!selectedProject || selectedCountries.length === 0) return;
        setLoading(true);
        setResults([]);
        setError(null);
        setSuccess(null);
        setLiveLogs([]);

        const agents = ["World Bank API", "Gemini Market Expert", "Regulatory Analyst", "Geo Strategist"];
        const msgs = [
            "Fetching World Bank economic indicators...",
            "Analyzing market TAM and growth rates...",
            "Evaluating regulatory & compliance landscape...",
            "Assessing competitive intensity...",
            "Generating market entry strategy...",
            "Computing geo-fit score...",
            "Identifying cultural fit factors...",
            "Mapping 90-day quick wins...",
        ];

        const simInterval = setInterval(() => {
            const c = selectedCountries[Math.floor(Math.random() * selectedCountries.length)];
            const a = agents[Math.floor(Math.random() * agents.length)];
            const m = msgs[Math.floor(Math.random() * msgs.length)];
            setLiveLogs(prev => [...prev, { country: c, agent: a, msg: m }].slice(-7));
        }, 900);

        try {
            const res = await geoApi.expand({ project_id: selectedProject, target_countries: selectedCountries });
            setResults(res.data.results);
            setSuccess(`✅ Analysis complete for ${selectedCountries.length} ${selectedCountries.length === 1 ? "market" : "markets"}.`);
        } catch (err: any) {
            setError(err.response?.data?.detail || "Analysis failed. Check your API keys or rate limits.");
        } finally {
            clearInterval(simInterval);
            setLoading(false);
        }
    };

    const handleReset = () => {
        setResults([]);
        setError(null);
        setSuccess(null);
        setSelectedCountries([]);
    };

    return (
        <div className="p-8 max-w-7xl mx-auto space-y-8 pb-24">

            {/* ── Header ── */}
            <div>
                <h1 className="text-2xl font-semibold flex items-center gap-3 text-[color:var(--color-text-primary)]">
                    <Globe className="w-6 h-6 text-[color:var(--color-accent)] shrink-0" />
                    Geographic Expansion
                </h1>
                <p className="text-[color:var(--color-text-secondary)] mt-2 text-base max-w-2xl">
                    Test your startup in new international markets simultaneously. Get AI-powered market entry strategies,
                    regulatory insights, competitive intelligence, and quick wins — all in one shot.
                </p>
            </div>

            {/* ── Alerts ── */}
            {error && (
                <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }}
                    className="flex items-center gap-2 bg-red-500/10 border border-red-500/20 text-red-400 text-sm rounded-xl px-4 py-3">
                    <AlertCircle className="w-4 h-4 shrink-0" /> {error}
                </motion.div>
            )}
            {success && (
                <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }}
                    className="flex items-center gap-2 bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 text-sm rounded-xl px-4 py-3">
                    <CheckCircle2 className="w-4 h-4 shrink-0" /> {success}
                </motion.div>
            )}

            {/* ── Config panel ── */}
            {!loading && results.length === 0 && (
                <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}
                    className="p-8 rounded-2xl border border-[color:var(--color-border)] bg-[color:var(--color-surface)] shadow-2xl relative overflow-hidden">
                    <div className="absolute top-0 right-0 w-72 h-72 bg-teal-500/5 rounded-full blur-3xl pointer-events-none" />

                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-10 relative z-10">
                        {/* Left — startup selector */}
                        <div className="space-y-4">
                            <h2 className="text-lg font-bold text-[color:var(--color-text-primary)] flex items-center gap-2 border-b border-[color:var(--color-border)]  pb-3">
                                <Target className="w-5 h-5 text-teal-400" />
                                1. Select a Validated Startup
                            </h2>
                            <p className="text-sm text-[color:var(--color-text-secondary)]">Pick a project you've already validated. Its idea, industry, and business model will be used as context.</p>
                            <CustomSelect
                                value={selectedProject}
                                onChange={val => setSelectedProject(val)}
                                options={reports.map(r => ({
                                    value: r.project_id,
                                    label: `${r.startup_name} (${r.industry}) · Score: ${r.overall_score}`
                                }))}
                                placeholder="— Choose a validated startup —"
                            />
                        </div>

                        {/* Right — country selector */}
                        <div className="space-y-4">
                            <h2 className="text-lg font-bold text-[color:var(--color-text-primary)] flex items-center gap-2 border-b border-[color:var(--color-border)]  pb-3">
                                <Map className="w-5 h-5 text-blue-400" />
                                2. Select Target Markets
                                <span className="ml-auto text-xs bg-[color:var(--color-canvas)]  text-[color:var(--color-text-secondary)] px-2.5 py-0.5 rounded-full font-normal">
                                    {selectedCountries.length}/5
                                </span>
                            </h2>
                            <p className="text-sm text-[color:var(--color-text-secondary)]">Select up to 5 countries. All agents run in parallel for maximum speed.</p>
                            <div className="flex flex-wrap gap-2">
                                {ALL_COUNTRIES.map(c => {
                                    const sel = selectedCountries.includes(c);
                                    return (
                                        <button key={c} onClick={() => toggleCountry(c)}
                                            className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all duration-200 ${sel
                                                ? "bg-gradient-to-r from-teal-500 to-blue-500 text-white shadow-md shadow-teal-500/20 border-transparent"
                                                : "bg-[color:var(--color-surface)] border border-[color:var(--color-border)] text-[color:var(--color-text-secondary)] hover:border-[color:var(--color-text-secondary)] hover:text-[color:var(--color-text-primary)]"
                                                }`}>
                                            {c}
                                        </button>
                                    );
                                })}
                            </div>
                        </div>
                    </div>

                    {/* Selected countries preview + CTA */}
                    {selectedCountries.length > 0 && (
                        <div className="mt-8 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 border-t border-[color:var(--color-border)]  pt-6 relative z-10">
                            <div className="flex flex-wrap gap-2">
                                {selectedCountries.map(c => (
                                    <span key={c} className="inline-flex items-center gap-1.5 bg-teal-500/10 border border-teal-500/20 text-teal-600 dark:text-teal-300 text-xs font-semibold px-3 py-1 rounded-full">
                                        {c}
                                        <button onClick={() => toggleCountry(c)} className="text-teal-500 hover:text-[color:var(--color-text-primary)] ml-0.5">×</button>
                                    </span>
                                ))}
                            </div>
                            <button
                                onClick={handleRunAnalysis}
                                disabled={!selectedProject}
                                className="px-7 py-3 rounded-xl font-bold transition-all disabled:opacity-40 disabled:cursor-not-allowed flex items-center gap-2 shadow-sm shrink-0 text-white hover:opacity-90"
                                style={{ backgroundColor: "var(--color-accent)" }}
                            >
                                Launch Analysis <Globe className="w-4 h-4" />
                            </button>
                        </div>
                    )}

                    {selectedCountries.length === 0 && (
                        <div className="mt-6 flex justify-end relative z-10 border-t border-[color:var(--color-border)]  pt-4">
                            <button
                                onClick={handleRunAnalysis}
                                disabled={!selectedProject || selectedCountries.length === 0}
                                className="px-7 py-3 rounded-xl font-bold transition-all disabled:opacity-40 disabled:cursor-not-allowed flex items-center gap-2 shadow-sm text-white hover:opacity-90"
                                style={{ backgroundColor: "var(--color-accent)" }}
                            >
                                Launch Analysis <Globe className="w-4 h-4" />
                            </button>
                        </div>
                    )}
                </motion.div>
            )}

            {/* ── Loading state ── */}
            <AnimatePresence>
                {loading && (
                    <motion.div
                        initial={{ opacity: 0, scale: 0.97 }}
                        animate={{ opacity: 1, scale: 1 }}
                        exit={{ opacity: 0, scale: 0.97 }}
                        className="p-10 rounded-2xl border border-teal-500/20 bg-[color:var(--color-surface)] shadow-2xl flex flex-col items-center"
                    >
                        <div className="relative w-16 h-16 mb-6">
                            <span className="absolute inset-0 rounded-full border-4 border-t-teal-500 border-[color:var(--color-border)]  animate-spin" />
                            <Globe className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-6 h-6 text-teal-400 animate-pulse" />
                        </div>
                        <h2 className="text-2xl font-bold text-[color:var(--color-text-primary)] mb-1">Analyzing Global Markets</h2>
                        <p className="text-[color:var(--color-text-secondary)] text-sm mb-2 text-center max-w-lg">
                            Using World Bank data + Gemini's expert market knowledge to analyze&nbsp;
                            <strong className="text-[color:var(--color-text-primary)]">{selectedCountries.join(", ")}</strong>.
                        </p>
                        <p className="text-xs text-[color:var(--color-text-secondary)] mb-8">Typically completes in 30–50 seconds for up to 5 markets.</p>

                        {/* Live log terminal */}
                        <div className="w-full max-w-2xl bg-[color:var(--color-canvas)] rounded-xl border border-[color:var(--color-border)] p-4 font-mono text-xs space-y-1.5 h-44 overflow-hidden relative">
                            {liveLogs.map((log, idx) => (
                                <motion.div key={idx}
                                    initial={{ opacity: 0, x: -8 }}
                                    animate={{ opacity: 1, x: 0 }}
                                    className="flex items-start gap-2.5">
                                    <span className="text-[color:var(--color-text-secondary)] shrink-0">[{new Date().toLocaleTimeString()}]</span>
                                    <span className="text-blue-400 shrink-0 w-20">{log.country}</span>
                                    <span className="text-teal-400 font-semibold shrink-0">{log.agent}:</span>
                                    <span className="text-[color:var(--color-text-primary)]">{log.msg}</span>
                                </motion.div>
                            ))}
                            <div className="absolute bottom-0 left-0 right-0 h-10 bg-gradient-to-t from-[color:var(--color-canvas)] to-transparent pointer-events-none" />
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>

            {/* ── Results ── */}
            {!loading && results.length > 0 && (
                <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-6">

                    {/* Results header */}
                    <div className="flex items-center justify-between border-b border-[color:var(--color-border)]  pb-4">
                        <div>
                            <h2 className="text-2xl font-bold text-[color:var(--color-text-primary)] flex items-center gap-2">
                                <Lightbulb className="w-6 h-6 text-teal-400" />
                                Expansion Intelligence Report
                            </h2>
                            <p className="text-sm text-[color:var(--color-text-secondary)] mt-1">
                                {results.length} {results.length === 1 ? "market" : "markets"} analyzed · ranked by Geo Score
                            </p>
                        </div>
                        <button
                            onClick={handleReset}
                            className="flex items-center gap-2 text-sm bg-[color:var(--color-canvas)] hover:bg-[color:var(--color-surface)] text-[color:var(--color-text-primary)] px-4 py-2 rounded-xl transition-all font-medium"
                        >
                            <RotateCcw className="w-4 h-4" /> New Analysis
                        </button>
                    </div>

                    {/* Verdict summary pills */}
                    <div className="flex flex-wrap gap-3">
                        {results.map(r => {
                            const cfg = getVerdict(r.geo_verdict);
                            return (
                                <div key={r.country} className={`flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-bold border ${cfg.bg} ${cfg.border} ${cfg.color}`}>
                                    <span className={`w-1.5 h-1.5 rounded-full ${cfg.dot}`} />
                                    {r.country} · {r.geo_score}/10
                                </div>
                            );
                        })}
                    </div>

                    {/* Country cards grid */}
                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                        {results.map((r, i) => (
                            <CountryCard key={r.country} r={r} rank={i} />
                        ))}
                    </div>
                </motion.div>
            )}
        </div>
    );
}
