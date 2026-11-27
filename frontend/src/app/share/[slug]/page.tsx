"use client";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { shareApi } from "@/lib/api";
import { ReportData, VERDICT_BG } from "@/types/report";
import { Download, Globe, FileText } from "lucide-react";
import { VoraLogo } from "@/components/ui/VoraLogo";
import Link from "next/link";

export default function SharedReportPage() {
    const params = useParams();
    const slug = params?.slug as string;
    const [report, setReport] = useState<any>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(false);

    useEffect(() => {
        if (!slug) return;
        shareApi.getPublicReport(slug).then((r) => { setReport(r.data); setLoading(false); }).catch(() => { setError(true); setLoading(false); });
    }, [slug]);

    const handleDownload = async () => {
        try {
            const res = await shareApi.downloadPdf(slug);
            const url = URL.createObjectURL(new Blob([res.data]));
            const a = document.createElement("a");
            a.href = url; a.download = `VORA_${slug}.pdf`; a.click();
        } catch { }
    };

    if (loading) return (
        <div className="min-h-screen flex items-center justify-center" style={{ backgroundColor: "var(--color-canvas)" }}>
            <div className="w-8 h-8 border-2 rounded-full animate-spin" style={{ borderColor: "var(--color-border)", borderTopColor: "var(--color-accent)" }} />
        </div>
    );

    if (error || !report) return (
        <div className="min-h-screen flex flex-col items-center justify-center gap-4" style={{ backgroundColor: "var(--color-canvas)" }}>
            <Globe className="w-12 h-12" style={{ color: "var(--color-text-secondary)" }} />
            <p className="text-lg font-medium" style={{ color: "var(--color-text-primary)" }}>Report not found or link expired</p>
            <Link href="/" className="text-sm font-medium transition-colors" style={{ color: "var(--color-accent)" }}>← Back to VORA</Link>
        </div>
    );

    return (
        <div className="min-h-screen" style={{ backgroundColor: "var(--color-canvas)", color: "var(--color-text-primary)" }}>
            <nav
                className="px-8 py-4 flex items-center justify-between border-b"
                style={{
                    backgroundColor: "var(--color-surface)",
                    borderColor: "var(--color-border)",
                }}
            >
                <Link href="/" className="flex items-center gap-2.5 group" aria-label="VORA Homepage">
                    <div className="transition-transform duration-300 group-hover:scale-105 flex items-center">
                        <VoraLogo className="w-7 h-7" />
                    </div>
                    <span className="font-bold font-editorial text-lg tracking-tight" style={{ color: "var(--color-text-primary)" }}>VORA</span>
                </Link>
                <div className="flex items-center gap-3">
                    <span className="text-xs" style={{ color: "var(--color-text-secondary)" }}>Shared validation report</span>
                    <button
                        onClick={handleDownload}
                        className="flex items-center gap-1.5 text-white text-xs font-medium px-3 py-1.5 rounded-lg transition-opacity hover:opacity-90"
                        style={{ backgroundColor: "var(--color-accent)" }}
                    >
                        <Download className="w-3.5 h-3.5" /> Download PDF
                    </button>
                </div>
            </nav>

            <div className="max-w-4xl mx-auto px-8 py-10">
                <div className="mb-8 text-center">
                    <h1 className="text-2xl sm:text-3xl font-semibold mb-2" style={{ color: "var(--color-text-primary)" }}>{report.startup_name}</h1>
                    <p className="text-sm" style={{ color: "var(--color-text-secondary)" }}>{report.industry} · {report.target_country}</p>
                    <div className="mt-4 inline-flex items-center gap-3">
                        <span className="text-4xl font-bold" style={{ color: "var(--color-text-primary)" }}>{report.overall_score}</span>
                        <span className="text-sm" style={{ color: "var(--color-text-secondary)" }}>/100</span>
                        <span className={`text-xs px-3 py-1 rounded-full border font-semibold ${VERDICT_BG[report.verdict as keyof typeof VERDICT_BG] || ""}`}>
                            {report.verdict}
                        </span>
                    </div>
                </div>

                {report.executive_summary && (
                    <div
                        className="rounded-xl p-6 mb-6 border"
                        style={{
                            backgroundColor: "var(--color-surface)",
                            borderColor: "var(--color-border)",
                        }}
                    >
                        <h2 className="text-xs font-medium mb-3" style={{ color: "var(--color-text-secondary)" }}>Executive summary</h2>
                        <p className="text-sm leading-relaxed" style={{ color: "var(--color-text-primary)" }}>{report.executive_summary}</p>
                    </div>
                )}

                {report.market_data && (
                    <div
                        className="rounded-xl p-6 mb-6 border"
                        style={{
                            backgroundColor: "var(--color-surface)",
                            borderColor: "var(--color-border)",
                        }}
                    >
                        <h2 className="font-semibold text-sm mb-4" style={{ color: "var(--color-text-primary)" }}>Market analysis</h2>
                        <div className="grid grid-cols-3 gap-4 text-center">
                            {["tam", "sam", "som"].map((key) => (
                                <div
                                    key={key}
                                    className="rounded-xl p-4 border"
                                    style={{
                                        backgroundColor: "var(--color-canvas)",
                                        borderColor: "var(--color-border)",
                                    }}
                                >
                                    <div className="text-xs font-medium uppercase mb-1" style={{ color: "var(--color-text-secondary)" }}>{key}</div>
                                    <div className="text-xl font-bold" style={{ color: "var(--color-text-primary)" }}>{report.market_data[key] || "N/A"}</div>
                                </div>
                            ))}
                        </div>
                    </div>
                )}

                {report.funding_data && (
                    <div
                        className="rounded-xl p-6 mb-6 border"
                        style={{
                            backgroundColor: "var(--color-surface)",
                            borderColor: "var(--color-border)",
                        }}
                    >
                        <h2 className="font-semibold text-sm mb-4" style={{ color: "var(--color-text-primary)" }}>Funding & Capital</h2>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <div
                                className="rounded-xl p-4 border"
                                style={{
                                    backgroundColor: "var(--color-canvas)",
                                    borderColor: "var(--color-border)",
                                }}
                            >
                                <div className="text-xs font-medium mb-1" style={{ color: "var(--color-text-secondary)" }}>Estimated Capital Required</div>
                                <div className="text-lg font-bold" style={{ color: "var(--color-accent)" }}>{report.funding_data.estimated_capital_required || "N/A"}</div>
                            </div>
                            <div
                                className="rounded-xl p-4 border"
                                style={{
                                    backgroundColor: "var(--color-canvas)",
                                    borderColor: "var(--color-border)",
                                }}
                            >
                                <div className="text-xs font-medium mb-1" style={{ color: "var(--color-text-secondary)" }}>Funding Readiness</div>
                                <div className="text-sm leading-relaxed" style={{ color: "var(--color-text-primary)" }}>{report.funding_data.funding_readiness_assessment}</div>
                            </div>
                        </div>
                    </div>
                )}

                <div
                    className="text-center mt-8 p-6 rounded-xl border"
                    style={{
                        backgroundColor: "var(--color-surface)",
                        borderColor: "var(--color-border)",
                    }}
                >
                    <FileText className="w-7 h-7 mx-auto mb-2.5" style={{ color: "var(--color-accent)" }} />
                    <p className="text-xs mb-3" style={{ color: "var(--color-text-secondary)" }}>Want to validate your own startup idea?</p>
                    <Link
                        href="/auth/register"
                        className="inline-flex items-center gap-2 text-white px-5 py-2 rounded-lg font-medium text-xs transition-opacity hover:opacity-90"
                        style={{ backgroundColor: "var(--color-accent)" }}
                    >
                        Try VORA free →
                    </Link>
                </div>
            </div>
        </div>
    );
}
