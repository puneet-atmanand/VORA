"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { reportsApi } from "@/lib/api";
import { ReportListItem, VERDICT_BG } from "@/types/report";
import { History, Calendar, ArrowRight } from "lucide-react";

export default function HistoryPage() {
    const [reports, setReports] = useState<ReportListItem[]>([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        reportsApi.list().then((r) => { setReports(r.data || []); setLoading(false); }).catch(() => setLoading(false));
    }, []);

    // Group reports by month
    const grouped = reports.reduce((acc, r) => {
        const month = new Date(r.created_at).toLocaleDateString("en-US", { month: "long", year: "numeric" });
        if (!acc[month]) acc[month] = [];
        acc[month].push(r);
        return acc;
    }, {} as Record<string, ReportListItem[]>);

    const card = { backgroundColor: "var(--color-surface)", border: "1px solid var(--color-border)" };

    return (
        <div className="p-8">
            <div className="mb-6">
                <h1 className="text-2xl font-semibold" style={{ color: "var(--color-text-primary)" }}>History</h1>
                <p className="text-sm mt-1" style={{ color: "var(--color-text-secondary)" }}>All your validation history</p>
            </div>

            {loading ? (
                <div className="space-y-3">{[1, 2, 3].map((i) => <div key={i} className="skeleton rounded-xl h-16" />)}</div>
            ) : reports.length === 0 ? (
                <div className="rounded-2xl p-12 text-center" style={card}>
                    <History className="w-10 h-10 mx-auto mb-3" style={{ color: "var(--color-text-secondary)" }} />
                    <p className="text-sm" style={{ color: "var(--color-text-secondary)" }}>No validation history yet</p>
                    <Link href="/dashboard/validate" className="mt-4 inline-block text-sm font-medium" style={{ color: "var(--color-accent)" }}>
                        Start your first validation →
                    </Link>
                </div>
            ) : (
                <div className="space-y-8">
                    {Object.entries(grouped).map(([month, monthReports]) => (
                        <div key={month}>
                            <div className="flex items-center gap-2 mb-3">
                                <Calendar className="w-4 h-4" style={{ color: "var(--color-text-secondary)" }} />
                                <span className="text-sm font-medium" style={{ color: "var(--color-text-secondary)" }}>{month}</span>
                            </div>
                            <div className="space-y-2">
                                {monthReports.map((r) => (
                                    <Link key={r.id} href={`/dashboard/reports/${r.id}`}>
                                        <div
                                            className="rounded-xl px-5 py-3.5 transition-shadow hover:shadow-sm flex items-center justify-between"
                                            style={card}
                                        >
                                            <div>
                                                <div className="font-medium text-sm" style={{ color: "var(--color-text-primary)" }}>{r.startup_name}</div>
                                                <div className="text-xs mt-0.5" style={{ color: "var(--color-text-secondary)" }}>{r.industry} · {new Date(r.created_at).toLocaleDateString()}</div>
                                            </div>
                                            <div className="flex items-center gap-3">
                                                <span className="text-lg font-bold" style={{ color: "var(--color-text-primary)" }}>{r.overall_score}</span>
                                                <span className={`text-xs px-2.5 py-0.5 rounded-full border font-medium ${VERDICT_BG[r.verdict as keyof typeof VERDICT_BG] || ""}`}>
                                                    {r.verdict}
                                                </span>
                                                <ArrowRight className="w-3.5 h-3.5" style={{ color: "var(--color-text-secondary)" }} />
                                            </div>
                                        </div>
                                    </Link>
                                ))}
                            </div>
                        </div>
                    ))}
                </div>
            )}
        </div>
    );
}
