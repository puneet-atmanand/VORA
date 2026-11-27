"use client";
import React from "react";
import { motion, useReducedMotion } from "framer-motion";
import { Check } from "lucide-react";
import { ScoreRing } from "@/components/auth/ScoreRing";
import { RadarChart } from "@/components/auth/RadarChart";

interface CategoryMetric {
    label: string;
    value: number;
}

const CATEGORY_DATA: CategoryMetric[] = [
    { label: "Market size", value: 88 },
    { label: "Competition", value: 71 },
    { label: "Revenue model", value: 79 },
    { label: "Risk profile", value: 66 },
    { label: "Funding", value: 74 },
    { label: "Idea clarity", value: 90 },
    { label: "Differentiation", value: 82 },
];

const MARKET_GROWTH_BARS = [
    { year: "2024", height: 26 },
    { year: "2025", height: 38 },
    { year: "2026", height: 50 },
    { year: "2027", height: 70 },
    { year: "2028", height: 95 },
];

export function ReportPreview() {
    const shouldReduceMotion = useReducedMotion();

    return (
        <div className="w-full flex flex-col gap-2.5 xl:gap-3 select-none">
            {/* ─── 1. Main Dashboard Window Card ─── */}
            <motion.div
                initial={shouldReduceMotion ? { opacity: 1, y: 0 } : { opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
                className="w-full rounded-2xl bg-white dark:bg-[#0C0822] border border-[#EBE4F6] dark:border-[#2A2150] shadow-sm overflow-hidden flex flex-col"
            >
                {/* Window Header Bar */}
                <div className="px-3.5 py-2 border-b border-[#EBE4F6] dark:border-[#241C48] flex items-center justify-between bg-slate-50/60 dark:bg-white/[0.02]">
                    <div className="flex items-center gap-2">
                        <div className="flex items-center gap-1.5" aria-hidden="true">
                            <span className="w-2 h-2 rounded-full bg-[#EF4444]" />
                            <span className="w-2 h-2 rounded-full bg-[#F59E0B]" />
                            <span className="w-2 h-2 rounded-full bg-[#10B981]" />
                        </div>
                        <span className="text-[11.5px] font-semibold text-[#0C0826] dark:text-[#F3EEFF] ml-0.5">
                            AI tutor for rural students
                        </span>
                    </div>

                    <span className="px-2 py-0.5 rounded-full text-[9.5px] font-semibold bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                        Report ready
                    </span>
                </div>

                {/* Main Metrics Row (Score Ring, Radar Chart, Metric Bars) */}
                <div className="p-3 sm:p-3.5 grid grid-cols-1 sm:grid-cols-12 gap-2 sm:gap-3 items-center">
                    {/* Score Ring */}
                    <div className="sm:col-span-3 flex items-center justify-center">
                        <ScoreRing targetScore={82} verdict="Strong" size={102} />
                    </div>

                    {/* Radar Chart */}
                    <div className="sm:col-span-4 flex items-center justify-center">
                        <RadarChart data={CATEGORY_DATA} size={120} />
                    </div>

                    {/* 7 Metric Bars */}
                    <div className="sm:col-span-5 space-y-1">
                        {CATEGORY_DATA.map((cat, idx) => (
                            <div key={cat.label} className="w-full">
                                <div className="flex items-center justify-between text-[10px] leading-tight mb-0.5">
                                    <span className="font-medium text-[#1A1338] dark:text-[#E8E2F6]">
                                        {cat.label}
                                    </span>
                                    <span className="font-semibold text-[#70678E] dark:text-[#A79FC4]">
                                        {cat.value}
                                    </span>
                                </div>
                                <div className="w-full h-1 rounded-full bg-[#EAE3F7] dark:bg-white/10 overflow-hidden">
                                    <motion.div
                                        initial={shouldReduceMotion ? { width: `${cat.value}%` } : { width: 0 }}
                                        animate={{ width: `${cat.value}%` }}
                                        transition={{
                                            duration: 0.8,
                                            delay: shouldReduceMotion ? 0 : 0.12 + idx * 0.03,
                                            ease: [0.16, 1, 0.3, 1],
                                        }}
                                        className="h-full rounded-full bg-gradient-to-r from-[#7C3AED] to-[#B77AFF]"
                                    />
                                </div>
                            </div>
                        ))}
                    </div>
                </div>

                {/* Strength & Risk Tiles */}
                <div className="px-3 pb-3 pt-0 grid grid-cols-1 sm:grid-cols-2 gap-2">
                    <div className="rounded-xl p-2.5 bg-emerald-500/10 dark:bg-emerald-500/10 border border-emerald-500/20 flex flex-col justify-center">
                        <div className="text-[9.5px] font-bold text-emerald-600 dark:text-emerald-400 mb-0.5 uppercase tracking-wide">
                            Strength
                        </div>
                        <p className="text-[11px] text-[#33294E] dark:text-[#C5BEDC] leading-snug">
                            Clear demand and a low-cost way to reach students.
                        </p>
                    </div>

                    <div className="rounded-xl p-2.5 bg-amber-500/10 dark:bg-amber-500/10 border border-amber-500/20 flex flex-col justify-center">
                        <div className="text-[9.5px] font-bold text-amber-600 dark:text-amber-400 mb-0.5 uppercase tracking-wide">
                            Risk
                        </div>
                        <p className="text-[11px] text-[#33294E] dark:text-[#C5BEDC] leading-snug">
                            Relies on stable connectivity in target regions.
                        </p>
                    </div>
                </div>
            </motion.div>

            {/* ─── 2. Bottom Row: Market Growth + Status Badge ─── */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 xl:gap-3">
                {/* Market Growth Card */}
                <motion.div
                    initial={shouldReduceMotion ? { opacity: 1, y: 0 } : { opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.5, delay: 0.08, ease: [0.16, 1, 0.3, 1] }}
                    className="rounded-2xl p-2.5 sm:p-3 bg-white dark:bg-[#0C0822] border border-[#EBE4F6] dark:border-[#2A2150] shadow-sm flex flex-col justify-between"
                >
                    <div>
                        <div className="text-[11.5px] font-semibold text-[#0C0826] dark:text-[#F3EEFF]">
                            Market growth
                        </div>
                        <div className="text-[10px] text-[#70678E] dark:text-[#9A92B6] mt-0.5">
                            Addressable market, by year
                        </div>
                    </div>

                    <div className="flex items-end justify-between h-10 pt-1 px-1">
                        {MARKET_GROWTH_BARS.map((bar, idx) => (
                            <div key={bar.year} className="flex flex-col items-center justify-end h-full flex-1">
                                <div className="w-full flex items-end justify-center h-7">
                                    <motion.div
                                        initial={shouldReduceMotion ? { height: `${bar.height}%` } : { height: 0 }}
                                        animate={{ height: `${bar.height}%` }}
                                        transition={{
                                            duration: 0.7,
                                            delay: shouldReduceMotion ? 0 : 0.15 + idx * 0.05,
                                            ease: [0.16, 1, 0.3, 1],
                                        }}
                                        className="w-4 rounded-t-sm bg-gradient-to-t from-[#7C3AED] to-[#B77AFF]"
                                    />
                                </div>
                                <span className="text-[9px] font-medium text-[#70678E] dark:text-[#9A92B6] mt-0.5">
                                    {bar.year}
                                </span>
                            </div>
                        ))}
                    </div>
                </motion.div>

                {/* Report Ready Chip */}
                <motion.div
                    initial={shouldReduceMotion ? { opacity: 1, y: 0 } : { opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.5, delay: 0.14, ease: [0.16, 1, 0.3, 1] }}
                    className="rounded-2xl p-2.5 sm:p-3 bg-white dark:bg-[#0C0822] border border-[#EBE4F6] dark:border-[#2A2150] shadow-sm flex items-center gap-3"
                >
                    <div className="w-8 h-8 rounded-xl bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 flex items-center justify-center shrink-0 border border-emerald-500/25">
                        <Check className="w-4 h-4 stroke-[2.5]" aria-hidden="true" />
                    </div>

                    <div>
                        <div className="text-[11.5px] font-semibold text-[#0C0826] dark:text-[#F3EEFF] leading-snug">
                            Report ready in under 4 minutes
                        </div>
                        <div className="text-[10px] text-[#70678E] dark:text-[#9A92B6] mt-0.5 leading-tight">
                            Built from live web and market data
                        </div>
                    </div>
                </motion.div>
            </div>
        </div>
    );
}

export default ReportPreview;
