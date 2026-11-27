import React from "react";

export function VoraLogo({ className = "w-8 h-8" }: { className?: string }) {
    return (
        <svg
            viewBox="0 0 40 40"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
            className={className}
            aria-hidden="true"
        >
            <defs>
                <linearGradient id="voraSunsetDelta" x1="0%" y1="0%" x2="100%" y2="100%">
                    <stop offset="0%" stopColor="#B77AFF" />
                    <stop offset="35%" stopColor="#8B5CF6" />
                    <stop offset="70%" stopColor="#F2A2E8" />
                    <stop offset="100%" stopColor="#FFC6B7" />
                </linearGradient>
                <linearGradient id="voraDeltaInner" x1="100%" y1="100%" x2="0%" y2="0%">
                    <stop offset="0%" stopColor="#FFC6B7" stopOpacity="0.4" />
                    <stop offset="100%" stopColor="#8B5CF6" stopOpacity="0.1" />
                </linearGradient>
            </defs>
            {/* Outer geometric triangular prism */}
            <path
                d="M20 4L37 34H3L20 4Z"
                stroke="url(#voraSunsetDelta)"
                strokeWidth="2.75"
                strokeLinejoin="round"
            />
            {/* Inner facet delta */}
            <path
                d="M20 13L31 31H9L20 13Z"
                fill="url(#voraDeltaInner)"
                stroke="url(#voraSunsetDelta)"
                strokeWidth="1.5"
                strokeLinejoin="round"
            />
            {/* Core luminous apex */}
            <circle cx="20" cy="23" r="2.75" fill="url(#voraSunsetDelta)" />
        </svg>
    );
}

export function VoraBrand({
    logoClassName = "w-9 h-9",
    textClassName = "text-2xl font-bold font-editorial tracking-tight text-[#0C0826] dark:text-white"
}: {
    logoClassName?: string;
    textClassName?: string;
}) {
    return (
        <div className="inline-flex items-center gap-3">
            <VoraLogo className={logoClassName} />
            <span className={textClassName}>VORA</span>
        </div>
    );
}
