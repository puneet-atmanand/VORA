"use client";
import { useEffect, useState } from "react";
import { useTheme } from "next-themes";
import { analyticsApi } from "@/lib/api";
import { motion } from "framer-motion";
import { Target, Globe, BarChart3 } from "lucide-react";
import { useCountUp } from "@/lib/useCountUp";
import {
    BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
    PieChart, Pie, Cell
} from "recharts";

interface AnalyticsData {
    total_reports: number;
    average_score: number;
    industry_stats: { industry: string; avg_score: number; count: number }[];
    country_stats: { country: string; count: number }[];
    score_distribution: { range: string; count: number }[];
}

// Pie chart colors — high-saturation, readable on both light and dark backgrounds
const COLORS = ["#7c3aed", "#3b82f6", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6", "#ec4899"];

export default function AnalyticsPage() {
    const { resolvedTheme } = useTheme();
    const isDark = resolvedTheme === "dark";

    // Chart tokens — computed per theme
    const grid    = isDark ? "#2C2E33" : "#E2E4E9";
    const tick    = isDark ? "#9CA3AF" : "#6B7280";
    const tooltip = {
        backgroundColor: isDark ? "#1B1C20" : "#FFFFFF",
        border:          `1px solid ${isDark ? "#2C2E33" : "#E2E4E9"}`,
        borderRadius:    8,
        fontSize:        12,
        color:           isDark ? "#F2F3F5" : "#111318",
    };
    const cursor = { fill: isDark ? "#2C2E33" : "#F4F5F7" };
    const labelStroke = isDark ? "#4b5563" : "#D1D5DB";

    const [data, setData] = useState<AnalyticsData | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        analyticsApi.getPlatformStats()
            .then((res) => { setData(res.data); setLoading(false); })
            .catch((err) => { setError(err?.response?.data?.detail || "Failed to load analytics"); setLoading(false); });
    }, []);

    // Animated count-up for the two headline stats
    // These MUST be before any early returns (Rules of Hooks)
    const countTotalReports = useCountUp(data?.total_reports || 0, 700, !!data);
    const countAvgScore     = useCountUp(data?.average_score || 0, 800, !!data);

    if (loading) {
        return (
            <div className="p-8 max-w-6xl mx-auto space-y-6">
                {/* Header skeleton */}
                <div className="skeleton h-7 w-40 mb-2 rounded" />
                <div className="skeleton h-4 w-80 mb-8 rounded" />
                {/* Stat card skeletons */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div className="skeleton rounded-2xl h-36" />
                    <div className="skeleton rounded-2xl h-36" />
                </div>
                {/* Chart skeletons */}
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                    <div className="skeleton rounded-2xl h-64" />
                    <div className="skeleton rounded-2xl h-64" />
                </div>
                <div className="skeleton rounded-2xl h-64 max-w-2xl" />
            </div>
        );
    }

    if (error || !data) {
        return (
            <div className="p-8">
                <div className="bg-red-50 border border-red-200 text-red-700 dark:bg-red-500/10 dark:border-red-500/20 dark:text-red-400 px-4 py-3 rounded-lg text-sm">
                    {error || "Unknown error"}
                </div>
            </div>
        );
    }

    const card = {
        backgroundColor: "var(--color-surface)",
        border: "1px solid var(--color-border)",
    };

    return (
        <div className="p-8 max-w-6xl mx-auto space-y-6">
            <div className="mb-8">
                <h1 className="text-2xl font-semibold mb-2" style={{ color: "var(--color-text-primary)" }}>My analytics</h1>
                <p className="text-sm" style={{ color: "var(--color-text-secondary)" }}>Real-time statistics across all your validated startups.</p>
            </div>

            {/* Top stat cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="rounded-2xl p-6 relative overflow-hidden transition-shadow hover:shadow-sm"
                    style={card}
                >
                    <div className="absolute top-0 right-0 p-4 opacity-25 dark:opacity-30 pointer-events-none select-none">
                        <Target className="w-20 h-20" style={{ color: "var(--color-accent)" }} />
                    </div>
                    <div className="text-xs font-medium mb-2" style={{ color: "var(--color-text-secondary)" }}>Total startups validated</div>
                    <div className="text-5xl font-bold font-mono tracking-tight" style={{ color: "var(--color-text-primary)" }}>{countTotalReports}</div>
                    <div className="mt-4 text-xs" style={{ color: "var(--color-text-secondary)" }}>Across your validated startups</div>
                </motion.div>

                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.1 }}
                    className="rounded-2xl p-6 relative overflow-hidden transition-shadow hover:shadow-sm"
                    style={card}
                >
                    <div className="absolute top-0 right-0 p-4 opacity-25 dark:opacity-30 pointer-events-none select-none">
                        <BarChart3 className="w-20 h-20" style={{ color: "var(--color-accent)" }} />
                    </div>
                    <div className="text-xs font-medium mb-2" style={{ color: "var(--color-text-secondary)" }}>My average score</div>
                    <div className="text-5xl font-bold font-mono tracking-tight" style={{ color: "var(--color-accent)" }}>{countAvgScore}</div>
                    <div className="mt-4 text-xs" style={{ color: "var(--color-text-secondary)" }}>Out of 100 possible points</div>
                </motion.div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* Industry Breakdown */}
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.2 }}
                    className="rounded-2xl p-6"
                    style={card}
                >
                    <div className="flex items-center gap-2 mb-6">
                        <Target className="w-5 h-5" style={{ color: "var(--color-accent)" }} />
                        <h2 className="text-base font-semibold" style={{ color: "var(--color-text-primary)" }}>Average score by industry</h2>
                    </div>
                    <div className="h-64">
                        <ResponsiveContainer width="100%" height="100%">
                            <BarChart data={data.industry_stats} layout="vertical" margin={{ left: 20 }}>
                                <CartesianGrid strokeDasharray="3 3" stroke={grid} horizontal={false} />
                                <XAxis type="number" domain={[0, 100]} tick={{ fill: tick, fontSize: 11 }} />
                                <YAxis dataKey="industry" type="category" width={110} tick={{ fill: tick, fontSize: 11 }} />
                                <Tooltip
                                    contentStyle={tooltip}
                                    formatter={(val: number) => [`${val}/100`, "Avg score"]}
                                    cursor={cursor}
                                />
                                <Bar dataKey="avg_score" fill="var(--color-accent)" radius={[0, 4, 4, 0]} />
                            </BarChart>
                        </ResponsiveContainer>
                    </div>
                </motion.div>

                {/* Score Distribution */}
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.3 }}
                    className="rounded-2xl p-6"
                    style={card}
                >
                    <div className="flex items-center gap-2 mb-6">
                        <BarChart3 className="w-5 h-5 text-emerald-500" />
                        <h2 className="text-base font-semibold" style={{ color: "var(--color-text-primary)" }}>Score distribution</h2>
                    </div>
                    <div className="h-64">
                        <ResponsiveContainer width="100%" height="100%">
                            <BarChart data={data.score_distribution} margin={{ left: -20, bottom: -5 }}>
                                <CartesianGrid strokeDasharray="3 3" stroke={grid} vertical={false} />
                                <XAxis dataKey="range" tick={{ fill: tick, fontSize: 11 }} />
                                <YAxis tick={{ fill: tick, fontSize: 11 }} />
                                <Tooltip
                                    contentStyle={tooltip}
                                    formatter={(val: number) => [val, "Startups"]}
                                    cursor={cursor}
                                />
                                <Bar dataKey="count" fill="#10b981" radius={[4, 4, 0, 0]} />
                            </BarChart>
                        </ResponsiveContainer>
                    </div>
                </motion.div>
            </div>

            {/* Country Pie Chart */}
            <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.4 }}
                className="rounded-2xl p-6 max-w-2xl"
                style={card}
            >
                <div className="flex items-center gap-2 mb-2">
                    <Globe className="w-5 h-5 text-blue-500" />
                    <h2 className="text-base font-semibold" style={{ color: "var(--color-text-primary)" }}>Top geographies</h2>
                </div>
                <div className="text-xs mb-6" style={{ color: "var(--color-text-secondary)" }}>Startups validated by target country</div>

                <div className="h-64 flex items-center justify-center">
                    <ResponsiveContainer width="100%" height="100%">
                        <PieChart>
                            <Pie
                                data={data.country_stats}
                                cx="50%"
                                cy="50%"
                                innerRadius={60}
                                outerRadius={90}
                                paddingAngle={5}
                                dataKey="count"
                                nameKey="country"
                                label={({ country, percent }) => `${country} ${(percent * 100).toFixed(0)}%`}
                                labelLine={{ stroke: labelStroke }}
                            >
                                {data.country_stats.map((entry, index) => (
                                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                                ))}
                            </Pie>
                            <Tooltip
                                contentStyle={tooltip}
                                formatter={(val: number) => [val, "Startups"]}
                            />
                        </PieChart>
                    </ResponsiveContainer>
                </div>
            </motion.div>
        </div>
    );
}
