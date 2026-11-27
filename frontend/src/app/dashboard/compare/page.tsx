"use client";
import { useEffect, useState, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useTheme } from "next-themes";
import { reportsApi } from "@/lib/api";
import { ReportListItem, ReportData, VERDICT_COLORS, VERDICT_BG, SEVERITY_COLORS } from "@/types/report";
import {
    GitCompare, ChevronDown, Check, TrendingUp, AlertTriangle,
    Shield, ArrowRight, Target, DollarSign, Lightbulb
} from "lucide-react";
import {
    RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
    ResponsiveContainer, Tooltip
} from "recharts";
import Link from "next/link";
import useSWR from "swr";

const SCORE_DIMS = [
    { key: "market_size", label: "Market Size" },
    { key: "competition", label: "Competition" },
    { key: "revenue_model", label: "Revenue Model" },
    { key: "risk_profile", label: "Risk Profile" },
    { key: "funding_readiness", label: "Funding" },
    { key: "idea_clarity", label: "Clarity" },
    { key: "differentiation", label: "Differentiation" }
];

export default function ComparePage() {
    const { resolvedTheme } = useTheme();
    const isDark = resolvedTheme === "dark";
    const gridColor  = isDark ? "#2C2E33" : "#E2E4E9";
    const tickColor  = isDark ? "#9CA3AF" : "#6B7280";
    const tooltipStyle = {
        backgroundColor: isDark ? "#1B1C20" : "#FFFFFF",
        border: `1px solid ${isDark ? "#2C2E33" : "#E2E4E9"}`,
        borderRadius: 12,
        fontSize: 12,
        color: isDark ? "#F2F3F5" : "#111318",
    };

    const [loading, setLoading] = useState(true);
    const [reports, setReports] = useState<ReportListItem[]>([]);

    const [id1, setId1] = useState<string>("");
    const [id2, setId2] = useState<string>("");

    const [report1, setReport1] = useState<ReportData | null>(null);
    const [report2, setReport2] = useState<ReportData | null>(null);
    const [loadingDetails, setLoadingDetails] = useState(false);

    // Dropdown state
    const [open1, setOpen1] = useState(false);
    const [open2, setOpen2] = useState(false);

    // Close dropdowns on outside click
    const dd1Ref = useRef<HTMLDivElement>(null);
    const dd2Ref = useRef<HTMLDivElement>(null);

    useEffect(() => {
        const handleClickOutside = (e: MouseEvent) => {
            if (dd1Ref.current && !dd1Ref.current.contains(e.target as Node)) setOpen1(false);
            if (dd2Ref.current && !dd2Ref.current.contains(e.target as Node)) setOpen2(false);
        };
        document.addEventListener("mousedown", handleClickOutside);
        return () => document.removeEventListener("mousedown", handleClickOutside);
    }, []);

    useEffect(() => {
        reportsApi.list().then(res => {
            setReports(res.data);
            setLoading(false);

            // Auto-select first two if available
            if (res.data.length >= 2) {
                setId1(res.data[0].id);
                setId2(res.data[1].id);
            }
        }).catch(() => setLoading(false));
    }, []);

    useEffect(() => {
        if (!id1 || !id2) return;
        let isMounted = true;
        setLoadingDetails(true);

        Promise.all([
            reportsApi.get(id1).catch(() => ({ data: null })),
            reportsApi.get(id2).catch(() => ({ data: null })),
        ]).then(([res1, res2]) => {
            if (isMounted) {
                setReport1(res1.data);
                setReport2(res2.data);
                setLoadingDetails(false);
            }
        });

        return () => { isMounted = false; };
    }, [id1, id2]);

    if (loading) {
        return (
            <div className="p-8 max-w-6xl mx-auto">
                <div className="skeleton h-8 w-48 mb-2 rounded" />
                <div className="skeleton h-4 w-72 mb-8 rounded" />
                <div className="grid grid-cols-2 gap-8 mb-8">
                    <div className="skeleton h-20 rounded-2xl" />
                    <div className="skeleton h-20 rounded-2xl" />
                </div>
                <div className="skeleton h-[420px] rounded-3xl" />
            </div>
        );
    }

    if (reports.length < 2) {
        return (
            <div className="flex flex-col items-center justify-center min-h-[70vh] max-w-md mx-auto text-center">
                <div className="w-16 h-16 bg-[color:var(--color-canvas)]  rounded-full flex items-center justify-center mb-6">
                    <GitCompare className="w-8 h-8 text-[color:var(--color-text-secondary)]" />
                </div>
                <h1 className="text-2xl font-bold text-[color:var(--color-text-primary)] mb-2">Not Enough Reports</h1>
                <p className="text-[color:var(--color-text-secondary)] mb-8">
                    You need at least 2 completed validation reports to compare startup ideas.
                    Head over to the validation tool to generate your next report!
                </p>
                <Link
                    href="/dashboard/validate"
                    className="bg-[color:var(--color-accent)] hover:opacity-90 text-white px-6 py-3 rounded-xl font-medium transition-colors flex items-center gap-2"
                >
                    Validate New Startup <ArrowRight className="w-4 h-4" />
                </Link>
            </div>
        );
    }

    const c1 = "#7c3aed"; // VORA Purple
    const c2 = "#06b6d4"; // Cyan for contrast
    const c1bg = "bg-purple-500/10 border-purple-500/20";
    const c2bg = "bg-cyan-500/10 border-cyan-500/20";

    // Radar Data
    const radarData = SCORE_DIMS.map(dim => {
        const item: any = { subject: dim.label };
        if (report1?.score_breakdown) item.startup1 = (report1.score_breakdown as any)[dim.key] || 0;
        if (report2?.score_breakdown) item.startup2 = (report2.score_breakdown as any)[dim.key] || 0;
        return item;
    });

    const CustomSelect = ({
        selectedId,
        onChange,
        isOpen,
        setIsOpen,
        label,
        color,
        containerRef
    }: any) => {
        const selected = reports.find(r => r.id === selectedId);
        return (
            <div className="relative w-full" ref={containerRef}>
                <label className="block text-xs font-medium text-[color:var(--color-text-secondary)] uppercase tracking-widest mb-2 px-1">
                    {label}
                </label>
                <button
                    onClick={() => setIsOpen(!isOpen)}
                    className="w-full bg-[color:var(--color-surface)] border border-[color:var(--color-border)] hover:border-[color:var(--color-text-secondary)] rounded-2xl p-4 flex items-center justify-between transition-colors text-left group"
                >
                    <div className="flex flex-col min-w-0">
                        <span className="text-lg font-bold text-[color:var(--color-text-primary)] truncate max-w-full transition-colors">
                            {selected?.startup_name || "Select Startup"}
                        </span>
                        <div className="flex items-center gap-2 mt-1">
                            {selected && (
                                <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${VERDICT_BG[selected.verdict as keyof typeof VERDICT_BG]}`}>
                                    {selected.verdict} · {selected.overall_score}/100
                                </span>
                            )}
                        </div>
                    </div>
                    <div className={`p-2 rounded-xl transition-colors ${isOpen ? 'bg-[color:var(--color-canvas)] text-[color:var(--color-text-primary)]' : 'bg-[color:var(--color-surface)] text-[color:var(--color-text-secondary)] group-hover:bg-[color:var(--color-canvas)] group-hover:text-[color:var(--color-text-primary)]'}`}>
                        <ChevronDown className={`w-5 h-5 transition-transform duration-200 ${isOpen ? 'rotate-180' : ''}`} />
                    </div>
                </button>

                <AnimatePresence>
                    {isOpen && (
                        <motion.div
                            initial={{ opacity: 0, y: 10, scale: 0.95 }}
                            animate={{ opacity: 1, y: 0, scale: 1 }}
                            exit={{ opacity: 0, scale: 0.95, transition: { duration: 0.1 } }}
                            className="absolute top-full left-0 w-full mt-2 bg-[color:var(--color-surface)] border border-[color:var(--color-border)] rounded-2xl shadow-2xl z-50 overflow-hidden"
                        >
                            <div className="max-h-[300px] overflow-y-auto p-2 space-y-1 custom-scrollbar">
                                {reports.map(r => {
                                    const isSelected = r.id === selectedId;
                                    const isPickedByOther = r.id === (label === "Startup A" ? id2 : id1);

                                    if (isPickedByOther) return null; // Don't let them pick the same for both

                                    return (
                                        <button
                                            key={r.id}
                                            onClick={() => { onChange(r.id); setIsOpen(false); }}
                                            className={`w-full text-left p-3 rounded-xl flex items-center justify-between transition-all ${isSelected ? 'bg-[color:var(--color-canvas)]' : 'hover:bg-[color:var(--color-canvas)]'
                                                }`}
                                        >
                                            <div className="min-w-0 pr-4">
                                                <div className="font-semibold text-[color:var(--color-text-primary)] truncate">{r.startup_name}</div>
                                                <div className="text-xs text-[color:var(--color-text-secondary)] mt-1 truncate">
                                                    {r.industry} · {new Date(r.created_at).toLocaleDateString()}
                                                </div>
                                            </div>
                                            <div className="flex flex-col items-end shrink-0">
                                                <div className="text-sm font-bold" style={{ color: VERDICT_COLORS[r.verdict as keyof typeof VERDICT_COLORS] }}>
                                                    {r.overall_score}
                                                </div>
                                                <div className="text-[10px] text-[color:var(--color-text-secondary)]">{r.verdict}</div>
                                            </div>
                                        </button>
                                    );
                                })}
                            </div>
                        </motion.div>
                    )}
                </AnimatePresence>
            </div>
        );
    };

    return (
        <div className="p-8 max-w-6xl mx-auto min-h-screen">
            <div className="mb-8 flex items-center gap-3">
                <div className="p-3 bg-vora-500/10 rounded-xl">
                    <GitCompare className="w-6 h-6 text-[color:var(--color-accent)]" />
                </div>
                <div>
                    <h1 className="text-2xl font-bold text-[color:var(--color-text-primary)]">Compare Ideas</h1>
                    <p className="text-[color:var(--color-text-secondary)] text-sm">Stack two startup concepts side-by-side to find the winner.</p>
                </div>
            </div>

            {/* Selection Header */}
            <div className="grid grid-cols-2 gap-8 mb-8 relative z-40">
                <CustomSelect
                    label="Startup A"
                    selectedId={id1}
                    onChange={setId1}
                    isOpen={open1}
                    setIsOpen={setOpen1}
                    color={c1}
                    containerRef={dd1Ref}
                />
                <CustomSelect
                    label="Startup B"
                    selectedId={id2}
                    onChange={setId2}
                    isOpen={open2}
                    setIsOpen={setOpen2}
                    color={c2}
                    containerRef={dd2Ref}
                />
            </div>

            {loadingDetails ? (
                <div className="space-y-8">
                    {/* Radar skeleton */}
                    <div className="skeleton rounded-3xl h-[420px]" />
                    {/* Columns skeleton */}
                    <div className="grid grid-cols-2 gap-8">
                        <div className="skeleton rounded-2xl h-64" />
                        <div className="skeleton rounded-2xl h-64" />
                    </div>
                </div>
            ) : report1 && report2 ? (
                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="space-y-8"
                >
                    {/* Score Matrix & Radar */}
                    <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                        {/* Radar Chart center-stage spanning full width or mixed layout */}
                        <div className="lg:col-span-3 bg-[color:var(--color-surface)] border border-[color:var(--color-border)] rounded-3xl p-8">
                            <h2 className="text-lg font-bold text-[color:var(--color-text-primary)] mb-6 text-center">Score Profile Overlay</h2>
                            <motion.div
                                className="h-[350px] w-full"
                                initial={{ opacity: 0, scale: 0.95 }}
                                animate={{ opacity: 1, scale: 1 }}
                                transition={{ duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
                            >
                                <ResponsiveContainer width="100%" height="100%">
                                    <RadarChart data={radarData} margin={{ top: 20, right: 30, bottom: 20, left: 30 }}>
                                        <PolarGrid stroke={gridColor} />
                                        <PolarAngleAxis dataKey="subject" tick={{ fill: tickColor, fontSize: 12 }} />
                                        <PolarRadiusAxis domain={[0, 25]} tick={false} axisLine={false} />
                                        <Tooltip
                                            contentStyle={tooltipStyle}
                                            itemStyle={{ color: isDark ? "#F2F3F5" : "#111318" }}
                                        />
                                        {/* Startup A — higher opacity so it reads over the overlap */}
                                        <Radar name={report1.startup_name} dataKey="startup1" stroke={c1} fill={c1} fillOpacity={0.35} strokeWidth={2} />
                                        {/* Startup B — slightly lower opacity so overlap area shows both */}
                                        <Radar name={report2.startup_name} dataKey="startup2" stroke={c2} fill={c2} fillOpacity={0.25} strokeWidth={2} />
                                    </RadarChart>
                                </ResponsiveContainer>
                            </motion.div>
                            <div className="flex justify-center gap-8 mt-4">
                                <div className="flex items-center gap-2">
                                    <div className="w-3 h-3 rounded-full" style={{ backgroundColor: c1 }} />
                                    <span className="text-sm font-medium text-[color:var(--color-text-primary)]">{report1.startup_name}</span>
                                </div>
                                <div className="flex items-center gap-2">
                                    <div className="w-3 h-3 rounded-full" style={{ backgroundColor: c2 }} />
                                    <span className="text-sm font-medium text-[color:var(--color-text-primary)]">{report2.startup_name}</span>
                                </div>
                            </div>
                        </div>
                    </div>

                    {/* Direct Comparison Columns */}
                    <div className="grid grid-cols-2 gap-8">
                        {/* Startup A Column */}
                        <div className="bg-[color:var(--color-surface)] border border-[color:var(--color-border)] rounded-2xl p-6 border-t-2" style={{ borderTopColor: c1 }}>
                            <div className="space-y-6">
                                {/* Core Metrics */}
                                <div>
                                    <h3 className="text-xs font-bold text-[color:var(--color-text-secondary)]  mb-3">Snapshot</h3>
                                    <div className="grid grid-cols-2 gap-3">
                                        <div className="bg-[color:var(--color-canvas)] rounded-xl p-3 border border-[color:var(--color-border)]">
                                            <div className="text-[10px] text-[color:var(--color-text-secondary)] mb-1">Total Market (TAM)</div>
                                            <div className="text-sm font-bold text-[color:var(--color-text-primary)] truncate" title={report1.market_data?.tam}>{report1.market_data?.tam || "N/A"}</div>
                                        </div>
                                        <div className="bg-[color:var(--color-canvas)] rounded-xl p-3 border border-[color:var(--color-border)]">
                                            <div className="text-[10px] text-[color:var(--color-text-secondary)] mb-1">Capital Required</div>
                                            <div className="text-sm font-bold text-[color:var(--color-text-primary)] truncate" title={report1.funding_data?.estimated_capital_required}>{report1.funding_data?.estimated_capital_required || "N/A"}</div>
                                        </div>
                                    </div>
                                </div>

                                {/* SWOT Strengths */}
                                <div>
                                    <h3 className="text-xs font-bold text-[color:var(--color-text-secondary)]  mb-3 flex items-center gap-1">
                                        <TrendingUp className="w-3.5 h-3.5 text-emerald-500" /> Top Strengths
                                    </h3>
                                    <ul className="space-y-2">
                                        {report1.swot_data?.strengths?.slice(0, 3).map((item, i) => (
                                            <li key={i} className="text-sm text-[color:var(--color-text-primary)] flex items-start gap-2">
                                                <Check className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
                                                <span className="leading-snug">{item}</span>
                                            </li>
                                        ))}
                                    </ul>
                                </div>

                                {/* Top Risks */}
                                <div>
                                    <h3 className="text-xs font-bold text-[color:var(--color-text-secondary)]  mb-3 flex items-center gap-1">
                                        <AlertTriangle className="w-3.5 h-3.5 text-amber-500" /> Key Weaknesses & Risks
                                    </h3>
                                    <ul className="space-y-2">
                                        {report1.swot_data?.weaknesses?.slice(0, 2).map((item, i) => (
                                            <li key={i} className="text-sm text-[color:var(--color-text-secondary)] flex items-start gap-2">
                                                <span className="text-amber-500 shrink-0 mt-0.5">•</span>
                                                <span className="leading-snug">{item}</span>
                                            </li>
                                        ))}
                                        {report1.risk_flags?.slice(0, 1).map((risk, i) => (
                                            <li key={`risk-${i}`} className="text-sm text-[color:var(--color-text-secondary)] flex items-start gap-2">
                                                <span className="text-red-500 shrink-0 mt-0.5">•</span>
                                                <span className="leading-snug">
                                                    <span className="text-red-400 font-medium">{risk.title}:</span> {risk.description}
                                                </span>
                                            </li>
                                        ))}
                                    </ul>
                                </div>
                            </div>
                        </div>

                        {/* Startup B Column */}
                        <div className="bg-[color:var(--color-surface)] border border-[color:var(--color-border)] rounded-2xl p-6 border-t-2" style={{ borderTopColor: c2 }}>
                            <div className="space-y-6">
                                {/* Core Metrics */}
                                <div>
                                    <h3 className="text-xs font-bold text-[color:var(--color-text-secondary)]  mb-3">Snapshot</h3>
                                    <div className="grid grid-cols-2 gap-3">
                                        <div className="bg-[color:var(--color-canvas)] rounded-xl p-3 border border-[color:var(--color-border)]">
                                            <div className="text-[10px] text-[color:var(--color-text-secondary)] mb-1">Total Market (TAM)</div>
                                            <div className="text-sm font-bold text-[color:var(--color-text-primary)] truncate" title={report2.market_data?.tam}>{report2.market_data?.tam || "N/A"}</div>
                                        </div>
                                        <div className="bg-[color:var(--color-canvas)] rounded-xl p-3 border border-[color:var(--color-border)]">
                                            <div className="text-[10px] text-[color:var(--color-text-secondary)] mb-1">Capital Required</div>
                                            <div className="text-sm font-bold text-[color:var(--color-text-primary)] truncate" title={report2.funding_data?.estimated_capital_required}>{report2.funding_data?.estimated_capital_required || "N/A"}</div>
                                        </div>
                                    </div>
                                </div>

                                {/* SWOT Strengths */}
                                <div>
                                    <h3 className="text-xs font-bold text-[color:var(--color-text-secondary)]  mb-3 flex items-center gap-1">
                                        <TrendingUp className="w-3.5 h-3.5 text-emerald-500" /> Top Strengths
                                    </h3>
                                    <ul className="space-y-2">
                                        {report2.swot_data?.strengths?.slice(0, 3).map((item, i) => (
                                            <li key={i} className="text-sm text-[color:var(--color-text-primary)] flex items-start gap-2">
                                                <Check className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
                                                <span className="leading-snug">{item}</span>
                                            </li>
                                        ))}
                                    </ul>
                                </div>

                                {/* Top Risks */}
                                <div>
                                    <h3 className="text-xs font-bold text-[color:var(--color-text-secondary)]  mb-3 flex items-center gap-1">
                                        <AlertTriangle className="w-3.5 h-3.5 text-amber-500" /> Key Weaknesses & Risks
                                    </h3>
                                    <ul className="space-y-2">
                                        {report2.swot_data?.weaknesses?.slice(0, 2).map((item, i) => (
                                            <li key={i} className="text-sm text-[color:var(--color-text-secondary)] flex items-start gap-2">
                                                <span className="text-amber-500 shrink-0 mt-0.5">•</span>
                                                <span className="leading-snug">{item}</span>
                                            </li>
                                        ))}
                                        {report2.risk_flags?.slice(0, 1).map((risk, i) => (
                                            <li key={`risk-${i}`} className="text-sm text-[color:var(--color-text-secondary)] flex items-start gap-2">
                                                <span className="text-red-500 shrink-0 mt-0.5">•</span>
                                                <span className="leading-snug">
                                                    <span className="text-red-400 font-medium">{risk.title}:</span> {risk.description}
                                                </span>
                                            </li>
                                        ))}
                                    </ul>
                                </div>
                            </div>
                        </div>
                    </div>
                </motion.div>
            ) : null}
        </div>
    );
}
