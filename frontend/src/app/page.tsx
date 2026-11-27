"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { useRouter } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import { useAuth } from "@/lib/auth-context";
import { useTheme } from "next-themes";
import { marketingImages } from "@/config/marketingImages";
import {
    Zap, Sun, Moon, ArrowRight, Check, ChevronDown,
    Search, Target, ShieldAlert, Globe,
    Brain, Users, LineChart, Lightbulb, Landmark, Trophy,
    Sparkles, Compass, Layers, Cpu, BarChart3,
    Menu, X
} from "lucide-react";

// ─── Geometric Triangular VORA Logo ──────────────────────────────────────────
function VoraLogo({ className = "w-8 h-8" }: { className?: string }) {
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

// ─── Hero Suggestion Chips Data (Frosted Badge-in-Pill) ──────────────────────
const heroSuggestionChips = [
    {
        label: "Startup Validation",
        prompt: "AI copilot for automated boutique law firm compliance & contracts",
        icon: Sparkles,
        badgeStyle: "bg-[#8B5CF6]/15 dark:bg-[#8B5CF6]/25 border-[#8B5CF6]/25 dark:border-[#B77AFF]/35 text-[#7C3AED] dark:text-[#B77AFF]",
        hoverStyle: "hover:border-[#8B5CF6]/60 dark:hover:border-[#B77AFF]/60 hover:shadow-[0_4px_16px_rgba(139,92,246,0.18)] dark:hover:shadow-[0_0_20px_rgba(183,122,255,0.25)]",
        iconAnimation: "group-hover:rotate-12",
    },
    {
        label: "Market Research",
        prompt: "B2B logistics platform for zero-emission farm-to-table grocers",
        icon: BarChart3,
        badgeStyle: "bg-[#0284C7]/15 dark:bg-[#38BDF8]/20 border-[#0284C7]/25 dark:border-[#38BDF8]/35 text-[#0284C7] dark:text-[#38BDF8]",
        hoverStyle: "hover:border-[#0284C7]/60 dark:hover:border-[#38BDF8]/60 hover:shadow-[0_4px_16px_rgba(2,132,199,0.18)] dark:hover:shadow-[0_0_20px_rgba(56,189,248,0.25)]",
        iconAnimation: "group-hover:scale-110",
    },
    {
        label: "Competitor Analysis",
        prompt: "Real-time dynamic pricing engine for cross-border SaaS products",
        icon: Target,
        badgeStyle: "bg-[#DB2777]/15 dark:bg-[#F472B6]/20 border-[#DB2777]/25 dark:border-[#F472B6]/35 text-[#DB2777] dark:text-[#F472B6]",
        hoverStyle: "hover:border-[#DB2777]/60 dark:hover:border-[#F472B6]/60 hover:shadow-[0_4px_16px_rgba(219,39,119,0.18)] dark:hover:shadow-[0_0_20px_rgba(244,114,182,0.25)]",
        iconAnimation: "group-hover:rotate-45",
    },
];

// ─── Four-Step Workflow Data ─────────────────────────────────────────────────
const workflowSteps = [
    {
        num: "01",
        title: "Discover",
        tagline: "Find real opportunities.",
        desc: "Scan high-growth verticals, customer pain points, and live web sentiment to surface viable startup angles.",
        icon: Compass,
    },
    {
        num: "02",
        title: "Research",
        tagline: "Extract key insights.",
        desc: "Query live macroeconomic data from World Bank, DuckDuckGo, Wikipedia, and market intelligence indexes.",
        icon: Layers,
    },
    {
        num: "03",
        title: "Validate",
        tagline: "Verify with 9 AI agents.",
        desc: "Multi-agent swarm executes parallel pressure-testing on competition, unit economics, regulatory risk, and ICPs.",
        icon: Cpu,
    },
    {
        num: "04",
        title: "Report",
        tagline: "Get actionable insights.",
        desc: "Receive an investor-grade 30+ page research thesis, executive summary, 10-slide deck, and 0–100 viability score.",
        icon: BarChart3,
    },
];

// ─── 9 Swarm Agents Data ─────────────────────────────────────────────────────
const swarmAgents = [
    {
        name: "Market Intelligence",
        icon: Globe,
        desc: "Pulls live external data from DuckDuckGo, Wikipedia, and the World Bank to calculate addressable market size (TAM/SAM) and growth rates.",
        gradient: "from-purple-500/10 to-indigo-500/10",
    },
    {
        name: "Competitor Intelligence",
        icon: Target,
        desc: "Scrapes Hacker News, Tavily, and the web to map direct and indirect rivals, pricing tiers, and defensive moats.",
        gradient: "from-pink-500/10 to-rose-500/10",
    },
    {
        name: "SWOT Analysis",
        icon: Brain,
        desc: "Applies rigid logical reasoning on live signals to identify your core Strengths, Weaknesses, Opportunities, and Threats.",
        gradient: "from-violet-500/10 to-purple-500/10",
    },
    {
        name: "Customer Personas",
        icon: Users,
        desc: "Conducts deep demographic research to generate hyper-specific target profiles, core pain points, and willingness to pay.",
        gradient: "from-fuchsia-500/10 to-pink-500/10",
    },
    {
        name: "Revenue Models",
        icon: LineChart,
        desc: "Calculates conservative, realistic, and aggressive monetization benchmarks tailored directly to your sector.",
        gradient: "from-amber-500/10 to-orange-500/10",
    },
    {
        name: "Risk Assessment",
        icon: ShieldAlert,
        desc: "Flags critical legal, regulatory, unit economic, and execution bottlenecks with actionable mitigations.",
        gradient: "from-rose-500/10 to-red-500/10",
    },
    {
        name: "Idea Refinement",
        icon: Lightbulb,
        desc: "Synthesizes all gathered data to refine, sharpen, and pivot the core value proposition for maximum product-market fit.",
        gradient: "from-amber-500/10 to-yellow-500/10",
    },
    {
        name: "Funding & Investment",
        icon: Landmark,
        desc: "Analyzes the current venture capital landscape, active investor syndicates, and recent valuation comps in your vertical.",
        gradient: "from-indigo-500/10 to-violet-500/10",
    },
    {
        name: "Viability Scoring",
        icon: Trophy,
        desc: "Generates the final 0–100 weighted probability score evaluating your startup across 7 core dimensions.",
        gradient: "from-purple-500/10 to-pink-500/10",
    },
];

// ─── Deep Core Features (Matching 4 Reference Artworks) ──────────────────────
const deepFeatures = [
    {
        id: "market-intel",
        title: "Market Intelligence",
        desc: "Discover your true Addressable Market with real-time sizing, CAGR projections, and audience demographics.",
        darkImage: marketingImages.feature_funnel.dark,
        lightImage: marketingImages.feature_funnel.light,
        alt: marketingImages.feature_funnel.alt,
        tag: "Real-Time Sizing",
    },
    {
        id: "comp-landscape",
        title: "Competitive Landscape",
        desc: "Map your rivals, compare pricing, and locate strategic gaps in the market you can exploit.",
        darkImage: marketingImages.feature_grid.dark,
        lightImage: marketingImages.feature_grid.light,
        alt: marketingImages.feature_grid.alt,
        tag: "Moat Analysis",
    },
    {
        id: "risk-opportunity",
        title: "Risk vs. Opportunity",
        desc: "Identify critical pitfalls, regulatory hurdles, and execution bottlenecks before you fall into them.",
        darkImage: marketingImages.feature_stream.dark,
        lightImage: marketingImages.feature_stream.light,
        alt: marketingImages.feature_stream.alt,
        tag: "Threat Matrix",
    },
    {
        id: "global-expansion",
        title: "Global Expansion Strategies",
        desc: "Plot your worldwide growth strategy by analyzing international market saturation and localization needs.",
        darkImage: marketingImages.feature_globe.dark,
        lightImage: marketingImages.feature_globe.light,
        alt: marketingImages.feature_globe.alt,
        tag: "Cross-Border Scale",
    },
];

// ─── FAQ Items ───────────────────────────────────────────────────────────────
const faqs = [
    {
        question: "Is my startup idea kept completely confidential?",
        answer: "Yes, your data is private, encrypted with enterprise AES-256 at rest, and never used to train public AI models. We treat your intellectual property with strict NDA-level security."
    },
    {
        question: "How does VORA prevent AI hallucinations?",
        answer: "Unlike basic LLMs, our 9-agent swarm cross-references live data from the web (World Bank, DuckDuckGo, competitor sites) and uses a Consensus Checker agent to verify facts before scoring."
    },
    {
        question: "How long does the validation process take?",
        answer: "What usually takes an analyst 3 weeks takes VORA 3-4 minutes. The agents work in parallel pipelines to build your complete validation report in real time."
    },
    {
        question: "What kind of output do I get at the end?",
        answer: "You receive a 7-point viability score, an executive summary, competitor mapping, ICP personas, and a structured pitch deck ready for investors in PDF and shareable web link format."
    },
    {
        question: "Can VORA analyze niche or local markets?",
        answer: "Yes, our Global Expansion agent specifically looks for localized market saturation, regional compliance, and demographic constraints tailored to your target geography."
    }
];

function FAQItem({ faq, i }: { faq: typeof faqs[0], i: number }) {
    const [isOpen, setIsOpen] = useState(false);
    return (
        <motion.div
            initial={{ opacity: 0, y: 15 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ delay: i * 0.08, duration: 0.5 }}
            className="border-b transition-colors"
            style={{ borderColor: "var(--color-border)" }}
        >
            <button
                onClick={() => setIsOpen(!isOpen)}
                className="w-full py-6 flex items-center justify-between text-left focus:outline-none group"
                aria-expanded={isOpen}
            >
                <span
                    className="text-lg md:text-xl font-semibold pr-8 transition-colors group-hover:opacity-85 font-editorial"
                    style={{ color: "var(--color-text-primary)" }}
                >
                    {faq.question}
                </span>
                <div
                    className="w-9 h-9 rounded-full flex items-center justify-center shrink-0 border transition-all duration-300"
                    style={{
                        backgroundColor: isOpen ? "var(--color-accent)" : "color-mix(in srgb, var(--color-surface) 80%, transparent)",
                        borderColor: "var(--color-border)",
                        color: isOpen ? "#FFFFFF" : "var(--color-text-secondary)"
                    }}
                >
                    <ChevronDown className={`w-4 h-4 transition-transform duration-300 ${isOpen ? "rotate-180" : ""}`} />
                </div>
            </button>
            <AnimatePresence>
                {isOpen && (
                    <motion.div
                        initial={{ height: 0, opacity: 0 }}
                        animate={{ height: "auto", opacity: 1 }}
                        exit={{ height: 0, opacity: 0 }}
                        transition={{ duration: 0.3, ease: "easeInOut" }}
                        className="overflow-hidden"
                    >
                        <p className="pb-6 text-base leading-relaxed" style={{ color: "var(--color-text-secondary)" }}>
                            {faq.answer}
                        </p>
                    </motion.div>
                )}
            </AnimatePresence>
        </motion.div>
    );
}

// ─── Main Landing Page Component ─────────────────────────────────────────────
export default function LandingPage() {
    const router = useRouter();
    const { user, loading } = useAuth();
    const { resolvedTheme, setTheme } = useTheme();
    const [mounted, setMounted] = useState(false);
    const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

    // Hero Idea Input state
    const [ideaInput, setIdeaInput] = useState("");

    useEffect(() => {
        setMounted(true);
    }, []);

    const isDark = mounted ? resolvedTheme === "dark" : true;

    // Handle Hero Idea validation submission
    const handleIdeaSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        const trimmed = ideaInput.trim();
        if (!trimmed) return;

        if (typeof window !== "undefined") {
            localStorage.setItem("vora_pending_idea", trimmed);
        }

        if (user) {
            router.push(`/dashboard/validate?idea=${encodeURIComponent(trimmed)}`);
        } else {
            router.push(`/auth/register?idea=${encodeURIComponent(trimmed)}`);
        }
    };

    const handleChipClick = (suggestion: string) => {
        setIdeaInput(suggestion);
    };

    return (
        <div
            className="min-h-screen text-base overflow-x-hidden transition-colors duration-300 font-sans-modern"
            style={{ backgroundColor: "var(--color-canvas)", color: "var(--color-text-primary)" }}
        >
            {/* ─── 1. Navigation Bar ──────────────────────────────────────── */}
            <nav
                className="fixed top-0 inset-x-0 z-50 backdrop-blur-xl transition-all duration-300"
                style={{
                    backgroundColor: isDark
                        ? "rgba(7, 6, 17, 0.82)"
                        : "rgba(251, 248, 255, 0.86)",
                    borderBottom: "1px solid var(--color-border)"
                }}
            >
                <div className="flex items-center justify-between px-6 py-4 max-w-7xl mx-auto">
                    {/* Brand Logo & Wordmark */}
                    <Link href="/" className="flex items-center gap-3 group" aria-label="VORA Homepage">
                        <div className="transition-transform duration-300 group-hover:scale-105">
                            <VoraLogo className="w-8 h-8" />
                        </div>
                        <span
                            className="text-2xl font-bold tracking-tight font-editorial"
                            style={{ color: "var(--color-text-primary)" }}
                        >
                            VORA
                        </span>
                    </Link>

                    {/* Desktop Navigation Links */}
                    <div
                        className="hidden md:flex items-center gap-8 text-sm font-medium"
                        style={{ color: "var(--color-text-secondary)" }}
                    >
                        <a href="#how-it-works" className="transition-colors hover:text-[#8B5CF6] dark:hover:text-[#B77AFF]">
                            How it works
                        </a>
                        <a href="#agents" className="transition-colors hover:text-[#8B5CF6] dark:hover:text-[#B77AFF]">
                            Agents
                        </a>
                        <a href="#features" className="transition-colors hover:text-[#8B5CF6] dark:hover:text-[#B77AFF]">
                            Features
                        </a>
                        <a href="#faq" className="transition-colors hover:text-[#8B5CF6] dark:hover:text-[#B77AFF]">
                            FAQ
                        </a>
                        <Link href="/dashboard" className="transition-colors hover:text-[#8B5CF6] dark:hover:text-[#B77AFF]">
                            Dashboard
                        </Link>
                    </div>

                    {/* Nav Actions */}
                    <div className="flex items-center gap-3">
                        {/* Theme Toggle */}
                        {mounted && (
                            <button
                                onClick={() => setTheme(isDark ? "light" : "dark")}
                                aria-label={isDark ? "Switch to light theme" : "Switch to dark theme"}
                                className="w-10 h-10 rounded-xl flex items-center justify-center transition-all duration-200 border"
                                style={{
                                    backgroundColor: "var(--color-surface)",
                                    borderColor: "var(--color-border)",
                                    color: "var(--color-text-primary)"
                                }}
                            >
                                {isDark ? (
                                    <Sun className="w-4 h-4 text-[#FFC6B7]" />
                                ) : (
                                    <Moon className="w-4 h-4 text-[#7043AC]" />
                                )}
                            </button>
                        )}

                        {/* Auth actions */}
                        {loading ? (
                            <div className="w-5 h-5 border-2 rounded-full animate-spin border-transparent border-t-[#8B5CF6]" />
                        ) : user ? (
                            <Link
                                href="/dashboard"
                                className="text-sm font-semibold px-5 py-2.5 rounded-xl transition-all duration-200 shadow-md hover:scale-[1.02] bg-[#8B5CF6] text-white hover:bg-[#7c48f0]"
                            >
                                Dashboard
                            </Link>
                        ) : (
                            <div className="hidden sm:flex items-center gap-3">
                                <Link
                                    href="/auth/login"
                                    className="text-sm font-medium px-4 py-2 rounded-xl transition-colors hover:opacity-80"
                                    style={{ color: "var(--color-text-primary)" }}
                                >
                                    Log in
                                </Link>
                                <Link
                                    href="/auth/register"
                                    className="text-sm font-semibold px-5 py-2.5 rounded-xl transition-all duration-200 shadow-md hover:scale-[1.02] bg-gradient-to-r from-[#8B5CF6] via-[#B77AFF] to-[#F2A2E8] text-white hover:opacity-95"
                                >
                                    Sign up
                                </Link>
                            </div>
                        )}

                        {/* Mobile hamburger menu toggle */}
                        <button
                            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
                            className="md:hidden p-2 rounded-xl border"
                            style={{
                                backgroundColor: "var(--color-surface)",
                                borderColor: "var(--color-border)",
                                color: "var(--color-text-primary)"
                            }}
                            aria-label="Toggle navigation menu"
                        >
                            {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
                        </button>
                    </div>
                </div>

                {/* Mobile Drawer */}
                <AnimatePresence>
                    {mobileMenuOpen && (
                        <motion.div
                            initial={{ opacity: 0, height: 0 }}
                            animate={{ opacity: 1, height: "auto" }}
                            exit={{ opacity: 0, height: 0 }}
                            className="md:hidden border-b px-6 py-6 flex flex-col gap-4"
                            style={{
                                backgroundColor: "var(--color-surface)",
                                borderColor: "var(--color-border)"
                            }}
                        >
                            <a
                                href="#how-it-works"
                                onClick={() => setMobileMenuOpen(false)}
                                className="text-base font-medium py-1"
                                style={{ color: "var(--color-text-primary)" }}
                            >
                                How it works
                            </a>
                            <a
                                href="#agents"
                                onClick={() => setMobileMenuOpen(false)}
                                className="text-base font-medium py-1"
                                style={{ color: "var(--color-text-primary)" }}
                            >
                                Agents
                            </a>
                            <a
                                href="#features"
                                onClick={() => setMobileMenuOpen(false)}
                                className="text-base font-medium py-1"
                                style={{ color: "var(--color-text-primary)" }}
                            >
                                Features
                            </a>
                            <a
                                href="#faq"
                                onClick={() => setMobileMenuOpen(false)}
                                className="text-base font-medium py-1"
                                style={{ color: "var(--color-text-primary)" }}
                            >
                                FAQ
                            </a>
                            <Link
                                href="/dashboard"
                                onClick={() => setMobileMenuOpen(false)}
                                className="text-base font-medium py-1"
                                style={{ color: "var(--color-text-primary)" }}
                            >
                                Dashboard
                            </Link>
                            <div className="pt-4 border-t flex flex-col gap-2" style={{ borderColor: "var(--color-border)" }}>
                                {!user && (
                                    <>
                                        <Link
                                            href="/auth/login"
                                            className="w-full text-center py-2.5 rounded-xl border text-sm font-semibold"
                                            style={{ borderColor: "var(--color-border)", color: "var(--color-text-primary)" }}
                                        >
                                            Log in
                                        </Link>
                                        <Link
                                            href="/auth/register"
                                            className="w-full text-center py-2.5 rounded-xl text-sm font-semibold text-white bg-gradient-to-r from-[#8B5CF6] via-[#B77AFF] to-[#F2A2E8]"
                                        >
                                            Sign up
                                        </Link>
                                    </>
                                )}
                            </div>
                        </motion.div>
                    )}
                </AnimatePresence>
            </nav>

            {/* ─── 2. Hero Section ────────────────────────────────────────── */}
            <section className="relative pt-36 md:pt-44 pb-24 md:pb-32 overflow-hidden text-center z-10 min-h-screen flex flex-col items-center justify-center">
                {/* Hero Sunset Background Artwork */}
                <div className="absolute inset-0 -z-20 overflow-hidden pointer-events-none">
                    <Image
                        src={marketingImages.hero_sunset_bg.src}
                        alt={marketingImages.hero_sunset_bg.alt}
                        fill
                        priority
                        className="object-cover object-center transition-opacity duration-700"
                        style={{
                            opacity: isDark ? 0.45 : 0.22,
                            filter: isDark ? "contrast(1.15) brightness(0.9)" : "contrast(1.05) saturate(1.1)",
                        }}
                    />
                    {/* Gradient Overlay tailored for theme */}
                    <div
                        className="absolute inset-0"
                        style={{
                            background: isDark
                                ? "radial-gradient(ellipse at 50% 35%, rgba(139, 92, 246, 0.22) 0%, rgba(7, 6, 17, 0.75) 60%, #070611 100%)"
                                : "radial-gradient(ellipse at 50% 35%, rgba(220, 202, 245, 0.35) 0%, rgba(251, 248, 255, 0.8) 60%, #FBF8FF 100%)"
                        }}
                    />
                    {/* Bottom fade into next section */}
                    <div
                        className="absolute bottom-0 inset-x-0 h-40"
                        style={{
                            background: `linear-gradient(to top, var(--color-canvas), transparent)`
                        }}
                    />
                </div>

                {/* Hero Ambient Glow Blobs */}
                <div className="absolute top-[28%] left-1/2 -translate-x-1/2 -translate-y-1/2 w-[700px] h-[700px] bg-[#8B5CF6]/15 rounded-full blur-[140px] -z-10 pointer-events-none" />
                <div className="absolute top-[40%] left-[30%] -translate-y-1/2 w-[450px] h-[450px] bg-[#F2A2E8]/10 rounded-full blur-[120px] -z-10 pointer-events-none" />

                <div className="max-w-4xl mx-auto px-6 relative z-10">
                    <motion.div
                        initial={{ opacity: 0, y: 25 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.8, ease: "easeOut" }}
                    >
                        {/* Eyebrow Pill */}
                        <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full text-xs sm:text-sm font-semibold tracking-wider uppercase mb-8 sunset-badge shadow-sm backdrop-blur-md">
                            <Sparkles className="w-3.5 h-3.5 text-[#B77AFF]" />
                            <span>TURN IDEAS INTO EVIDENCE</span>
                        </div>

                        {/* Headline with editorial serif + sunset gradient accent */}
                        <h1
                            className="text-4xl sm:text-6xl md:text-7xl font-bold tracking-tight leading-[1.12] mb-6 font-editorial"
                            style={{ color: "var(--color-text-primary)" }}
                        >
                            Validate your startup idea.{" "}
                            <br className="hidden sm:block" />
                            <span className="sunset-gradient-hero">
                                Before you build it.
                            </span>
                        </h1>

                        {/* Supporting description */}
                        <p
                            className="text-base sm:text-lg md:text-xl max-w-2xl mx-auto mb-10 leading-relaxed font-normal"
                            style={{ color: "var(--color-text-secondary)" }}
                        >
                            Let our advanced AI analyze the market, map competitors, and score your viability in minutes—not months. Stop guessing, start knowing.
                        </p>

                        {/* Glassmorphic Startup Idea Input Box */}
                        <form
                            onSubmit={handleIdeaSubmit}
                            className="max-w-2xl mx-auto mb-6 relative group"
                        >
                            <div
                                className="flex flex-col sm:flex-row items-center gap-2 p-2 rounded-2xl border transition-all duration-300 sunset-glass shadow-xl"
                                style={{
                                    borderColor: "var(--color-border)",
                                    boxShadow: isDark
                                        ? "0 20px 40px -15px rgba(139, 92, 246, 0.25)"
                                        : "0 20px 40px -15px rgba(139, 92, 246, 0.15)"
                                }}
                            >
                                <div className="flex items-center gap-3 w-full px-4 py-2.5">
                                    <Sparkles className="w-5 h-5 shrink-0 text-[#8B5CF6] dark:text-[#B77AFF]" />
                                    <input
                                        type="text"
                                        value={ideaInput}
                                        onChange={(e) => setIdeaInput(e.target.value)}
                                        placeholder="Describe your startup idea (e.g. AI procurement copilot for sustainable construction)..."
                                        className="w-full bg-transparent text-sm sm:text-base outline-none font-medium placeholder:text-[#8E829E] dark:placeholder:text-[#8F83A8]"
                                        style={{ color: "var(--color-text-primary)" }}
                                    />
                                </div>
                                <button
                                    type="submit"
                                    className="w-full sm:w-auto shrink-0 flex items-center justify-center gap-2 px-6 py-3.5 rounded-xl font-semibold text-sm transition-all duration-200 hover:scale-[1.02] shadow-lg text-white bg-gradient-to-r from-[#8B5CF6] via-[#B77AFF] to-[#F2A2E8]"
                                >
                                    <span>Validate Idea</span>
                                    <ArrowRight className="w-4 h-4" />
                                </button>
                            </div>
                        </form>

                        {/* Interactive Suggestion Chips (Frosted Badge-in-Pill) */}
                        <div className="flex flex-wrap items-center justify-center gap-2.5 text-xs sm:text-sm">
                            <span className="font-medium mr-1 text-xs sm:text-sm" style={{ color: "var(--color-text-muted)" }}>
                                Try:
                            </span>
                            {heroSuggestionChips.map((chip) => {
                                const IconComponent = chip.icon;
                                return (
                                    <button
                                        key={chip.label}
                                        type="button"
                                        onClick={() => handleChipClick(chip.prompt)}
                                        className={`group inline-flex items-center gap-2 pl-1.5 pr-3.5 py-1 rounded-full border transition-all duration-300 hover:scale-[1.03] active:scale-[0.98] cursor-pointer sunset-glass ${chip.hoverStyle}`}
                                        style={{
                                            borderColor: "var(--color-border)",
                                            color: "var(--color-text-secondary)"
                                        }}
                                    >
                                        <span className={`w-5 h-5 rounded-full flex items-center justify-center shrink-0 border transition-all duration-300 group-hover:scale-110 ${chip.badgeStyle}`}>
                                            <IconComponent className={`w-3 h-3 transition-transform duration-300 ${chip.iconAnimation}`} />
                                        </span>
                                        <span className="font-medium text-xs sm:text-[13px] tracking-tight transition-colors duration-200 group-hover:text-[#0C0826] dark:group-hover:text-white">
                                            {chip.label}
                                        </span>
                                    </button>
                                );
                            })}
                        </div>
                    </motion.div>
                </div>
            </section>

            {/* ─── 3. Four-Step Workflow ──────────────────────────────────── */}
            <section
                id="how-it-works"
                className="relative max-w-7xl mx-auto px-6 py-28 border-t transition-colors"
                style={{ borderColor: "var(--color-border)" }}
            >
                <div className="text-center mb-20">
                    <div className="inline-flex items-center gap-2 px-3.5 py-1 rounded-full text-xs font-bold uppercase tracking-widest mb-4 sunset-badge">
                        The Process
                    </div>
                    <h2
                        className="text-3xl sm:text-5xl font-bold tracking-tight mb-4 font-editorial"
                        style={{ color: "var(--color-text-primary)" }}
                    >
                        How VORA Validates Ideas
                    </h2>
                    <p className="text-base sm:text-lg max-w-2xl mx-auto" style={{ color: "var(--color-text-secondary)" }}>
                        From initial concept to investor-grade diligence in four automated steps.
                    </p>
                </div>

                {/* Workflow Cards Grid with Interconnected Aesthetic */}
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 relative">
                    {workflowSteps.map((step, i) => {
                        const Icon = step.icon;
                        return (
                            <motion.div
                                key={step.num}
                                initial={{ opacity: 0, y: 30 }}
                                whileInView={{ opacity: 1, y: 0 }}
                                viewport={{ once: true }}
                                transition={{ delay: i * 0.12, duration: 0.6 }}
                                className="p-8 rounded-3xl border transition-all duration-300 relative group overflow-hidden sunset-card flex flex-col justify-between"
                            >
                                <div>
                                    {/* Step Number & Icon Header */}
                                    <div className="flex items-center justify-between mb-8">
                                        <div
                                            className="w-12 h-12 rounded-2xl flex items-center justify-center border transition-transform duration-500 group-hover:scale-110 shadow-sm"
                                            style={{
                                                backgroundColor: isDark ? "#17112E" : "#F8F2FF",
                                                borderColor: "var(--color-border)",
                                                color: "var(--color-accent)"
                                            }}
                                        >
                                            <Icon className="w-5 h-5 text-[#8B5CF6] dark:text-[#B77AFF]" />
                                        </div>
                                        <span
                                            className="text-2xl font-bold font-editorial opacity-40 transition-opacity group-hover:opacity-80"
                                            style={{ color: "var(--color-accent)" }}
                                        >
                                            {step.num}
                                        </span>
                                    </div>

                                    {/* Step Content */}
                                    <h3
                                        className="text-xl font-bold mb-1 font-editorial"
                                        style={{ color: "var(--color-text-primary)" }}
                                    >
                                        {step.title}
                                    </h3>
                                    <p
                                        className="text-xs font-semibold uppercase tracking-wider mb-3 text-[#8B5CF6] dark:text-[#B77AFF]"
                                    >
                                        {step.tagline}
                                    </p>
                                    <p
                                        className="text-sm leading-relaxed"
                                        style={{ color: "var(--color-text-secondary)" }}
                                    >
                                        {step.desc}
                                    </p>
                                </div>

                                <div className="mt-8 pt-4 border-t text-xs font-semibold" style={{ borderColor: "var(--color-border-subtle)", color: "var(--color-text-muted)" }}>
                                    <span>Phase {step.num}</span>
                                </div>
                            </motion.div>
                        );
                    })}
                </div>
            </section>

            {/* ─── 4. The Engine ──────────────────────────────────────────── */}
            <section
                className="relative max-w-7xl mx-auto px-6 py-28 border-t transition-colors"
                style={{ borderColor: "var(--color-border)" }}
            >
                <div className="grid lg:grid-cols-2 gap-16 items-center">
                    <div>
                        <div className="inline-flex items-center gap-2 px-3.5 py-1 rounded-full text-xs font-bold uppercase tracking-widest mb-6 sunset-badge">
                            The Engine
                        </div>
                        <h2
                            className="text-3xl sm:text-5xl font-bold tracking-tight mb-6 font-editorial"
                            style={{ color: "var(--color-text-primary)" }}
                        >
                            Powered by a <br />
                            <span className="sunset-gradient-hero">9-Agent AI Network.</span>
                        </h2>
                        <p className="text-base sm:text-lg leading-relaxed mb-8" style={{ color: "var(--color-text-secondary)" }}>
                            Behind the scenes, a swarm of highly specialized AI agents work in parallel. They scrape real-time market data, cross-reference competitors, and build comprehensive financial models so you get objective truth, not hallucinations.
                        </p>

                        <ul className="space-y-4">
                            {[
                                "Real-time web browsing & parsing",
                                "Cross-agent consensus checking",
                                "Predictive financial modeling"
                            ].map((item, i) => (
                                <motion.li
                                    key={i}
                                    initial={{ opacity: 0, x: -25 }}
                                    whileInView={{ opacity: 1, x: 0 }}
                                    viewport={{ once: true }}
                                    transition={{ duration: 0.6, delay: i * 0.15 }}
                                    className="flex items-center gap-4 text-base font-semibold"
                                    style={{ color: "var(--color-text-primary)" }}
                                >
                                    <div
                                        className="w-8 h-8 rounded-full flex items-center justify-center shrink-0 border shadow-sm"
                                        style={{
                                            backgroundColor: isDark ? "#17112E" : "#F8F2FF",
                                            borderColor: "var(--color-border)",
                                            color: "var(--color-accent)"
                                        }}
                                    >
                                        <Check className="w-4 h-4 text-[#8B5CF6] dark:text-[#B77AFF]" />
                                    </div>
                                    <span>{item}</span>
                                </motion.li>
                            ))}
                        </ul>

                        <div className="mt-10">
                            <Link
                                href={user ? "/dashboard" : "/auth/register"}
                                className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl font-semibold text-sm transition-all duration-200 hover:scale-[1.02] shadow-md text-white bg-[#8B5CF6] hover:bg-[#7c48f0]"
                            >
                                <span>See the Agent Network</span>
                                <ArrowRight className="w-4 h-4" />
                            </Link>
                        </div>
                    </div>

                    {/* Layered Visualization */}
                    <motion.div
                        initial={{ opacity: 0, scale: 0.95 }}
                        whileInView={{ opacity: 1, scale: 1 }}
                        viewport={{ once: true }}
                        transition={{ duration: 0.8 }}
                        className="relative w-full flex items-center justify-center bg-transparent"
                    >
                        <Image
                            key={isDark ? "agent-network-dark" : "agent-network-light"}
                            src={isDark ? marketingImages.agent_network.dark : marketingImages.agent_network.light}
                            alt={marketingImages.agent_network.alt}
                            width={1024}
                            height={972}
                            priority
                            className="w-full h-auto max-w-full block object-contain object-center"
                        />
                    </motion.div>
                </div>
            </section>

            {/* ─── 5. The Swarm ───────────────────────────────────────────── */}
            <section
                id="agents"
                className="relative max-w-7xl mx-auto px-6 py-28 border-t transition-colors"
                style={{ borderColor: "var(--color-border)" }}
            >
                <div className="text-center mb-20">
                    <div className="inline-flex items-center gap-2 px-3.5 py-1 rounded-full text-xs font-bold uppercase tracking-widest mb-4 sunset-badge">
                        The Swarm
                    </div>
                    <h2
                        className="text-3xl sm:text-5xl font-bold tracking-tight mb-4 font-editorial"
                        style={{ color: "var(--color-text-primary)" }}
                    >
                        Meet Your AI Co-Founders
                    </h2>
                    <p className="text-base sm:text-lg max-w-2xl mx-auto" style={{ color: "var(--color-text-secondary)" }}>
                        A highly specialized team of 9 autonomous agents working in parallel to validate your business.
                    </p>
                </div>

                {/* 3x3 Responsive Grid */}
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    {swarmAgents.map((agent, i) => {
                        const Icon = agent.icon;
                        return (
                            <motion.div
                                key={agent.name}
                                initial={{ opacity: 0, y: 20 }}
                                whileInView={{ opacity: 1, y: 0 }}
                                viewport={{ once: true }}
                                transition={{ delay: i * 0.08, duration: 0.5 }}
                                className="p-8 rounded-3xl border transition-all duration-300 relative group overflow-hidden sunset-card flex flex-col justify-between"
                            >
                                <div>
                                    <div
                                        className="w-13 h-13 w-12 h-12 rounded-2xl flex items-center justify-center mb-6 border transition-transform duration-500 group-hover:rotate-6 shadow-sm"
                                        style={{
                                            backgroundColor: isDark ? "#17112E" : "#F8F2FF",
                                            borderColor: "var(--color-border)",
                                            color: "var(--color-accent)"
                                        }}
                                    >
                                        <Icon className="w-5 h-5 text-[#8B5CF6] dark:text-[#B77AFF]" />
                                    </div>
                                    <h3
                                        className="text-xl font-bold mb-2 font-editorial"
                                        style={{ color: "var(--color-text-primary)" }}
                                    >
                                        {agent.name}
                                    </h3>
                                    <p
                                        className="text-sm leading-relaxed"
                                        style={{ color: "var(--color-text-secondary)" }}
                                    >
                                        {agent.desc}
                                    </p>
                                </div>

                                <div className="mt-6 pt-4 border-t flex items-center justify-between text-xs font-semibold" style={{ borderColor: "var(--color-border-subtle)", color: "var(--color-text-muted)" }}>
                                    <span>Autonomous Agent</span>
                                    <span className="text-[#8B5CF6] dark:text-[#B77AFF]">Active</span>
                                </div>
                            </motion.div>
                        );
                    })}
                </div>
            </section>

            {/* ─── 6. Deep Core Intelligence — Features ───────────────────── */}
            <section
                id="features"
                className="max-w-7xl mx-auto px-6 py-28 border-t transition-colors"
                style={{ borderColor: "var(--color-border)" }}
            >
                <div className="text-center mb-20">
                    <div className="inline-flex items-center gap-2 px-3.5 py-1 rounded-full text-xs font-bold uppercase tracking-widest mb-4 sunset-badge">
                        Intelligence Stack
                    </div>
                    <h2
                        className="text-3xl sm:text-5xl font-bold tracking-tight mb-4 font-editorial"
                        style={{ color: "var(--color-text-primary)" }}
                    >
                        Everything you need to derisk your business.
                    </h2>
                    <p className="text-base sm:text-lg max-w-2xl mx-auto" style={{ color: "var(--color-text-secondary)" }}>
                        Deep intelligence packaged into actionable, data-backed strategic clarity.
                    </p>
                </div>

                {/* 2x2 Feature Cards Matching Artwork */}
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
                    {deepFeatures.map((feat, i) => (
                        <motion.div
                            key={feat.id}
                            initial={{ opacity: 0, y: 30 }}
                            whileInView={{ opacity: 1, y: 0 }}
                            viewport={{ once: true }}
                            transition={{ delay: i * 0.12, duration: 0.6 }}
                            className="rounded-3xl border overflow-hidden group sunset-card flex flex-col justify-between"
                        >
                            <div className="p-8 pb-4">
                                <div className="mb-4">
                                    <span className="text-xs font-bold uppercase tracking-wider px-3 py-1 rounded-full sunset-badge">
                                        {feat.tag}
                                    </span>
                                </div>
                                <h3
                                    className="text-2xl font-bold mb-2 font-editorial"
                                    style={{ color: "var(--color-text-primary)" }}
                                >
                                    {feat.title}
                                </h3>
                                <p className="text-sm sm:text-base leading-relaxed" style={{ color: "var(--color-text-secondary)" }}>
                                    {feat.desc}
                                </p>
                            </div>

                            {/* Themed Illustration Artwork Display */}
                            <div className="p-4 sm:p-6 pt-2">
                                <div className="relative w-full h-[280px] sm:h-[320px] md:h-[350px] rounded-2xl flex items-center justify-center bg-transparent">
                                    <div className="relative w-full h-full flex items-center justify-center">
                                        <Image
                                            src={isDark ? feat.darkImage : feat.lightImage}
                                            alt={feat.alt}
                                            fill
                                            sizes="(max-width: 768px) 100vw, 50vw"
                                            className="object-contain object-center"
                                        />
                                    </div>
                                </div>
                            </div>
                        </motion.div>
                    ))}
                </div>
            </section>

            {/* ─── 7. The Metric — Startup Success Score ───────────────────── */}
            <section
                className="border-t py-28 transition-colors"
                style={{
                    borderColor: "var(--color-border)",
                    backgroundColor: isDark ? "rgba(16, 11, 32, 0.45)" : "rgba(241, 233, 252, 0.55)"
                }}
            >
                <div className="max-w-7xl mx-auto px-6">
                    <div
                        className="rounded-3xl border overflow-hidden relative shadow-2xl p-8 sm:p-14 lg:p-16 sunset-card"
                        style={{
                            borderColor: "var(--color-border)",
                            background: isDark
                                ? "linear-gradient(145deg, #100B20 0%, #070611 100%)"
                                : "linear-gradient(145deg, #FFFFFF 0%, #FAF6FE 100%)"
                        }}
                    >
                        {/* Ambient Glow */}
                        <div className="absolute top-0 right-0 w-[500px] h-[500px] bg-[#8B5CF6]/15 rounded-full blur-[120px] pointer-events-none" />

                        <div className="grid lg:grid-cols-2 gap-12 items-center relative z-10">
                            <div>
                                <div className="inline-flex items-center gap-2 px-3.5 py-1 rounded-full text-xs font-bold uppercase tracking-widest mb-6 sunset-badge">
                                    The Metric
                                </div>
                                <h2
                                    className="text-3xl sm:text-5xl font-bold tracking-tight mb-6 font-editorial"
                                    style={{ color: "var(--color-text-primary)" }}
                                >
                                    What's Your Startup's Success Score?
                                </h2>
                                <p
                                    className="text-base sm:text-lg mb-8 leading-relaxed"
                                    style={{ color: "var(--color-text-secondary)" }}
                                >
                                    Our proprietary Viability Engine evaluates your startup across 7 distinct dimensions, weighing thousands of data points to generate an algorithmic success probability score.
                                </p>

                                {/* 7 Dimensions Badges */}
                                <div className="flex flex-wrap gap-2 mb-8">
                                    {[
                                        "Market Sizing",
                                        "Moat Durability",
                                        "Monetization",
                                        "Value Clarity",
                                        "Timing & Trends",
                                        "Differentiation",
                                        "Execution Risk"
                                    ].map((dim) => (
                                        <span
                                            key={dim}
                                            className="px-3 py-1 rounded-lg text-xs font-medium border"
                                            style={{
                                                backgroundColor: "var(--color-canvas)",
                                                borderColor: "var(--color-border)",
                                                color: "var(--color-text-secondary)"
                                            }}
                                        >
                                            {dim}
                                        </span>
                                    ))}
                                </div>

                                {/* Benchmark Badges */}
                                <div className="flex items-center gap-4 pt-4 border-t" style={{ borderColor: "var(--color-border)" }}>
                                    <div className="flex -space-x-3">
                                        <div className="w-11 h-11 rounded-full border-2 border-[var(--color-canvas)] bg-emerald-500 text-white flex items-center justify-center font-bold text-sm shadow-md">
                                            92
                                        </div>
                                        <div className="w-11 h-11 rounded-full border-2 border-[var(--color-canvas)] bg-amber-500 text-white flex items-center justify-center font-bold text-sm shadow-md">
                                            64
                                        </div>
                                        <div className="w-11 h-11 rounded-full border-2 border-[var(--color-canvas)] bg-purple-600 text-white flex items-center justify-center font-bold text-sm shadow-md">
                                            88
                                        </div>
                                    </div>
                                    <div className="text-xs sm:text-sm font-medium" style={{ color: "var(--color-text-muted)" }}>
                                        Benchmarked against 10,000+ startups.{" "}
                                        <span className="block text-xs opacity-75">(Illustrative benchmark scale)</span>
                                    </div>
                                </div>
                            </div>

                            {/* Viability Engine Orbital Visualization */}
                            <div className="relative w-full flex items-center justify-center">
                                <div
                                    className="rounded-2xl border overflow-hidden shadow-2xl w-full flex items-center justify-center"
                                    style={{
                                        borderColor: "var(--color-border)",
                                        backgroundColor: isDark ? "#070512" : "#F7F2FD"
                                    }}
                                >
                                    <Image
                                        src={isDark ? marketingImages.viability_orbits.dark : marketingImages.viability_orbits.light}
                                        alt={marketingImages.viability_orbits.alt}
                                        width={1376}
                                        height={768}
                                        priority
                                        className="w-full h-auto max-w-full block object-contain object-center"
                                    />
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </section>

            {/* ─── 8. FAQ ─────────────────────────────────────────────────── */}
            <section
                id="faq"
                className="max-w-4xl mx-auto px-6 py-28 border-t transition-colors"
                style={{ borderColor: "var(--color-border)" }}
            >
                <div className="text-center mb-16">
                    <div className="inline-flex items-center gap-2 px-3.5 py-1 rounded-full text-xs font-bold uppercase tracking-widest mb-4 sunset-badge">
                        FAQ
                    </div>
                    <h2
                        className="text-3xl sm:text-5xl font-bold tracking-tight mb-4 font-editorial"
                        style={{ color: "var(--color-text-primary)" }}
                    >
                        Frequently Asked Questions
                    </h2>
                    <p className="text-base sm:text-lg" style={{ color: "var(--color-text-secondary)" }}>
                        Everything you need to know about the platform and how it handles your data.
                    </p>
                </div>

                <div className="flex flex-col">
                    {faqs.map((faq, i) => (
                        <FAQItem key={i} faq={faq} i={i} />
                    ))}
                </div>
            </section>

            {/* ─── 9. Final CTA ───────────────────────────────────────────── */}
            <section
                className="relative isolate text-center py-36 sm:py-44 px-6 overflow-hidden border-t transition-colors"
                style={{ borderColor: "var(--color-border)" }}
            >
                {/* CTA Sunset Artwork Background */}
                <div className="absolute inset-0 z-0 overflow-hidden pointer-events-none">
                    <Image
                        key={isDark ? "cta-bg-dark" : "cta-bg-light"}
                        src={isDark ? marketingImages.cta_sunset_bg.dark : marketingImages.cta_sunset_bg.light}
                        alt={marketingImages.cta_sunset_bg.alt}
                        fill
                        priority
                        sizes="100vw"
                        className="object-cover object-center"
                    />
                    <div
                        className="absolute inset-0 z-[1]"
                        style={{
                            background: isDark
                                ? "linear-gradient(to bottom, rgba(7, 6, 17, 0.35) 0%, rgba(7, 6, 17, 0.12) 40%, rgba(7, 6, 17, 0.5) 100%)"
                                : "linear-gradient(to bottom, rgba(251, 248, 255, 0.35) 0%, rgba(251, 248, 255, 0.1) 40%, rgba(251, 248, 255, 0.5) 100%)"
                        }}
                    />
                </div>

                <div className="max-w-3xl mx-auto relative z-10">
                    <h2
                        className="text-4xl sm:text-6xl font-bold tracking-tight mb-6 font-editorial"
                        style={{ color: "var(--color-text-primary)" }}
                    >
                        Ready to meet your <br className="hidden sm:block" />
                        <span className="sunset-gradient-hero">AI co-founder?</span>
                    </h2>
                    <p
                        className="text-base sm:text-xl max-w-xl mx-auto mb-10 leading-relaxed font-normal"
                        style={{ color: "var(--color-text-secondary)" }}
                    >
                        Join ambitious founders using VORA to validate ideas, build pitch decks, and raise capital faster.
                    </p>
                    <Link
                        href={user ? "/dashboard" : "/auth/register"}
                        className="inline-flex items-center gap-3 px-8 sm:px-10 py-4 sm:py-5 rounded-2xl font-bold text-base sm:text-lg transition-all duration-300 hover:scale-[1.03] shadow-2xl text-white bg-gradient-to-r from-[#8B5CF6] via-[#B77AFF] to-[#F2A2E8]"
                    >
                        <span>{user ? "Go to Dashboard" : "Get Started for Free"}</span>
                        <ArrowRight className="w-5 h-5" />
                    </Link>
                </div>
            </section>

            {/* ─── 10. Footer ─────────────────────────────────────────────── */}
            <footer
                className="border-t pt-20 pb-12 transition-colors"
                style={{
                    borderColor: "var(--color-border)",
                    backgroundColor: isDark ? "rgba(16, 11, 32, 0.6)" : "rgba(241, 233, 252, 0.5)"
                }}
            >
                <div className="max-w-7xl mx-auto px-6 grid grid-cols-1 md:grid-cols-4 gap-12 mb-16">
                    {/* Brand Info */}
                    <div className="md:col-span-2">
                        <Link href="/" className="flex items-center gap-3 mb-5 group" aria-label="VORA Homepage">
                            <VoraLogo className="w-7 h-7" />
                            <span
                                className="text-2xl font-bold tracking-tight font-editorial"
                                style={{ color: "var(--color-text-primary)" }}
                            >
                                VORA
                            </span>
                        </Link>
                        <p
                            className="text-sm max-w-sm leading-relaxed"
                            style={{ color: "var(--color-text-secondary)" }}
                        >
                            The multi-agent startup validation platform powered by Google Gemini and live real-world intelligence. Objective truth for ambitious founders.
                        </p>
                    </div>

                    {/* Product Links */}
                    <div>
                        <h4
                            className="font-semibold mb-4 text-sm uppercase tracking-wider font-editorial"
                            style={{ color: "var(--color-text-primary)" }}
                        >
                            Product
                        </h4>
                        <ul className="space-y-3 text-sm" style={{ color: "var(--color-text-secondary)" }}>
                            <li>
                                <a href="#how-it-works" className="hover:text-[#8B5CF6] transition-colors">
                                    How it works
                                </a>
                            </li>
                            <li>
                                <a href="#agents" className="hover:text-[#8B5CF6] transition-colors">
                                    Agents
                                </a>
                            </li>
                            <li>
                                <a href="#features" className="hover:text-[#8B5CF6] transition-colors">
                                    Features
                                </a>
                            </li>
                            <li>
                                <a href="#faq" className="hover:text-[#8B5CF6] transition-colors">
                                    FAQ
                                </a>
                            </li>
                            <li>
                                <Link href="/dashboard" className="hover:text-[#8B5CF6] transition-colors">
                                    Dashboard
                                </Link>
                            </li>
                        </ul>
                    </div>

                    {/* Legal Links */}
                    <div>
                        <h4
                            className="font-semibold mb-4 text-sm uppercase tracking-wider font-editorial"
                            style={{ color: "var(--color-text-primary)" }}
                        >
                            Legal
                        </h4>
                        <ul className="space-y-3 text-sm" style={{ color: "var(--color-text-secondary)" }}>
                            <li>
                                <Link href="/privacy" className="hover:text-[#8B5CF6] transition-colors">
                                    Privacy Policy
                                </Link>
                            </li>
                            <li>
                                <Link href="/terms" className="hover:text-[#8B5CF6] transition-colors">
                                    Terms of Service
                                </Link>
                            </li>
                        </ul>
                    </div>

                </div>

                {/* Bottom Copyright */}
                <div
                    className="max-w-7xl mx-auto px-6 pt-8 border-t flex flex-col sm:flex-row items-center justify-between gap-4 text-xs"
                    style={{
                        borderColor: "var(--color-border)",
                        color: "var(--color-text-muted)"
                    }}
                >
                    <p>© 2026 VORA. All rights reserved.</p>
                    <div className="flex items-center gap-6">
                        <Link href="/privacy" className="hover:underline">Privacy</Link>
                        <Link href="/terms" className="hover:underline">Terms</Link>
                    </div>
                </div>
            </footer>
        </div>
    );
}
