"use client";
import React, { useEffect, useState } from "react";
import { useReducedMotion } from "framer-motion";

interface ScoreRingProps {
    targetScore?: number;
    duration?: number;
    verdict?: string;
    size?: number;
}

export function ScoreRing({
    targetScore = 82,
    duration = 1.2,
    verdict = "Strong",
    size = 104,
}: ScoreRingProps) {
    const shouldReduceMotion = useReducedMotion();
    const [score, setScore] = useState(shouldReduceMotion ? targetScore : 0);

    const radius = Math.round(size / 2 - 8);
    const strokeWidth = 7;
    const circumference = 2 * Math.PI * radius;

    useEffect(() => {
        if (shouldReduceMotion) {
            setScore(targetScore);
            return;
        }

        let startTimestamp: number | null = null;
        let animationFrameId: number;

        const step = (timestamp: number) => {
            if (!startTimestamp) startTimestamp = timestamp;
            const progress = Math.min((timestamp - startTimestamp) / (duration * 1000), 1);
            const easedProgress = 1 - Math.pow(1 - progress, 3);
            setScore(Math.round(easedProgress * targetScore));

            if (progress < 1) {
                animationFrameId = requestAnimationFrame(step);
            }
        };

        animationFrameId = requestAnimationFrame(step);
        return () => cancelAnimationFrame(animationFrameId);
    }, [targetScore, duration, shouldReduceMotion]);

    const strokeDashoffset = shouldReduceMotion
        ? circumference - (targetScore / 100) * circumference
        : circumference - (score / 100) * circumference;

    return (
        <div
            role="img"
            aria-label={`Viability score ${targetScore} out of 100`}
            className="flex flex-col items-center justify-center select-none"
        >
            <div
                className="relative flex items-center justify-center"
                style={{ width: `${size}px`, height: `${size}px` }}
            >
                <svg
                    className="w-full h-full -rotate-90 transform"
                    viewBox={`0 0 ${size} ${size}`}
                    aria-hidden="true"
                >
                    <defs>
                        <linearGradient id="scoreRingGradCompact" x1="0%" y1="0%" x2="100%" y2="100%">
                            <stop offset="0%" stopColor="#7C3AED" />
                            <stop offset="100%" stopColor="#B77AFF" />
                        </linearGradient>
                    </defs>

                    {/* Track */}
                    <circle
                        cx={size / 2}
                        cy={size / 2}
                        r={radius}
                        fill="transparent"
                        stroke="currentColor"
                        strokeWidth={strokeWidth}
                        className="text-[#E8E2F4] dark:text-white/10"
                    />

                    {/* Violet Arc */}
                    <circle
                        cx={size / 2}
                        cy={size / 2}
                        r={radius}
                        fill="transparent"
                        stroke="url(#scoreRingGradCompact)"
                        strokeWidth={strokeWidth}
                        strokeDasharray={circumference}
                        strokeDashoffset={strokeDashoffset}
                        strokeLinecap="round"
                        className="transition-[stroke-dashoffset] duration-75 ease-out"
                    />
                </svg>

                {/* Score in center */}
                <div className="absolute inset-0 flex flex-col items-center justify-center text-center pointer-events-none">
                    <span className="text-[27px] font-bold text-[#0C0826] dark:text-white leading-none tracking-tight">
                        {score}
                    </span>
                    <span className="text-[9.5px] font-medium text-[#7A7295] dark:text-[#9A92B4] mt-0.5 leading-none">
                        out of 100
                    </span>
                </div>
            </div>

            {/* Verdict Badge */}
            <div className="mt-1.5 px-2.5 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border border-emerald-500/25">
                {verdict}
            </div>
        </div>
    );
}

export default ScoreRing;
