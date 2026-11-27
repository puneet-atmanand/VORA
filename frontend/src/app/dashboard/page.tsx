"use client";
import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import Link from "next/link";
import { useAuth } from "@/lib/auth-context";
import { reportsApi } from "@/lib/api";
import { ReportListItem, VERDICT_BG } from "@/types/report";
import { Plus, FileText, TrendingUp, Zap, ArrowRight } from "lucide-react";
import { useCountUp } from "@/lib/useCountUp";
import { useDynamicGreeting } from "@/lib/greeting";

export default function DashboardHome() {
    const { user } = useAuth();
    const greeting = useDynamicGreeting();
    const [reports, setReports] = useState<ReportListItem[]>([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        reportsApi.list().then((r) => {
            setReports(r.data || []);
            setLoading(false);
        }).catch(() => setLoading(false));
    }, []);

    const latest = reports[0];
    const avgScore = reports.length > 0 ? Math.round(reports.reduce((s, r) => s + r.overall_score, 0) / reports.length) : 0;

    // Count-up for numeric stat cards (only when data is loaded)
    const countTotal = useCountUp(reports.length, 700, !loading);
    const countAvg   = useCountUp(avgScore, 750, !loading);

    const statCards = [
        { label: "Total validations", value: countTotal, isNum: true, icon: FileText },
        { label: "Average viability score", value: avgScore ? countAvg : null, suffix: "/100", isNum: true, icon: TrendingUp },
        { label: "Latest verdict", value: latest?.verdict || null, isNum: false, icon: Zap },
    ];

    return (
        <div className="p-8">
            {/* Greeting */}
            <div className="mb-8">
                <h1
                    className="text-2xl font-semibold"
                    style={{ color: "var(--color-text-primary)" }}
                    suppressHydrationWarning
                >
                    {greeting}, {user?.name?.split(" ")[0] || "Founder"} 👋
                </h1>
                <p className="text-sm mt-1" style={{ color: "var(--color-text-secondary)" }}>Your startup validation dashboard</p>
            </div>

            {/* Stats */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-5 mb-8">
                {statCards.map((stat, i) => (
                    <motion.div
                        key={stat.label}
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: i * 0.1 }}
                        className="rounded-xl p-5 transition-shadow hover:shadow-sm"
                        style={{
                            backgroundColor: "var(--color-surface)",
                            border: "1px solid var(--color-border)",
                        }}
                    >
                        <div className="flex items-center justify-between mb-3">
                            <span className="text-xs font-medium" style={{ color: "var(--color-text-secondary)" }}>{stat.label}</span>
                            <div
                                className="w-8 h-8 rounded-lg flex items-center justify-center"
                                style={{ backgroundColor: "color-mix(in srgb, var(--color-accent) 10%, transparent)" }}
                            >
                                <stat.icon className="w-4 h-4" style={{ color: "var(--color-accent)" }} />
                            </div>
                        </div>
                        <div className="text-3xl font-bold font-mono tracking-tight" style={{ color: "var(--color-text-primary)" }}>
                            {loading ? (
                                <div className="skeleton h-9 w-16 rounded" />
                            ) : stat.isNum && stat.value !== null ? (
                                <>{stat.value}{stat.suffix ?? ""}</>
                            ) : (
                                <span style={{ fontFamily: "Inter, system-ui, sans-serif" }}>{stat.value ?? "—"}</span>
                            )}
                        </div>
                    </motion.div>
                ))}
            </div>

            {/* CTA */}
            <Link
                href="/dashboard/validate"
                className="flex items-center justify-between rounded-xl p-6 mb-8 transition-shadow hover:shadow-sm group"
                style={{
                    backgroundColor: "var(--color-surface)",
                    border: "1px solid var(--color-border)",
                }}
            >
                <div>
                    <h2 className="text-base font-semibold mb-1" style={{ color: "var(--color-text-primary)" }}>Validate a new startup idea</h2>
                    <p className="text-sm" style={{ color: "var(--color-text-secondary)" }}>Launch 9 AI agents to analyze your startup in minutes</p>
                </div>
                <div className="flex items-center gap-3">
                    <div
                        className="w-10 h-10 rounded-lg flex items-center justify-center transition-opacity group-hover:opacity-80"
                        style={{ backgroundColor: "color-mix(in srgb, var(--color-accent) 12%, transparent)" }}
                    >
                        <Plus className="w-5 h-5" style={{ color: "var(--color-accent)" }} />
                    </div>
                    <ArrowRight className="w-4 h-4" style={{ color: "var(--color-text-secondary)" }} />
                </div>
            </Link>

            {/* Recent Reports */}
            <div>
                <div className="flex items-center justify-between mb-4">
                    <h2 className="text-lg font-semibold" style={{ color: "var(--color-text-primary)" }}>Recent reports</h2>
                    <Link href="/dashboard/reports" className="text-sm font-medium" style={{ color: "var(--color-accent)" }}>View all →</Link>
                </div>

                {loading ? (
                    <div className="space-y-3">
                        {[1, 2, 3].map((i) => (
                            <div key={i} className="skeleton rounded-xl h-16" />
                        ))}
                    </div>
                ) : reports.length === 0 ? (
                    <div
                        className="rounded-xl p-12 text-center"
                        style={{ backgroundColor: "var(--color-surface)", border: "1px solid var(--color-border)" }}
                    >
                        <FileText className="w-10 h-10 mx-auto mb-3" style={{ color: "var(--color-text-secondary)" }} />
                        <p className="text-sm" style={{ color: "var(--color-text-secondary)" }}>No validations yet</p>
                        <Link href="/dashboard/validate" className="mt-4 inline-block text-sm font-medium" style={{ color: "var(--color-accent)" }}>
                            Run your first validation →
                        </Link>
                    </div>
                ) : (
                    <div className="space-y-3">
                        {reports.slice(0, 5).map((r) => (
                            <Link key={r.id} href={`/dashboard/reports/${r.id}`}>
                                <div
                                    className="rounded-xl px-5 py-4 transition-shadow hover:shadow-sm flex items-center justify-between"
                                    style={{
                                        backgroundColor: "var(--color-surface)",
                                        border: "1px solid var(--color-border)",
                                    }}
                                >
                                    <div>
                                        <div className="text-sm font-medium" style={{ color: "var(--color-text-primary)" }}>{r.startup_name}</div>
                                        <div className="text-xs mt-0.5" style={{ color: "var(--color-text-secondary)" }}>
                                            {r.industry} · {new Date(r.created_at).toLocaleDateString()}
                                        </div>
                                    </div>
                                    <div className="flex items-center gap-3">
                                        <div className="text-xl font-bold font-mono tracking-tight" style={{ color: "var(--color-text-primary)" }}>{r.overall_score}</div>
                                        <span className={`text-xs px-2.5 py-1 rounded-full border font-medium ${VERDICT_BG[r.verdict as keyof typeof VERDICT_BG] || ""}`}>
                                            {r.verdict}
                                        </span>
                                        <ArrowRight className="w-4 h-4" style={{ color: "var(--color-text-secondary)" }} />
                                    </div>
                                </div>
                            </Link>
                        ))}
                    </div>
                )}
            </div>
        </div>
    );
}
