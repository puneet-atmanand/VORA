"use client";
import { useEffect, useState, useRef } from "react";
import { useCountUp } from "@/lib/useCountUp";
import { useParams, useRouter } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import { useTheme } from "next-themes";
import { reportsApi, startupsApi } from "@/lib/api";
import { ReportData, ScoreExplanations, VersionHistoryItem, VERDICT_BG, VERDICT_COLORS, SEVERITY_COLORS } from "@/types/report";
import {
    Download, Share2, ArrowLeft, TrendingUp, Target, Users, DollarSign, Shield,
    Lightbulb, CheckCheck, AlertTriangle, Star, AlertCircle, BarChart3, Briefcase,
    ChevronDown, HelpCircle, History, GitBranch, MessageSquare, Bot
} from "lucide-react";
import Link from "next/link";
import {
    RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
    BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
    LineChart, Line, CartesianGrid, PieChart, Pie, Cell
} from "recharts";
import TeamCommentsDrawer from "./TeamCommentsDrawer";
import ChatDrawer from "./ChatDrawer";

// ─── Chart token helpers ──────────────────────────────────────────────────────
// Values vary by resolved theme; passed into Recharts inline props.
function useChartTokens(isDark: boolean) {
    return {
        grid:    isDark ? "#2C2E33" : "#E2E4E9",
        tick:    isDark ? "#9CA3AF" : "#6B7280",
        tooltip: {
            backgroundColor: isDark ? "#1B1C20" : "#FFFFFF",
            border:          `1px solid ${isDark ? "#2C2E33" : "#E2E4E9"}`,
            borderRadius:    8,
            fontSize:        12,
            color:           isDark ? "#F2F3F5" : "#111318",
        },
    };
}

// ─── Score Gauge ─────────────────────────────────────────────────────────────
const ARC_LENGTH = 251.2; // circumference of half-circle for r=80: π × r ≈ 251.2

function ScoreGauge({ score, verdict, isDark }: { score: number; verdict: string; isDark: boolean }) {
    const color   = VERDICT_COLORS[verdict as keyof typeof VERDICT_COLORS] || "#6b7280";
    const textFill = isDark ? "#F2F3F5" : "#111318";
    const bgArc   = isDark ? "#2C2E33" : "#E2E4E9";

    // Count-up for displayed number
    const displayScore = useCountUp(score, 800);

    // Arc draw animation: stroke-dashoffset from ARC_LENGTH → 0
    const [dashOffset, setDashOffset] = useState(ARC_LENGTH);
    useEffect(() => {
        const timer = requestAnimationFrame(() => {
            setDashOffset(ARC_LENGTH - (score / 100) * ARC_LENGTH);
        });
        return () => cancelAnimationFrame(timer);
    }, [score]);

    // Needle angle follows count-up
    const angle = (displayScore / 100) * 180 - 90;

    // Unique filter id per instance to avoid SVG conflicts
    const filterId = `gauge-glow-${verdict.toLowerCase()}`;

    return (
        <div className="flex flex-col items-center">
            <svg viewBox="0 0 200 110" className="w-52">
                <defs>
                    {/* Subtle glow only on the filled arc */}
                    <filter id={filterId} x="-20%" y="-20%" width="140%" height="140%">
                        <feGaussianBlur in="SourceGraphic" stdDeviation="3" result="blur" />
                        <feFlood floodColor={color} floodOpacity="0.35" result="color" />
                        <feComposite in="color" in2="blur" operator="in" result="glow" />
                        <feMerge>
                            <feMergeNode in="glow" />
                            <feMergeNode in="SourceGraphic" />
                        </feMerge>
                    </filter>
                </defs>

                {/* Background arc */}
                <path
                    d="M 20 100 A 80 80 0 0 1 180 100"
                    fill="none"
                    stroke={bgArc}
                    strokeWidth="14"
                    strokeLinecap="round"
                />
                {/* Score arc — animated draw-in */}
                <path
                    d="M 20 100 A 80 80 0 0 1 180 100"
                    fill="none"
                    stroke={color}
                    strokeWidth="14"
                    strokeLinecap="round"
                    strokeDasharray={ARC_LENGTH}
                    strokeDashoffset={dashOffset}
                    style={{ transition: "stroke-dashoffset 0.85s cubic-bezier(0.16, 1, 0.3, 1)" }}
                    filter={`url(#${filterId})`}
                />
                {/* Needle — follows displayScore */}
                <line
                    x1="100" y1="100"
                    x2={100 + 58 * Math.cos((angle * Math.PI) / 180)}
                    y2={100 + 58 * Math.sin((angle * Math.PI) / 180)}
                    stroke={color} strokeWidth="2.5" strokeLinecap="round"
                />
                <circle cx="100" cy="100" r="5" fill={color} />
                {/* Score — monospace, count-up */}
                <text
                    x="100" y="84"
                    textAnchor="middle"
                    fill={textFill}
                    fontSize="28"
                    fontWeight="700"
                    fontFamily="'JetBrains Mono', monospace"
                    letterSpacing="-1"
                >
                    {displayScore}
                </text>
                <text x="100" y="99" textAnchor="middle" fill={isDark ? "#9CA3AF" : "#6B7280"} fontSize="10">/100</text>
            </svg>
            <div className={`mt-2 px-4 py-1 rounded-full text-sm font-semibold border ${VERDICT_BG[verdict as keyof typeof VERDICT_BG] || ""}`}>
                {verdict}
            </div>
        </div>
    );
}

// ─── Version History Panel ─────────────────────────────────────────────────────
function VersionHistoryPanel({
    history,
    currentId,
}: {
    history: VersionHistoryItem[];
    currentId: string;
}) {
    const router = useRouter();
    const [open, setOpen] = useState(false);

    if (history.length <= 1) return null;

    const verdictDot: Record<string, string> = {
        Strong: "#3b82f6", Exceptional: "#10b981",
        Potential: "#f59e0b", Weak: "#ef4444",
    };

    const trendData = history.map((h) => ({
        v: `v${h.version}`,
        score: h.overall_score,
        date: new Date(h.created_at).toLocaleDateString("en-GB", { day: "numeric", month: "short" }),
    }));

    return (
        <motion.div
            initial={{ opacity: 0, y: -8 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-6"
        >
            {/* Collapsed trigger */}
            <button
                id="version-history-toggle"
                onClick={() => setOpen(!open)}
                className="flex items-center gap-2 text-sm transition-colors group"
                style={{ color: "var(--color-text-secondary)" }}
            >
                <GitBranch className="w-4 h-4" style={{ color: "var(--color-accent)" }} />
                <span className="font-medium">
                    {history.length} validation{history.length > 1 ? "s" : ""} for this startup
                </span>
                <span
                    className="text-xs px-2 py-0.5 rounded-full"
                    style={{
                        backgroundColor: "color-mix(in srgb, var(--color-accent) 12%, transparent)",
                        color: "var(--color-accent)",
                    }}
                >
                    v{history.find((h) => h.id === currentId)?.version ?? "?"} current
                </span>
                <ChevronDown
                    className={`w-4 h-4 transition-transform duration-200 ${open ? "rotate-180" : ""}`}
                />
            </button>

            <AnimatePresence>
                {open && (
                    <motion.div
                        initial={{ height: 0, opacity: 0 }}
                        animate={{ height: "auto", opacity: 1 }}
                        exit={{ height: 0, opacity: 0 }}
                        transition={{ duration: 0.25 }}
                        className="overflow-hidden"
                    >
                        <div
                            className="mt-4 rounded-2xl p-5 grid grid-cols-1 lg:grid-cols-2 gap-6"
                            style={{ backgroundColor: "var(--color-surface)", border: "1px solid var(--color-border)" }}
                        >
                            {/* Left — version list */}
                            <div>
                                <p className="text-xs font-medium mb-3 flex items-center gap-1" style={{ color: "var(--color-text-secondary)" }}>
                                    <History className="w-3.5 h-3.5" /> Version history
                                </p>
                                <div className="space-y-2">
                                    {[...history].reverse().map((h) => {
                                        const isCurrent = h.id === currentId;
                                        return (
                                            <button
                                                key={h.id}
                                                id={`version-${h.version}`}
                                                onClick={() =>
                                                    !isCurrent &&
                                                    router.push(`/dashboard/reports/${h.id}`)
                                                }
                                                className="w-full flex items-center justify-between p-3 rounded-xl border text-left transition-all"
                                                style={isCurrent ? {
                                                    borderColor: "color-mix(in srgb, var(--color-accent) 40%, transparent)",
                                                    backgroundColor: "color-mix(in srgb, var(--color-accent) 8%, transparent)",
                                                } : {
                                                    borderColor: "var(--color-border)",
                                                    backgroundColor: "transparent",
                                                    cursor: "pointer",
                                                }}
                                                onMouseEnter={e => {
                                                    if (!isCurrent) (e.currentTarget as HTMLElement).style.backgroundColor = "var(--color-canvas)";
                                                }}
                                                onMouseLeave={e => {
                                                    if (!isCurrent) (e.currentTarget as HTMLElement).style.backgroundColor = "transparent";
                                                }}
                                            >
                                                <div className="flex items-center gap-2">
                                                    <span
                                                        className="text-xs font-bold px-2 py-0.5 rounded"
                                                        style={{
                                                            backgroundColor: `${verdictDot[h.verdict] ?? "#6366f1"}20`,
                                                            color: verdictDot[h.verdict] ?? "#6366f1",
                                                        }}
                                                    >
                                                        v{h.version}
                                                    </span>
                                                    <span className="text-sm" style={{ color: "var(--color-text-primary)" }}>
                                                        {new Date(h.created_at).toLocaleDateString("en-GB", {
                                                            day: "numeric",
                                                            month: "short",
                                                            year: "numeric",
                                                        })}
                                                    </span>
                                                    {isCurrent && (
                                                        <span className="text-xs font-medium" style={{ color: "var(--color-accent)" }}>
                                                            (current)
                                                        </span>
                                                    )}
                                                </div>
                                                <div className="flex items-center gap-2">
                                                    <span
                                                        className="text-sm font-bold font-mono tracking-tight"
                                                        style={{ color: verdictDot[h.verdict] ?? "#6366f1" }}
                                                    >
                                                        {h.overall_score}
                                                    </span>
                                                    <span className="text-xs" style={{ color: "var(--color-text-secondary)" }}>{h.verdict}</span>
                                                </div>
                                            </button>
                                        );
                                    })}
                                </div>
                            </div>

                            {/* Right — score trend chart */}
                            <VersionTrendChart trendData={trendData} history={history} currentId={currentId} />
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>
        </motion.div>
    );
}

function VersionTrendChart({ trendData, history, currentId }: { trendData: any[], history: VersionHistoryItem[], currentId: string }) {
    const { resolvedTheme } = useTheme();
    const isDark = resolvedTheme === "dark";
    const ct = useChartTokens(isDark);

    return (
        <div>
            <p className="text-xs font-medium mb-3" style={{ color: "var(--color-text-secondary)" }}>
                Score trend
            </p>
            <ResponsiveContainer width="100%" height={160}>
                <LineChart data={trendData} margin={{ top: 4, right: 8, left: -20, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke={ct.grid} />
                    <XAxis dataKey="v" tick={{ fill: ct.tick, fontSize: 11 }} />
                    <YAxis domain={[0, 100]} tick={{ fill: ct.tick, fontSize: 11 }} />
                    <Tooltip
                        formatter={(val: any) => [`${val}/100`, "Score"]}
                        labelFormatter={(label, payload) => payload?.[0]?.payload?.date ?? label}
                        contentStyle={ct.tooltip}
                    />
                    <Line
                        type="monotone"
                        dataKey="score"
                        stroke="var(--color-accent)"
                        strokeWidth={2}
                        dot={(props: any) => {
                            const isActive = history[props.index]?.id === currentId;
                            return (
                                <circle
                                    key={props.key}
                                    cx={props.cx}
                                    cy={props.cy}
                                    r={isActive ? 6 : 4}
                                    fill={isActive ? "var(--color-accent)" : isDark ? "#4c1d95" : "#ede9fe"}
                                    stroke="var(--color-accent)"
                                    strokeWidth={isActive ? 2 : 1}
                                />
                            );
                        }}
                    />
                </LineChart>
            </ResponsiveContainer>
            <p className="text-xs text-center mt-1" style={{ color: "var(--color-text-secondary)" }}>
                Each point = one validation run · current version highlighted
            </p>
        </div>
    );
}

// ─── Explainability Accordion ──────────────────────────────────────────────────
const SCORE_DIMS = [
    { key: "market_size",     label: "Market size & quality",      max: 25, color: "#7c3aed" },
    { key: "competition",     label: "Competitive landscape",       max: 20, color: "#3b82f6" },
    { key: "revenue_model",   label: "Revenue model",              max: 15, color: "#10b981" },
    { key: "risk_profile",    label: "Risk profile",               max: 15, color: "#ef4444" },
    { key: "funding_readiness", label: "Funding readiness",        max: 10, color: "#f59e0b" },
    { key: "idea_clarity",    label: "Idea clarity & execution",   max: 10, color: "#06b6d4" },
    { key: "differentiation", label: "Differentiation & moat",     max: 5,  color: "#a855f7" },
] as const;

function ExplainabilityAccordion({
    breakdown,
    explanations,
}: {
    breakdown: Record<string, number>;
    explanations: ScoreExplanations;
}) {
    const [openKey, setOpenKey] = useState<string | null>(null);

    return (
        <div
            className="rounded-2xl p-6 mb-8"
            style={{ backgroundColor: "var(--color-surface)", border: "1px solid var(--color-border)" }}
        >
            <div className="flex items-center gap-2 mb-4">
                <HelpCircle className="w-5 h-5" style={{ color: "var(--color-accent)" }} />
                <h2 className="text-lg font-semibold" style={{ color: "var(--color-text-primary)" }}>Why this score?</h2>
                <span className="text-xs ml-1" style={{ color: "var(--color-text-secondary)" }}>— click any dimension to see AI reasoning</span>
            </div>

            <div className="space-y-2">
                {SCORE_DIMS.map(({ key, label, max, color }) => {
                    const val = breakdown[key] ?? 0;
                    const pct = Math.round((val / max) * 100);
                    const explanation = (explanations as any)[key] as string | undefined;
                    const isOpen = openKey === key;

                    return (
                        <div
                            key={key}
                            className="rounded-xl overflow-hidden"
                            style={{ border: "1px solid var(--color-border)" }}
                        >
                            <button
                                className="w-full flex items-center gap-3 p-3 transition-colors text-left"
                                style={{ backgroundColor: "transparent" }}
                                onClick={() => setOpenKey(isOpen ? null : key)}
                                onMouseEnter={e => (e.currentTarget.style.backgroundColor = "var(--color-canvas)")}
                                onMouseLeave={e => (e.currentTarget.style.backgroundColor = "transparent")}
                            >
                                {/* Score chip */}
                                <span
                                    className="text-xs font-bold px-2 py-0.5 rounded shrink-0"
                                    style={{ backgroundColor: `${color}20`, color }}
                                >
                                    {val}/{max}
                                </span>

                                {/* Label + progress */}
                                <div className="flex-1 min-w-0">
                                    <div className="flex items-center justify-between mb-1">
                                        <span className="text-sm font-medium" style={{ color: "var(--color-text-primary)" }}>{label}</span>
                                        <span className="text-xs" style={{ color: "var(--color-text-secondary)" }}>{pct}%</span>
                                    </div>
                                    <div className="h-1 rounded-full overflow-hidden" style={{ backgroundColor: "var(--color-border)" }}>
                                        <div
                                            className="h-full rounded-full transition-all duration-700"
                                            style={{ width: `${pct}%`, backgroundColor: color }}
                                        />
                                    </div>
                                </div>

                                <ChevronDown
                                    className={`w-4 h-4 shrink-0 transition-transform duration-200 ${isOpen ? "rotate-180" : ""}`}
                                    style={{ color: "var(--color-text-secondary)" }}
                                />
                            </button>

                            <AnimatePresence>
                                {isOpen && (
                                    <motion.div
                                        initial={{ height: 0, opacity: 0 }}
                                        animate={{ height: "auto", opacity: 1 }}
                                        exit={{ height: 0, opacity: 0 }}
                                        transition={{ duration: 0.2 }}
                                        className="overflow-hidden"
                                    >
                                        <div className="px-4 pb-4 pt-1" style={{ borderTop: "1px solid var(--color-border)" }}>
                                            {explanation ? (
                                                <p className="text-sm leading-relaxed" style={{ color: "var(--color-text-primary)" }}>{explanation}</p>
                                            ) : (
                                                <p className="text-sm italic" style={{ color: "var(--color-text-secondary)" }}>No detailed explanation available for this dimension.</p>
                                            )}
                                        </div>
                                    </motion.div>
                                )}
                            </AnimatePresence>
                        </div>
                    );
                })}
            </div>
        </div>
    );
}

// ─── Main Report Page ──────────────────────────────────────────────────────────
export default function ReportPage() {
    const params = useParams();
    const reportId = params?.id as string;
    const { resolvedTheme } = useTheme();
    const isDark = resolvedTheme === "dark";
    const ct = useChartTokens(isDark);

    const [report, setReport] = useState<ReportData | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [copying, setCopying] = useState(false);
    const [shareUrl, setShareUrl] = useState("");
    const [versionHistory, setVersionHistory] = useState<VersionHistoryItem[]>([]);
    const [commentsOpen, setCommentsOpen] = useState(false);
    const [chatOpen, setChatOpen] = useState(false);

    useEffect(() => {
        if (!reportId) return;
        reportsApi.get(reportId).then((r) => {
            const data: ReportData = r.data;
            setReport(data);
            setLoading(false);

            if (data.startup_name) {
                startupsApi
                    .history(data.startup_name)
                    .then((res) => setVersionHistory(res.data))
                    .catch(() => {/* non-critical */ });
            }
        }).catch((err: any) => {
            const msg = err?.response?.data?.detail || "Report not found or failed to load.";
            setError(msg);
            setLoading(false);
        });
    }, [reportId]);

    const handleDownloadPDF = async () => {
        try {
            const res = await reportsApi.downloadPdf(reportId);
            const url = window.URL.createObjectURL(new Blob([res.data]));
            const link = document.createElement("a");
            link.href = url;
            link.setAttribute("download", `VORA_Report_${report?.startup_name.replace(/\s+/g, "_")}.pdf`);
            document.body.appendChild(link);
            link.click();
            link.remove();
        } catch (err) {
            console.error("Failed to download PDF");
        }
    };

    const handleDownloadPitchDeck = async () => {
        try {
            const res = await reportsApi.downloadPitchDeck(reportId);
            const url = window.URL.createObjectURL(new Blob([res.data]));
            const link = document.createElement("a");
            link.href = url;
            link.setAttribute("download", `VORA_Pitch_Deck_${report?.startup_name.replace(/\s+/g, "_")}.pptx`);
            document.body.appendChild(link);
            link.click();
            link.remove();
        } catch (err: any) {
            alert(err.response?.data?.detail || "Pitch deck not available or failed to download");
        }
    };

    const handleShare = async () => {
        try {
            const res = await reportsApi.share(reportId);
            const url = res.data.share_url;
            setShareUrl(url);
            await navigator.clipboard.writeText(url);
            setCopying(true);
            setTimeout(() => setCopying(false), 2000);
        } catch { }
    };

    if (loading) {
        return (
            <div className="min-h-screen p-8 max-w-5xl mx-auto">
                {/* Skeleton: header */}
                <div className="skeleton h-4 w-24 mb-6 rounded" />
                <div className="skeleton h-7 w-64 mb-2 rounded" />
                <div className="skeleton h-4 w-40 mb-8 rounded" />
                {/* Skeleton: score + summary grid */}
                <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
                    <div className="skeleton rounded-2xl h-56" />
                    <div className="skeleton rounded-2xl h-56 col-span-2" />
                </div>
                {/* Skeleton: score breakdown accordion */}
                <div className="skeleton rounded-2xl h-48 mb-8" />
                {/* Skeleton: section strips */}
                {[1, 2, 3].map((i) => (
                    <div key={i} className="skeleton rounded-2xl h-36 mb-6" />
                ))}
            </div>
        );
    }

    if (!report) {
        return (
            <div className="flex flex-col items-center justify-center min-h-screen gap-4">
                <AlertCircle className="w-12 h-12 text-red-500" />
                <p className="text-lg font-medium" style={{ color: "var(--color-text-primary)" }}>Report not found</p>
                {error && (
                    <p
                        className="text-xs max-w-sm text-center px-4 py-2 rounded-lg"
                        style={{ color: "var(--color-text-secondary)", backgroundColor: "var(--color-surface)", border: "1px solid var(--color-border)" }}
                    >
                        {error}
                    </p>
                )}
                <Link href="/dashboard/reports" style={{ color: "var(--color-accent)" }}>← Back to reports</Link>
            </div>
        );
    }

    const breakdown = report.score_breakdown;
    const breakdownData = breakdown ? [
        { name: "Market", score: breakdown.market_size, max: 25 },
        { name: "Competition", score: breakdown.competition, max: 20 },
        { name: "Revenue", score: breakdown.revenue_model, max: 20 },
        { name: "Clarity", score: breakdown.idea_clarity, max: 15 },
        { name: "Timing", score: breakdown.timing, max: 10 },
        { name: "Differentiation", score: breakdown.differentiation, max: 10 },
    ] : [];

    const radarSubjects = report.competitor_data?.competitors?.[0]
        ? Object.keys(report.competitor_data.competitors[0].radar_scores || {})
        : [];
    const radarFormatted = radarSubjects.map((subj) => {
        const point: any = { subject: subj };
        report.competitor_data?.competitors?.slice(0, 3).forEach((c) => {
            point[c.name] = c.radar_scores?.[subj] || 0;
        });
        return point;
    });

    const competitorColors = ["#7c3aed", "#3b82f6", "#10b981", "#f59e0b"];

    // Reusable card style
    const card = {
        backgroundColor: "var(--color-surface)",
        border: "1px solid var(--color-border)",
    };

    return (
        <div className="min-h-screen p-8 max-w-5xl mx-auto">
            {/* Header */}
            <div className="flex items-start justify-between mb-4">
                <div>
                    <Link
                        href="/dashboard/reports"
                        className="flex items-center gap-1 text-sm mb-3 transition-colors"
                        style={{ color: "var(--color-text-secondary)" }}
                    >
                        <ArrowLeft className="w-4 h-4" /> Reports
                    </Link>
                    <h1 className="text-2xl font-semibold" style={{ color: "var(--color-text-primary)" }}>{report.startup_name}</h1>
                    <p className="text-sm mt-1" style={{ color: "var(--color-text-secondary)" }}>{report.industry} · {report.target_country}</p>
                </div>
                <div className="flex flex-wrap gap-2 justify-end">
                    <button
                        onClick={handleShare}
                        className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm transition-all"
                        style={{ border: "1px solid var(--color-border)", color: "var(--color-text-primary)", backgroundColor: "var(--color-surface)" }}
                        onMouseEnter={e => (e.currentTarget.style.borderColor = "var(--color-accent)")}
                        onMouseLeave={e => (e.currentTarget.style.borderColor = "var(--color-border)")}
                    >
                        <Share2 className="w-4 h-4" />
                        {copying ? "Copied!" : "Share"}
                    </button>
                    <button
                        onClick={() => setCommentsOpen(true)}
                        className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm transition-all"
                        style={{ backgroundColor: "var(--color-canvas)", border: "1px solid var(--color-border)", color: "var(--color-text-primary)" }}
                        onMouseEnter={e => (e.currentTarget.style.borderColor = "var(--color-accent)")}
                        onMouseLeave={e => (e.currentTarget.style.borderColor = "var(--color-border)")}
                    >
                        <MessageSquare className="w-4 h-4" style={{ color: "var(--color-accent)" }} />
                        Team notes
                    </button>
                    <button
                        onClick={handleDownloadPDF}
                        className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all"
                        style={{ backgroundColor: "var(--color-surface)", border: "1px solid var(--color-border)", color: "var(--color-text-primary)" }}
                        onMouseEnter={e => (e.currentTarget.style.backgroundColor = "var(--color-canvas)")}
                        onMouseLeave={e => (e.currentTarget.style.backgroundColor = "var(--color-surface)")}
                    >
                        <Download className="w-4 h-4" /> Download PDF
                    </button>
                    <button
                        onClick={handleDownloadPitchDeck}
                        className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium text-white transition-opacity hover:opacity-90"
                        style={{ backgroundColor: "var(--color-accent)" }}
                    >
                        <Download className="w-4 h-4" /> Pitch Deck
                    </button>
                </div>
            </div>

            {/* Version History */}
            <VersionHistoryPanel history={versionHistory} currentId={reportId} />

            {/* Score + Executive Summary */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
                <div className="rounded-2xl p-6 flex flex-col items-center justify-center" style={card}>
                    <ScoreGauge score={report.overall_score} verdict={report.verdict} isDark={isDark} />
                    <p className="text-xs text-center mt-3" style={{ color: "var(--color-text-secondary)" }}>Viability score</p>
                </div>
                <div className="rounded-2xl p-6 col-span-2" style={card}>
                    <h2 className="text-sm font-medium mb-3" style={{ color: "var(--color-text-secondary)" }}>Executive summary</h2>
                    <p className="text-sm leading-relaxed" style={{ color: "var(--color-text-primary)" }}>{report.executive_summary}</p>

                    {/* Score breakdown mini-chart */}
                    {breakdownData.length > 0 && (
                        <div className="mt-4 h-28">
                            <ResponsiveContainer width="100%" height="100%">
                                <BarChart data={breakdownData} layout="vertical" margin={{ left: -10 }}>
                                    <XAxis type="number" hide />
                                    <YAxis type="category" dataKey="name" width={80} tick={{ fill: ct.tick, fontSize: 11 }} />
                                    <Bar dataKey="score" fill="var(--color-accent)" radius={[0, 4, 4, 0]} />
                                    <Bar dataKey="max" fill={ct.grid} radius={[0, 4, 4, 0]} />
                                </BarChart>
                            </ResponsiveContainer>
                        </div>
                    )}
                </div>
            </div>

            {/* Explainability Accordion */}
            {report.score_breakdown && (
                <motion.div initial={{ opacity: 0, y: 16 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }}>
                    <ExplainabilityAccordion
                        breakdown={report.score_breakdown as unknown as Record<string, number>}
                        explanations={report.score_explanations ?? {}}
                    />
                </motion.div>
            )}

            {/* Market Analysis */}
            {report.market_data && (
                <motion.section initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} className="mb-8">
                    <h2 className="text-lg font-semibold mb-4 flex items-center gap-2" style={{ color: "var(--color-text-primary)" }}>
                        <TrendingUp className="w-5 h-5" style={{ color: "var(--color-accent)" }} /> Market analysis
                    </h2>
                    <div className="grid grid-cols-3 gap-4 mb-6">
                        {[
                            { label: "TAM", value: report.market_data.tam, sub: "Total addressable market" },
                            { label: "SAM", value: report.market_data.sam, sub: "Serviceable addressable market" },
                            { label: "SOM", value: report.market_data.som, sub: "Serviceable obtainable market" },
                        ].map((item) => (
                            <div key={item.label} className="rounded-xl p-5 text-center" style={card}>
                                <div className="text-xs font-medium mb-1" style={{ color: "var(--color-text-secondary)" }}>{item.label}</div>
                                <div className="text-2xl font-bold font-mono tracking-tight" style={{ color: "var(--color-accent)" }}>{item.value || "N/A"}</div>
                                <div className="text-xs mt-1" style={{ color: "var(--color-text-secondary)" }}>{item.sub}</div>
                            </div>
                        ))}
                    </div>

                    {/* Growth Chart */}
                    {report.market_data.five_year_projections && (() => {
                        const projValues = report.market_data.five_year_projections!.map((p: any) => Number(p.value) || 0);
                        const maxVal = Math.max(...projValues, 1);
                        const fmtVal = (v: number) => {
                            if (maxVal >= 1e9) return `$${(v / 1e9).toFixed(1)}B`;
                            if (maxVal >= 1e6) return `$${(v / 1e6).toFixed(1)}M`;
                            if (maxVal >= 1e3) return `$${(v / 1e3).toFixed(1)}K`;
                            return `$${v.toFixed(1)}`;
                        };
                        const fmtAxis = (v: number) => {
                            if (maxVal >= 1e9) return `$${(v / 1e9).toFixed(0)}B`;
                            if (maxVal >= 1e6) return `$${(v / 1e6).toFixed(0)}M`;
                            if (maxVal >= 1e3) return `$${(v / 1e3).toFixed(0)}K`;
                            return `$${v.toFixed(0)}`;
                        };
                        return (
                            <div className="rounded-xl p-5" style={card}>
                                <h3 className="text-sm font-medium mb-4" style={{ color: "var(--color-text-primary)" }}>5-year market growth projection</h3>
                                <ResponsiveContainer width="100%" height={180}>
                                    <LineChart data={report.market_data.five_year_projections}>
                                        <CartesianGrid strokeDasharray="3 3" stroke={ct.grid} />
                                        <XAxis dataKey="year" tick={{ fill: ct.tick, fontSize: 11 }} />
                                        <YAxis tickFormatter={fmtAxis} tick={{ fill: ct.tick, fontSize: 11 }} width={60} />
                                        <Tooltip formatter={(v: any) => [fmtVal(Number(v)), "Market size"]} contentStyle={ct.tooltip} />
                                        <Line type="monotone" dataKey="value" stroke="var(--color-accent)" strokeWidth={2} dot={{ fill: "var(--color-accent)" }} />
                                    </LineChart>
                                </ResponsiveContainer>
                            </div>
                        );
                    })()}

                    {report.market_data.trends && (
                        <div className="rounded-xl p-5 mt-4" style={card}>
                            <h3 className="text-sm font-medium mb-3" style={{ color: "var(--color-text-primary)" }}>Key trends</h3>
                            <div className="flex flex-wrap gap-2">
                                {report.market_data.trends.map((t, i) => (
                                    <span
                                        key={i}
                                        className="text-xs px-3 py-1 rounded-full"
                                        style={{
                                            backgroundColor: "color-mix(in srgb, var(--color-accent) 8%, transparent)",
                                            border: "1px solid color-mix(in srgb, var(--color-accent) 20%, transparent)",
                                            color: "var(--color-accent)",
                                        }}
                                    >{t}</span>
                                ))}
                            </div>
                        </div>
                    )}
                </motion.section>
            )}

            {/* Competitor Analysis */}
            {(report.competitor_data?.competitors?.length || 0) > 0 && (
                <motion.section initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} className="mb-8">
                    <h2 className="text-lg font-semibold mb-4 flex items-center gap-2" style={{ color: "var(--color-text-primary)" }}>
                        <Target className="w-5 h-5 text-blue-500" /> Competitor analysis
                    </h2>
                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 mb-6">
                        {report.competitor_data?.competitors?.slice(0, 4).map((c, i) => (
                            <div key={c.name} className="rounded-xl p-5" style={card}>
                                <div className="flex items-start justify-between mb-3">
                                    <div>
                                        <div className="font-medium text-sm" style={{ color: "var(--color-text-primary)" }}>{c.name}</div>
                                        <div className="text-xs mt-0.5" style={{ color: "var(--color-text-secondary)" }}>
                                            {c.website && !["not found in research", "n/a", "not disclosed"].includes(c.website.toLowerCase().trim()) ? (
                                                <a 
                                                    href={(() => {
                                                        const u = c.website.trim();
                                                        if (/^(javascript|data|vbscript):/i.test(u)) return "#";
                                                        if (!/^https?:\/\//i.test(u)) return `https://${u}`;
                                                        return u;
                                                    })()}
                                                    target="_blank" 
                                                    rel="noopener noreferrer"
                                                    className="hover:underline cursor-pointer transition-colors hover:text-blue-500 dark:hover:text-blue-400"
                                                >
                                                    {c.website}
                                                </a>
                                            ) : (
                                                <span>{c.website || "Not disclosed"}</span>
                                            )}
                                        </div>
                                    </div>
                                    <span className={`text-xs px-2 py-0.5 rounded-full ${c.type === "direct"
                                        ? "bg-red-50 text-red-700 border border-red-200 dark:bg-red-500/10 dark:text-red-400 dark:border-red-500/20"
                                        : "bg-blue-50 text-blue-700 border border-blue-200 dark:bg-blue-500/10 dark:text-blue-400 dark:border-blue-500/20"
                                    }`}>
                                        {c.type}
                                    </span>
                                </div>
                                <p className="text-xs mb-3" style={{ color: "var(--color-text-secondary)" }}>{c.description}</p>
                                <div className="grid grid-cols-2 gap-2 text-xs">
                                    <div><span style={{ color: "var(--color-text-secondary)" }}>Pricing:</span> <span style={{ color: "var(--color-text-primary)" }}>{c.pricing}</span></div>
                                    <div><span style={{ color: "var(--color-text-secondary)" }}>Funding:</span> <span style={{ color: "var(--color-text-primary)" }}>{c.funding}</span></div>
                                </div>
                            </div>
                        ))}
                    </div>

                    {/* Radar Chart */}
                    {radarFormatted.length > 0 && (
                        <div className="rounded-xl p-5" style={card}>
                            <h3 className="text-sm font-medium mb-4" style={{ color: "var(--color-text-primary)" }}>Competitor radar</h3>
                            <ResponsiveContainer width="100%" height={250}>
                                <RadarChart data={radarFormatted}>
                                    <PolarGrid stroke={ct.grid} />
                                    <PolarAngleAxis dataKey="subject" tick={{ fill: ct.tick, fontSize: 11 }} />
                                    <PolarRadiusAxis angle={30} domain={[0, 10]} tick={{ fill: ct.tick, fontSize: 9 }} />
                                    {report.competitor_data?.competitors?.slice(0, 3).map((c, i) => (
                                        <Radar key={c.name} name={c.name} dataKey={c.name}
                                            stroke={competitorColors[i]} fill={competitorColors[i]} fillOpacity={0.1} />
                                    ))}
                                </RadarChart>
                            </ResponsiveContainer>
                        </div>
                    )}
                </motion.section>
            )}

            {/* SWOT Analysis */}
            {report.swot_data && (
                <motion.section initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} className="mb-8">
                    <h2 className="text-lg font-semibold mb-4 flex items-center gap-2" style={{ color: "var(--color-text-primary)" }}>
                        <BarChart3 className="w-5 h-5 text-amber-500" /> SWOT analysis
                    </h2>
                    <div className="grid grid-cols-2 gap-4">
                        {[
                            { key: "strengths",     label: "Strengths",     colorCls: "text-emerald-700 dark:text-emerald-400", borderCls: "border-emerald-200 dark:border-emerald-500/20", items: report.swot_data.strengths },
                            { key: "weaknesses",    label: "Weaknesses",    colorCls: "text-red-700 dark:text-red-400",     borderCls: "border-red-200 dark:border-red-500/20",     items: report.swot_data.weaknesses },
                            { key: "opportunities", label: "Opportunities", colorCls: "text-blue-700 dark:text-blue-400",   borderCls: "border-blue-200 dark:border-blue-500/20",   items: report.swot_data.opportunities },
                            { key: "threats",       label: "Threats",       colorCls: "text-amber-700 dark:text-amber-400", borderCls: "border-amber-200 dark:border-amber-500/20", items: report.swot_data.threats },
                        ].map(({ key, label, colorCls, borderCls, items }) => (
                            <div key={key} className={`rounded-xl p-5 border ${borderCls}`} style={{ backgroundColor: "var(--color-surface)" }}>
                                <h3 className={`text-sm font-semibold mb-3 ${colorCls}`}>{label}</h3>
                                <ul className="space-y-2">
                                    {items?.map((item, i) => (
                                        <li key={i} className="text-xs flex items-start gap-2" style={{ color: "var(--color-text-primary)" }}>
                                            <span className={`${colorCls} mt-0.5 shrink-0`}>•</span> {item}
                                        </li>
                                    ))}
                                </ul>
                            </div>
                        ))}
                    </div>
                </motion.section>
            )}

            {/* Customer Personas */}
            {report.personas?.length > 0 && (
                <motion.section initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} className="mb-8">
                    <h2 className="text-lg font-semibold mb-4 flex items-center gap-2" style={{ color: "var(--color-text-primary)" }}>
                        <Users className="w-5 h-5 text-pink-500" /> Customer personas
                    </h2>
                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                        {report.personas.map((persona, i) => (
                            <div key={i} className="rounded-xl p-5" style={card}>
                                <div className="flex items-center gap-3 mb-4">
                                    <div className="w-10 h-10 rounded-full flex items-center justify-center text-white font-bold text-sm shrink-0"
                                        style={{ backgroundColor: persona.color_tag }}>
                                        {persona.avatar_initials}
                                    </div>
                                    <div>
                                        <div className="font-medium text-sm" style={{ color: "var(--color-text-primary)" }}>{persona.name}</div>
                                        <div className="text-xs mt-0.5" style={{ color: "var(--color-text-secondary)" }}>{persona.age} · {persona.profession} · {persona.income}</div>
                                    </div>
                                </div>
                                <div className="space-y-2 text-xs">
                                    <div>
                                        <span style={{ color: "var(--color-text-secondary)" }}>Pain points: </span>
                                        <span style={{ color: "var(--color-text-primary)" }}>{persona.pain_points?.join(", ")}</span>
                                    </div>
                                    <div>
                                        <span style={{ color: "var(--color-text-secondary)" }}>Goals: </span>
                                        <span style={{ color: "var(--color-text-primary)" }}>{persona.goals?.join(", ")}</span>
                                    </div>
                                    <div>
                                        <span style={{ color: "var(--color-text-secondary)" }}>WTP: </span>
                                        <span className="font-medium" style={{ color: "var(--color-accent)" }}>{persona.willingness_to_pay}</span>
                                    </div>
                                    <div>
                                        <span style={{ color: "var(--color-text-secondary)" }}>Platforms: </span>
                                        <span style={{ color: "var(--color-text-primary)" }}>{persona.preferred_platforms?.join(", ")}</span>
                                    </div>
                                </div>
                            </div>
                        ))}
                    </div>
                </motion.section>
            )}

            {/* Revenue Models */}
            {report.revenue_models?.length > 0 && (
                <motion.section initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} className="mb-8">
                    <h2 className="text-lg font-semibold mb-4 flex items-center gap-2" style={{ color: "var(--color-text-primary)" }}>
                        <DollarSign className="w-5 h-5 text-emerald-500" /> Revenue models
                    </h2>
                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                        {report.revenue_models.map((model, i) => (
                            <div
                                key={i}
                                className="rounded-xl p-5"
                                style={model.is_recommended ? {
                                    backgroundColor: "var(--color-surface)",
                                    border: "1px solid color-mix(in srgb, var(--color-accent) 40%, transparent)",
                                } : card}
                            >
                                <div className="flex items-center justify-between mb-3">
                                    <div className="flex items-center gap-2">
                                        <span className="font-medium text-sm" style={{ color: "var(--color-text-primary)" }}>{model.type}</span>
                                        {model.is_recommended && (
                                            <span
                                                className="text-xs px-2 py-0.5 rounded-full flex items-center gap-1"
                                                style={{
                                                    backgroundColor: "color-mix(in srgb, var(--color-accent) 12%, transparent)",
                                                    color: "var(--color-accent)",
                                                }}
                                            >
                                                <Star className="w-3 h-3" /> Recommended
                                            </span>
                                        )}
                                    </div>
                                    <div className="flex items-center gap-1">
                                        {Array.from({ length: 10 }).map((_, j) => (
                                            <div
                                                key={j}
                                                className="w-1.5 h-1.5 rounded-full"
                                                style={{ backgroundColor: j < model.fit_score ? "var(--color-accent)" : "var(--color-border)" }}
                                            />
                                        ))}
                                        <span className="text-xs ml-1" style={{ color: "var(--color-text-secondary)" }}>{model.fit_score}/10</span>
                                    </div>
                                </div>
                                <p className="text-xs mb-3" style={{ color: "var(--color-text-secondary)" }}>{model.reasoning}</p>
                                <div className="grid grid-cols-2 gap-3 text-xs">
                                    <div>
                                        <div className="text-emerald-600 dark:text-emerald-400 font-medium mb-1">Advantages</div>
                                        {model.advantages?.map((a, j) => <div key={j} style={{ color: "var(--color-text-secondary)" }}>• {a}</div>)}
                                    </div>
                                    <div>
                                        <div className="text-red-600 dark:text-red-400 font-medium mb-1">Disadvantages</div>
                                        {model.disadvantages?.map((d, j) => <div key={j} style={{ color: "var(--color-text-secondary)" }}>• {d}</div>)}
                                    </div>
                                </div>
                            </div>
                        ))}
                    </div>
                </motion.section>
            )}

            {/* Funding & Investment Landscape */}
            {report.funding_data && (
                <motion.section initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} className="mb-8">
                    <h2 className="text-lg font-semibold mb-4 flex items-center gap-2" style={{ color: "var(--color-text-primary)" }}>
                        <Briefcase className="w-5 h-5 text-indigo-500" /> Funding & investment landscape
                    </h2>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
                        <div className="rounded-xl p-5 text-center flex flex-col justify-center" style={card}>
                            <div className="text-xs font-medium mb-1" style={{ color: "var(--color-text-secondary)" }}>Estimated capital required</div>
                            <div className="text-xl font-bold" style={{ color: "var(--color-accent)" }}>{report.funding_data.estimated_capital_required || "N/A"}</div>
                        </div>
                        <div className="rounded-xl p-5 col-span-2" style={card}>
                            <h3 className="text-sm font-medium mb-2" style={{ color: "var(--color-text-primary)" }}>Funding readiness</h3>
                            <p className="text-sm" style={{ color: "var(--color-text-secondary)" }}>{report.funding_data.funding_readiness_assessment}</p>
                        </div>
                    </div>
                    {report.funding_data.potential_investors && report.funding_data.potential_investors.length > 0 && (
                        <div className="rounded-xl p-5" style={card}>
                            <h3 className="text-sm font-medium mb-3" style={{ color: "var(--color-text-primary)" }}>Potential investor categories</h3>
                            <div className="flex flex-wrap gap-2">
                                {report.funding_data.potential_investors.map((inv, i) => (
                                    <span
                                        key={i}
                                        className="text-xs px-3 py-1 rounded-full"
                                        style={{
                                            backgroundColor: "rgba(99,102,241,0.08)",
                                            border: "1px solid rgba(99,102,241,0.2)",
                                            color: "#6366f1",
                                        }}
                                    >
                                        {inv}
                                    </span>
                                ))}
                            </div>
                        </div>
                    )}
                </motion.section>
            )}

            {/* Risk Assessment */}
            {report.risk_flags?.length > 0 && (
                <motion.section initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} className="mb-8">
                    <h2 className="text-lg font-semibold mb-4 flex items-center gap-2" style={{ color: "var(--color-text-primary)" }}>
                        <Shield className="w-5 h-5 text-red-500" /> Risk assessment
                    </h2>
                    <div className="space-y-3">
                        {report.risk_flags.map((risk, i) => (
                            <div key={i} className="rounded-xl p-5" style={card}>
                                <div className="flex items-start justify-between mb-2">
                                    <span className="font-medium text-sm" style={{ color: "var(--color-text-primary)" }}>{risk.title}</span>
                                    <span className={`text-xs px-2.5 py-1 rounded-full border font-medium ${SEVERITY_COLORS[risk.severity] || ""}`}>
                                        {risk.severity}
                                    </span>
                                </div>
                                <p className="text-sm mb-2" style={{ color: "var(--color-text-secondary)" }}>{risk.description}</p>
                                <div className="text-xs rounded-lg px-3 py-2" style={{ backgroundColor: "var(--color-canvas)" }}>
                                    <span className="text-emerald-600 dark:text-emerald-400 font-medium">Mitigation: </span>
                                    <span style={{ color: "var(--color-text-primary)" }}>{risk.mitigation}</span>
                                </div>
                            </div>
                        ))}
                    </div>
                </motion.section>
            )}

            {/* Idea Refinement */}
            {report.refinement_suggestions?.length > 0 && (
                <motion.section initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} className="mb-8">
                    <h2 className="text-lg font-semibold mb-4 flex items-center gap-2" style={{ color: "var(--color-text-primary)" }}>
                        <Lightbulb className="w-5 h-5 text-yellow-500" /> Idea refinement
                    </h2>
                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                        {report.refinement_suggestions.map((s, i) => (
                            <div key={i} className="rounded-xl p-5" style={card}>
                                <div className="flex items-center gap-2 mb-2">
                                    <span
                                        className="text-xs px-2 py-0.5 rounded"
                                        style={{ backgroundColor: "var(--color-canvas)", color: "var(--color-text-secondary)" }}
                                    >
                                        {s.category}
                                    </span>
                                    <span className="font-medium text-sm" style={{ color: "var(--color-text-primary)" }}>{s.title}</span>
                                </div>
                                <p className="text-xs mb-2" style={{ color: "var(--color-text-secondary)" }}>{s.description}</p>
                                {s.market_reference && (
                                    <div className="text-xs" style={{ color: "var(--color-accent)" }}>📊 {s.market_reference}</div>
                                )}
                            </div>
                        ))}
                    </div>
                </motion.section>
            )}

            {/* Action Plan */}
            {report.action_plan?.length > 0 && (
                <motion.section initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} className="mb-8">
                    <h2 className="text-lg font-semibold mb-4 flex items-center gap-2" style={{ color: "var(--color-text-primary)" }}>
                        <CheckCheck className="w-5 h-5 text-emerald-500" /> Action plan
                    </h2>
                    <div className="rounded-xl p-6 space-y-3" style={card}>
                        {report.action_plan.map((step, i) => (
                            <div key={i} className="flex items-start gap-3">
                                <div
                                    className="w-7 h-7 rounded-full border flex items-center justify-center text-xs font-bold shrink-0 mt-0.5"
                                    style={{
                                        backgroundColor: "color-mix(in srgb, var(--color-accent) 10%, transparent)",
                                        borderColor: "color-mix(in srgb, var(--color-accent) 30%, transparent)",
                                        color: "var(--color-accent)",
                                    }}
                                >
                                    {i + 1}
                                </div>
                                <p className="text-sm leading-relaxed" style={{ color: "var(--color-text-primary)" }}>{step}</p>
                            </div>
                        ))}
                    </div>
                </motion.section>
            )}

            <TeamCommentsDrawer
                reportId={reportId}
                isOpen={commentsOpen}
                onClose={() => setCommentsOpen(false)}
            />

            <ChatDrawer
                reportId={reportId}
                isOpen={chatOpen}
                onClose={() => setChatOpen(false)}
            />

            {/* Floating Chat Button */}
            <motion.button
                onClick={() => setChatOpen(true)}
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
                className="fixed bottom-8 right-8 text-white p-4 rounded-full shadow-xl flex items-center justify-center z-30"
                style={{ backgroundColor: "var(--color-accent)" }}
            >
                <Bot className="w-6 h-6" />
            </motion.button>
        </div>
    );
}
