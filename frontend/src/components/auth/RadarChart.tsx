"use client";
import React from "react";
import { motion, useReducedMotion } from "framer-motion";

interface RadarMetric {
    label: string;
    value: number; // 0 to 100
}

interface RadarChartProps {
    data?: RadarMetric[];
    size?: number;
}

const DEFAULT_METRICS: RadarMetric[] = [
    { label: "Market size", value: 88 },
    { label: "Competition", value: 71 },
    { label: "Revenue model", value: 79 },
    { label: "Risk profile", value: 66 },
    { label: "Funding", value: 74 },
    { label: "Idea clarity", value: 90 },
    { label: "Differentiation", value: 82 },
];

export function RadarChart({ data = DEFAULT_METRICS, size = 125 }: RadarChartProps) {
    const shouldReduceMotion = useReducedMotion();

    const cx = size / 2;
    const cy = size / 2;
    const radius = Math.round(size / 2 - 12);
    const count = data.length;

    // Helper to calculate coordinates for an angle and radius
    const getCoordinates = (index: number, r: number) => {
        const angle = (index * 2 * Math.PI) / count - Math.PI / 2;
        return {
            x: cx + r * Math.cos(angle),
            y: cy + r * Math.sin(angle),
        };
    };

    // Calculate grid ring polygon vertices
    const getRingPoints = (fraction: number) => {
        return Array.from({ length: count })
            .map((_, i) => {
                const pt = getCoordinates(i, radius * fraction);
                return `${pt.x.toFixed(1)},${pt.y.toFixed(1)}`;
            })
            .join(" ");
    };

    // Calculate data points
    const dataPoints = data.map((item, i) => {
        const r = (item.value / 100) * radius;
        return getCoordinates(i, r);
    });

    const polygonPointsString = dataPoints
        .map((pt) => `${pt.x.toFixed(1)},${pt.y.toFixed(1)}`)
        .join(" ");

    const ariaDescription = `Radar chart showing validation scores: ${data
        .map((d) => `${d.label} ${d.value}`)
        .join(", ")}`;

    return (
        <div
            role="img"
            aria-label={ariaDescription}
            className="relative flex items-center justify-center select-none"
            style={{ width: `${size}px`, height: `${size}px` }}
        >
            <svg
                viewBox={`0 0 ${size} ${size}`}
                className="w-full h-full overflow-visible"
                aria-hidden="true"
            >
                {/* Grid Ring 1: 50% radius */}
                <polygon
                    points={getRingPoints(0.5)}
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1"
                    strokeDasharray="3 3"
                    className="text-[#E0D8EF] dark:text-white/10"
                />

                {/* Grid Ring 2: 100% outer boundary */}
                <polygon
                    points={getRingPoints(1)}
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1"
                    className="text-[#D6CCE8] dark:text-white/15"
                />

                {/* Axis Spokes from center to outer ring */}
                {Array.from({ length: count }).map((_, i) => {
                    const outer = getCoordinates(i, radius);
                    return (
                        <line
                            key={`axis-${i}`}
                            x1={cx}
                            y1={cy}
                            x2={outer.x}
                            y2={outer.y}
                            stroke="currentColor"
                            strokeWidth="1"
                            className="text-[#E0D8EF] dark:text-white/10"
                        />
                    );
                })}

                {/* Data Polygon with Center Scale-out Animation */}
                <motion.g
                    initial={shouldReduceMotion ? { scale: 1, opacity: 1 } : { scale: 0, opacity: 0 }}
                    animate={{ scale: 1, opacity: 1 }}
                    transition={{ duration: 1.0, ease: [0.16, 1, 0.3, 1], delay: 0.15 }}
                    style={{ transformOrigin: `${cx}px ${cy}px` }}
                >
                    <polygon
                        points={polygonPointsString}
                        fill="rgba(139, 92, 246, 0.35)"
                        stroke="#8B5CF6"
                        strokeWidth="1.75"
                        strokeLinejoin="round"
                    />

                    {/* Dots at each vertex */}
                    {dataPoints.map((pt, i) => (
                        <circle
                            key={`dot-${i}`}
                            cx={pt.x}
                            cy={pt.y}
                            r="2"
                            fill="#8B5CF6"
                            className="transition-transform duration-200"
                        />
                    ))}
                </motion.g>
            </svg>
        </div>
    );
}

export default RadarChart;
