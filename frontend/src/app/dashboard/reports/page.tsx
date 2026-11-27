"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { reportsApi } from "@/lib/api";
import { ReportListItem, VERDICT_BG } from "@/types/report";
import { FileText, Search, ArrowRight, Star } from "lucide-react";

export default function ReportsPage() {
    const [reports, setReports] = useState<ReportListItem[]>([]);
    const [loading, setLoading] = useState(true);
    const [search, setSearch] = useState("");
    const [starredOnly, setStarredOnly] = useState(false);

    useEffect(() => {
        reportsApi.list().then((r) => { setReports(r.data || []); setLoading(false); }).catch(() => setLoading(false));
    }, []);

    const filtered = reports.filter((r) => {
        const matchesSearch = r.startup_name.toLowerCase().includes(search.toLowerCase()) ||
            r.industry.toLowerCase().includes(search.toLowerCase());
        const matchesStarred = starredOnly ? r.is_starred : true;
        return matchesSearch && matchesStarred;
    });

    const toggleStar = async (e: React.MouseEvent, id: string) => {
        e.preventDefault();
        e.stopPropagation();
        setReports(prev => prev.map(r => r.id === id ? { ...r, is_starred: !r.is_starred } : r));
        try {
            await reportsApi.toggleStar(id);
        } catch (error) {
            setReports(prev => prev.map(r => r.id === id ? { ...r, is_starred: !r.is_starred } : r));
        }
    };

    return (
        <div className="p-8">
            <div className="flex items-center justify-between mb-6">
                <div>
                    <h1 className="text-2xl font-semibold" style={{ color: "var(--color-text-primary)" }}>Reports</h1>
                    <p className="text-sm mt-1" style={{ color: "var(--color-text-secondary)" }}>
                        {reports.length} validation{reports.length !== 1 ? "s" : ""}
                    </p>
                </div>
                <Link
                    href="/dashboard/validate"
                    className="flex items-center gap-2 text-white px-4 py-2 rounded-lg text-sm font-medium transition-opacity hover:opacity-90"
                    style={{ backgroundColor: "var(--color-accent)" }}
                >
                    + New validation
                </Link>
            </div>

            {/* Search */}
            <div className="flex items-center gap-4 mb-6">
                <div className="relative flex-1">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4" style={{ color: "var(--color-text-secondary)" }} />
                    <input
                        placeholder="Search by startup name or industry..."
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                        className="w-full rounded-lg pl-10 pr-4 py-2.5 text-sm outline-none transition-all"
                        style={{
                            backgroundColor: "var(--color-surface)",
                            border: "1px solid var(--color-border)",
                            color: "var(--color-text-primary)",
                        }}
                        onFocus={e => (e.target.style.borderColor = "var(--color-accent)")}
                        onBlur={e => (e.target.style.borderColor = "var(--color-border)")}
                    />
                </div>
                <button
                    onClick={() => setStarredOnly(!starredOnly)}
                    className="flex items-center gap-2 px-4 py-2.5 rounded-lg border text-sm font-medium transition-colors"
                    style={starredOnly ? {
                        backgroundColor: "rgba(234,179,8,0.08)",
                        borderColor: "rgba(234,179,8,0.4)",
                        color: "#ca8a04",
                    } : {
                        backgroundColor: "var(--color-surface)",
                        borderColor: "var(--color-border)",
                        color: "var(--color-text-secondary)",
                    }}
                >
                    <Star className={`w-4 h-4 ${starredOnly ? "fill-yellow-500 text-yellow-500" : ""}`} />
                    Starred only
                </button>
            </div>

            {loading ? (
                <div className="space-y-3">
                    {[1, 2, 3, 4].map((i) => <div key={i} className="skeleton rounded-xl h-20" />)}
                </div>
            ) : filtered.length === 0 ? (
                <div
                    className="rounded-xl p-12 text-center"
                    style={{ backgroundColor: "var(--color-surface)", border: "1px solid var(--color-border)" }}
                >
                    <FileText className="w-10 h-10 mx-auto mb-3" style={{ color: "var(--color-text-secondary)" }} />
                    <p className="text-sm" style={{ color: "var(--color-text-secondary)" }}>
                        {search ? "No matching reports" : "No reports yet"}
                    </p>
                </div>
            ) : (
                <div className="space-y-3">
                    {filtered.map((r) => (
                        <Link key={r.id} href={`/dashboard/reports/${r.id}`}>
                            <div
                                className="rounded-xl px-6 py-4 transition-shadow hover:shadow-sm flex items-center justify-between"
                                style={{
                                    backgroundColor: "var(--color-surface)",
                                    border: "1px solid var(--color-border)",
                                }}
                            >
                                <div className="flex items-center gap-4">
                                    <div
                                        className="w-10 h-10 rounded-lg flex items-center justify-center shrink-0"
                                        style={{ backgroundColor: "color-mix(in srgb, var(--color-accent) 10%, transparent)" }}
                                    >
                                        <FileText className="w-5 h-5" style={{ color: "var(--color-accent)" }} />
                                    </div>
                                    <div>
                                        <div className="text-sm font-medium" style={{ color: "var(--color-text-primary)" }}>
                                            {r.startup_name}
                                        </div>
                                        <div className="text-xs mt-0.5" style={{ color: "var(--color-text-secondary)" }}>
                                            {r.industry} · {new Date(r.created_at).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" })}
                                        </div>
                                    </div>
                                </div>
                                <div className="flex items-center gap-4">
                                    <div className="text-xl font-bold" style={{ color: "var(--color-text-primary)" }}>
                                        {r.overall_score}<span className="text-sm font-normal" style={{ color: "var(--color-text-secondary)" }}>/100</span>
                                    </div>
                                    <span className={`text-xs px-3 py-1 rounded-full border font-medium ${VERDICT_BG[r.verdict as keyof typeof VERDICT_BG] || ""}`}>
                                        {r.verdict}
                                    </span>
                                    <div className="w-px h-6 mx-1" style={{ backgroundColor: "var(--color-border)" }} />
                                    <button
                                        onClick={(e) => toggleStar(e, r.id)}
                                        className="p-2 rounded-full transition-colors"
                                        style={{ color: r.is_starred ? undefined : "var(--color-text-secondary)" }}
                                    >
                                        <Star className={`w-5 h-5 transition-colors ${r.is_starred ? "fill-yellow-500 text-yellow-500" : ""}`} />
                                    </button>
                                    <ArrowRight className="w-4 h-4 ml-1" style={{ color: "var(--color-text-secondary)" }} />
                                </div>
                            </div>
                        </Link>
                    ))}
                </div>
            )}
        </div>
    );
}
