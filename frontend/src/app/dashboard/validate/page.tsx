"use client";
import { useState, useRef, useEffect } from "react";
import { useRouter } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import {
    Zap, ChevronRight, AlertCircle, CheckCircle2, Loader2,
    Brain, TrendingUp, Users, Shield, DollarSign, Target, Lightbulb, BarChart3, FileText,
    Sparkles, Check, ChevronDown, CreditCard, GraduationCap, HeartPulse, ShoppingCart, Bot,
    Settings, Globe
} from "lucide-react";
import { validationApi } from "@/lib/api";
import { AgentEvent } from "@/types/report";
import { CustomSelect } from "@/components/ui/custom-select";
import { CountryFlag } from "@/components/ui/CountryFlag";

const INDUSTRIES = [
    "SaaS / Software", "EdTech", "FinTech", "HealthTech", "E-commerce",
    "AI / Machine Learning", "CleanTech", "FoodTech", "LegalTech", "HRTech",
    "PropTech", "AgriTech", "BioTech", "DeepTech", "Gaming", "Media", "Other"
];

const COUNTRIES_OPTIONS = [
    { value: "India", label: "India", icon: <CountryFlag country="India" /> },
    { value: "United States", label: "United States", icon: <CountryFlag country="United States" /> },
    { value: "United Kingdom", label: "United Kingdom", icon: <CountryFlag country="United Kingdom" /> },
    { value: "Germany", label: "Germany", icon: <CountryFlag country="Germany" /> },
    { value: "Singapore", label: "Singapore", icon: <CountryFlag country="Singapore" /> },
    { value: "Canada", label: "Canada", icon: <CountryFlag country="Canada" /> },
    { value: "Australia", label: "Australia", icon: <CountryFlag country="Australia" /> },
    { value: "UAE", label: "UAE", icon: <CountryFlag country="UAE" /> },
    { value: "Brazil", label: "Brazil", icon: <CountryFlag country="Brazil" /> },
    { value: "Indonesia", label: "Indonesia", icon: <CountryFlag country="Indonesia" /> },
    { value: "Other", label: "Other", icon: <CountryFlag country="Other" /> },
];

// ─── Quick-start templates ────────────────────────────────────────────────────
interface Template {
    label: string;
    icon: any;
    iconColor: string;
    fields: {
        startup_name: string;
        idea: string;
        industry: string;
        target_customers: string;
        target_country: string;
        business_model: string;
    };
}

const TEMPLATES: Template[] = [
    {
        label: "B2B SaaS",
        icon: Zap,
        iconColor: "text-amber-500",
        fields: {
            startup_name: "Real-time dynamic pricing engine",
            idea: "Real-time dynamic pricing engine for cross-border SaaS products",
            industry: "SaaS / Software",
            target_customers: "e.g. Small business owners in retail, aged 25-45, tech-savvy",
            target_country: "India",
            business_model: "e.g. SaaS subscription $29/month, freemium with paid tiers",
        },
    },
    {
        label: "FinTech",
        icon: CreditCard,
        iconColor: "text-blue-500",
        fields: {
            startup_name: "ClearPay",
            idea: "A Buy Now Pay Later (BNPL) platform for Indian college students and young professionals. Users get instant credit up to ₹50,000 for education fees, gadgets, and skill courses, with 0% interest if repaid within 30 days and flexible EMI after.",
            industry: "FinTech",
            target_customers: "College students and first-job professionals aged 18-28 in tier-1 and tier-2 Indian cities",
            target_country: "India",
            business_model: "Revenue from merchant fees (2-3%), late payment fees, and premium credit line subscription ₹99/month",
        },
    },
    {
        label: "EdTech",
        icon: GraduationCap,
        iconColor: "text-purple-500",
        fields: {
            startup_name: "SkillForge",
            idea: "A microlearning platform that delivers 5-minute daily AI-personalized lessons for working professionals who want to upskill in data science, product management, or digital marketing. Uses spaced repetition and gamification to ensure 90-day skill completion rates.",
            industry: "EdTech",
            target_customers: "Working professionals aged 25-40 looking to switch careers or get promoted, with limited study time",
            target_country: "India",
            business_model: "Freemium — 3 free lessons/day, ₹499/month for unlimited access and certification",
        },
    },
    {
        label: "HealthTech",
        icon: HeartPulse,
        iconColor: "text-pink-500",
        fields: {
            startup_name: "MindBridge",
            idea: "A mental health platform connecting users with licensed therapists via video, chat, and AI journaling tools. Focuses on corporate employee wellness programs with HIPAA compliance, burnout detection via mood tracking, and anonymous peer support groups.",
            industry: "HealthTech",
            target_customers: "HR managers at mid-to-large companies (500+ employees) and individual employees struggling with work stress",
            target_country: "United States",
            business_model: "B2B enterprise subscription $8/employee/month, and B2C individual plan $49/month",
        },
    },
    {
        label: "E-commerce",
        icon: ShoppingCart,
        iconColor: "text-orange-500",
        fields: {
            startup_name: "GreenCart",
            idea: "A sustainable D2C e-commerce platform exclusively selling certified eco-friendly everyday products — home care, personal care, and kitchen essentials. Every purchase plants a tree. Carbon-neutral delivery and zero-plastic packaging guarantee.",
            industry: "E-commerce",
            target_customers: "Environmentally conscious urban consumers aged 25-45, primarily women, earning above average income",
            target_country: "United Kingdom",
            business_model: "Product margins (40-60%), subscription box ₹999/month, brand partnerships and white-labelling",
        },
    },
    {
        label: "AI / ML",
        icon: Bot,
        iconColor: "text-purple-600 dark:text-purple-400",
        fields: {
            startup_name: "DocuSense AI",
            idea: "An AI document intelligence platform that lets businesses upload contracts, invoices, and legal documents and instantly extract, summarize, and query them in plain English. Uses RAG architecture with fine-tuned LLMs to achieve 99% extraction accuracy on structured documents.",
            industry: "AI / Machine Learning",
            target_customers: "Legal teams, finance departments, and procurement managers at mid-market companies processing 50+ documents/week",
            target_country: "United States",
            business_model: "Usage-based pricing $0.10/page processed, plus $299/month base SaaS fee for API access",
        },
    },
];

const AGENT_ICONS: Record<string, any> = {
    "Orchestrator": Zap,
    "Market Intelligence": TrendingUp,
    "Competitor Intelligence": Target,
    "SWOT Analysis": BarChart3,
    "Customer Personas": Users,
    "Revenue Models": DollarSign,
    "Risk Assessment": Shield,
    "Idea Refinement": Lightbulb,
    "Viability Scoring": Brain,
    "Report Generator": FileText,
};

interface AgentStatus {
    name: string;
    status: "pending" | "running" | "completed" | "failed";
    message: string;
    data?: any;
}

const INITIAL_AGENTS: AgentStatus[] = [
    { name: "Orchestrator", status: "pending", message: "" },
    { name: "Market Intelligence", status: "pending", message: "" },
    { name: "Competitor Intelligence", status: "pending", message: "" },
    { name: "SWOT Analysis", status: "pending", message: "" },
    { name: "Customer Personas", status: "pending", message: "" },
    { name: "Revenue Models", status: "pending", message: "" },
    { name: "Risk Assessment", status: "pending", message: "" },
    { name: "Idea Refinement", status: "pending", message: "" },
    { name: "Viability Scoring", status: "pending", message: "" },
];

function RocketIllustration() {
    return (
        <div className="relative w-44 h-24 hidden md:block select-none pointer-events-none">
            <svg viewBox="0 0 200 110" fill="none" xmlns="http://www.w3.org/2000/svg" className="w-full h-full overflow-visible">
                <defs>
                    <linearGradient id="planet-grad" x1="0" y1="110" x2="200" y2="40" gradientUnits="userSpaceOnUse">
                        <stop stopColor="#E6DCFD" stopOpacity="0.85" />
                        <stop offset="0.6" stopColor="#F5D6F2" stopOpacity="0.6" />
                        <stop offset="1" stopColor="#F8D0E5" stopOpacity="0.3" />
                    </linearGradient>
                    <linearGradient id="cloud-grad" x1="50" y1="90" x2="180" y2="110" gradientUnits="userSpaceOnUse">
                        <stop stopColor="#FFFFFF" stopOpacity="0.95" />
                        <stop offset="1" stopColor="#EDE4F8" stopOpacity="0.85" />
                    </linearGradient>
                    <linearGradient id="rocket-body" x1="120" y1="30" x2="165" y2="75" gradientUnits="userSpaceOnUse">
                        <stop stopColor="#FFFFFF" />
                        <stop offset="0.4" stopColor="#EADFFB" />
                        <stop offset="1" stopColor="#9B6DE0" />
                    </linearGradient>
                    <linearGradient id="rocket-accent" x1="130" y1="20" x2="160" y2="50" gradientUnits="userSpaceOnUse">
                        <stop stopColor="#7650B8" />
                        <stop offset="1" stopColor="#582C9E" />
                    </linearGradient>
                    <linearGradient id="plume-grad" x1="130" y1="65" x2="80" y2="100" gradientUnits="userSpaceOnUse">
                        <stop stopColor="#FFDC73" />
                        <stop offset="0.3" stopColor="#FFA67A" />
                        <stop offset="0.7" stopColor="#F472B6" />
                        <stop offset="1" stopColor="#C084FC" stopOpacity="0" />
                    </linearGradient>
                </defs>

                {/* Horizon curve */}
                <path d="M40 110 C80 65, 150 60, 200 75 L200 110 Z" fill="url(#planet-grad)" />

                {/* Soft clouds along horizon */}
                <ellipse cx="80" cy="105" rx="30" ry="14" fill="url(#cloud-grad)" />
                <ellipse cx="120" cy="102" rx="36" ry="16" fill="url(#cloud-grad)" />
                <ellipse cx="165" cy="104" rx="32" ry="15" fill="url(#cloud-grad)" />
                <ellipse cx="195" cy="100" rx="20" ry="12" fill="url(#cloud-grad)" />

                {/* Stars / Sparkles */}
                <path d="M60 45 L62 50 L67 52 L62 54 L60 59 L58 54 L53 52 L58 50 Z" fill="#9B6DE0" opacity="0.8" />
                <path d="M100 25 L101.5 29 L105.5 30.5 L101.5 32 L100 36 L98.5 32 L94.5 30.5 L98.5 29 Z" fill="#F472B6" opacity="0.85" />
                <path d="M185 30 L186 33 L189 34 L186 35 L185 38 L184 35 L181 34 L184 33 Z" fill="#FFDC73" opacity="0.9" />
                <circle cx="115" cy="45" r="1.5" fill="#C084FC" opacity="0.7" />
                <circle cx="48" cy="70" r="1.2" fill="#7650B8" opacity="0.6" />

                {/* Rocket flame plume */}
                <path d="M125 58 Q105 75 75 92 Q105 82 120 66 Z" fill="url(#plume-grad)" />
                <path d="M122 60 Q110 72 90 84 Q110 76 119 65 Z" fill="#FFF5D6" opacity="0.9" />

                {/* Rocket group rotated at 45 deg */}
                <g transform="translate(138, 48) rotate(-45)">
                    {/* Left & right fins */}
                    <path d="M-8 12 L-16 22 L-6 20 Z" fill="url(#rocket-accent)" />
                    <path d="M8 12 L16 22 L6 20 Z" fill="url(#rocket-accent)" />
                    {/* Main fuselage */}
                    <path d="M0 -22 C10 -10, 10 12, 6 22 L-6 22 C-10 12, -10 -10, 0 -22 Z" fill="url(#rocket-body)" />
                    {/* Nose cone tip */}
                    <path d="M0 -22 C5 -16, 6 -10, 6 -6 L-6 -6 C-6 -10, -5 -16, 0 -22 Z" fill="url(#rocket-accent)" />
                    {/* Porthole window */}
                    <circle cx="0" cy="4" r="4.5" fill="#7650B8" />
                    <circle cx="0" cy="4" r="3" fill="#E6DCFD" />
                    <circle cx="1" cy="3" r="1" fill="#FFFFFF" />
                </g>
            </svg>
        </div>
    );
}

export default function ValidatePage() {
    const router = useRouter();
    const [step, setStep] = useState<"form" | "progress">("form");
    const [projectId, setProjectId] = useState("");
    const [agents, setAgents] = useState<AgentStatus[]>(INITIAL_AGENTS);
    const [reportId, setReportId] = useState<string | null>(null);
    const [selectedTemplate, setSelectedTemplate] = useState<string | null>("B2B SaaS");
    const [form, setForm] = useState({
        startup_name: "Real-time dynamic pricing engine",
        idea: "Real-time dynamic pricing engine for cross-border SaaS products",
        industry: "SaaS / Software",
        target_customers: "e.g. Small business owners in retail, aged 25-45, tech-savvy",
        target_country: "India",
        business_model: "e.g. SaaS subscription $29/month, freemium with paid tiers",
        current_stage: "",
        key_competitors: "",
        unique_differentiator: "",
    });
    const [showAdvanced, setShowAdvanced] = useState(false);
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);
    const wsRef = useRef<WebSocket | null>(null);

    useEffect(() => {
        if (typeof window !== 'undefined') {
            const params = new URLSearchParams(window.location.search);
            const queryIdea = params.get('idea');
            const storedIdea = localStorage.getItem('vora_pending_idea');
            const incoming = queryIdea || storedIdea;
            if (incoming) {
                setForm(prev => ({
                    ...prev,
                    idea: incoming,
                    startup_name: prev.startup_name || (incoming.length > 30 ? incoming.slice(0, 30) + '...' : incoming)
                }));
                localStorage.removeItem('vora_pending_idea');
            }
        }
    }, []);

    const applyTemplate = (t: Template) => {
        setSelectedTemplate(t.label);
        setForm({
            ...t.fields,
            current_stage: "",
            key_competitors: "",
            unique_differentiator: ""
        });
        setError("");
    };

    const clearTemplate = () => {
        setSelectedTemplate(null);
        setForm({
            startup_name: "",
            idea: "",
            industry: "SaaS / Software",
            target_customers: "",
            target_country: "India",
            business_model: "",
            current_stage: "",
            key_competitors: "",
            unique_differentiator: ""
        });
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError("");
        setLoading(true);
        try {
            const res = await validationApi.validate(form);
            const pid = res.data.project_id;
            setProjectId(pid);
            setStep("progress");
            connectWebSocket(pid);
        } catch (err: any) {
            setError(err?.response?.data?.detail || "Failed to start validation");
        } finally {
            setLoading(false);
        }
    };

    const connectWebSocket = (pid: string) => {
        const wsUrl = (process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000").replace("https", "wss").replace("http", "ws");
        const ws = new WebSocket(`${wsUrl}/ws/validation/${pid}`);
        wsRef.current = ws;

        ws.onmessage = (evt) => {
            try {
                const event: AgentEvent = JSON.parse(evt.data);
                if (event.type === "agent_progress" && event.agent) {
                    setAgents((prev) =>
                        prev.map((a) =>
                            a.name === event.agent
                                ? { ...a, status: (event.status as any) || "running", message: event.message || "", data: event.data }
                                : a
                        )
                    );
                    if (event.agent === "Orchestrator" && event.status === "completed" && event.data?.report_id) {
                        setReportId(event.data.report_id as string);
                        ws.close();
                    }
                }
            } catch { }
        };

        ws.onerror = () => {
            setError("WebSocket connection issue. Polling for completion...");
        };

        const ping = setInterval(() => {
            if (ws.readyState === WebSocket.OPEN) ws.send("ping");
        }, 30000);

        ws.onclose = () => clearInterval(ping);
    };

    useEffect(() => {
        return () => wsRef.current?.close();
    }, []);

    useEffect(() => {
        if (!projectId || reportId) return;
        if (step !== "progress") return;

        const pollInterval = setInterval(async () => {
            try {
                const statusRes = await validationApi.getProjectStatus(projectId);
                const status = statusRes.data.status;
                if (status === "completed") {
                    try {
                        const reportRes = await validationApi.getProjectReport(projectId);
                        const rid = reportRes.data?.report_id;
                        if (rid) {
                            setReportId(rid);
                            clearInterval(pollInterval);
                        }
                    } catch {
                        // Report not inserted yet — will retry next tick
                    }
                } else if (status === "failed") {
                    setError("Validation pipeline failed. Please check your API keys and try again.");
                    clearInterval(pollInterval);
                }
            } catch { }
        }, 8000);

        return () => clearInterval(pollInterval);
    }, [projectId, step, reportId]);

    const completedCount = agents.filter((a) => a.status === "completed").length;

    return (
        <div className="min-h-screen py-8 px-4 sm:px-6 lg:px-8">
            <AnimatePresence mode="wait">
                {step === "form" ? (
                    <motion.div
                        key="form"
                        initial={{ opacity: 0, y: 15 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0, y: -15 }}
                        className="max-w-4xl mx-auto space-y-6"
                    >
                        {/* Header Banner */}
                        <div className="flex items-center justify-between">
                            <div className="flex items-start gap-4">
                                <div
                                    className="w-12 h-12 rounded-2xl flex items-center justify-center shrink-0 shadow-sm border transition-colors"
                                    style={{
                                        backgroundColor: "var(--color-surface)",
                                        borderColor: "var(--color-border)",
                                    }}
                                >
                                    <Zap className="w-6 h-6" style={{ color: "var(--color-accent)" }} />
                                </div>
                                <div>
                                    <h1 className="text-3xl font-bold tracking-tight" style={{ color: "var(--color-text-primary)" }}>
                                        Validate your{" "}
                                        <span
                                            className="bg-clip-text text-transparent"
                                            style={{
                                                backgroundImage: "linear-gradient(135deg, #7650B8 0%, #A855F7 100%)",
                                            }}
                                        >
                                            startup
                                        </span>
                                    </h1>
                                    <p className="text-sm mt-1" style={{ color: "var(--color-text-secondary)" }}>
                                        Fill in the details below. Our 9 AI agents will analyze your startup comprehensively.
                                    </p>
                                </div>
                            </div>

                            {/* Decorative Rocket Illustration */}
                            <RocketIllustration />
                        </div>

                        {/* Card 1: Quick-start templates */}
                        <div
                            className="rounded-3xl p-6 sm:p-7 shadow-xs border transition-colors"
                            style={{
                                backgroundColor: "var(--color-surface)",
                                borderColor: "var(--color-border)",
                            }}
                        >
                            <div className="flex items-center justify-between mb-4">
                                <div className="flex items-center gap-2">
                                    <Sparkles className="w-4 h-4" style={{ color: "var(--color-accent)" }} />
                                    <span className="text-sm font-bold" style={{ color: "var(--color-text-primary)" }}>
                                        Quick-start templates
                                    </span>
                                    <span className="text-xs hidden sm:inline" style={{ color: "var(--color-text-secondary)" }}>
                                        — click to auto-fill the form
                                    </span>
                                </div>
                                <div
                                    className="px-3.5 py-1 rounded-full text-xs font-medium border"
                                    style={{
                                        backgroundColor: "var(--color-canvas)",
                                        borderColor: "var(--color-border)",
                                        color: "var(--color-text-secondary)",
                                    }}
                                >
                                    Pick a template (optional)
                                </div>
                            </div>

                            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
                                {TEMPLATES.map((t) => {
                                    const isSelected = selectedTemplate === t.label;
                                    const IconComponent = t.icon;
                                    return (
                                        <button
                                            key={t.label}
                                            type="button"
                                            onClick={() => applyTemplate(t)}
                                            className="rounded-2xl py-4 px-3 flex flex-col items-center justify-center gap-2 transition-all duration-200 cursor-pointer relative"
                                            style={isSelected ? {
                                                border: "2px solid var(--color-accent)",
                                                backgroundColor: "color-mix(in srgb, var(--color-accent) 8%, var(--color-surface))",
                                                boxShadow: "0 4px 16px rgba(118, 80, 184, 0.15)",
                                            } : {
                                                border: "1px solid var(--color-border)",
                                                backgroundColor: "var(--color-canvas)",
                                            }}
                                        >
                                            <div className="w-6 h-6 flex items-center justify-center">
                                                <IconComponent className={`w-5 h-5 ${t.iconColor}`} />
                                            </div>
                                            <span
                                                className={`text-xs ${isSelected ? "font-bold" : "font-medium"}`}
                                                style={{
                                                    color: isSelected ? "var(--color-accent)" : "var(--color-text-primary)",
                                                }}
                                            >
                                                {t.label}
                                            </span>
                                        </button>
                                    );
                                })}
                            </div>

                            {selectedTemplate && (
                                <div
                                    className="mt-3.5 flex items-center justify-between text-xs px-3.5 py-2 rounded-xl border"
                                    style={{
                                        backgroundColor: "color-mix(in srgb, var(--color-accent) 6%, var(--color-surface))",
                                        borderColor: "color-mix(in srgb, var(--color-accent) 25%, transparent)",
                                        color: "var(--color-accent)",
                                    }}
                                >
                                    <div className="flex items-center gap-2">
                                        <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
                                        <span>Template applied: <strong>{selectedTemplate}</strong></span>
                                    </div>
                                    <button
                                        type="button"
                                        onClick={clearTemplate}
                                        className="font-semibold underline hover:text-red-500 transition-colors"
                                    >
                                        Clear template
                                    </button>
                                </div>
                            )}
                        </div>

                        {error && (
                            <div className="flex items-center gap-2 text-sm rounded-2xl px-4 py-3 bg-red-50 border border-red-200 text-red-700 dark:bg-red-500/10 dark:border-red-500/20 dark:text-red-400">
                                <AlertCircle className="w-4 h-4 shrink-0" /> {error}
                            </div>
                        )}

                        {/* Card 2: Startup Information Form */}
                        <form onSubmit={handleSubmit} className="space-y-6">
                            <div
                                className="rounded-3xl p-6 sm:p-7 shadow-xs border transition-colors space-y-6"
                                style={{
                                    backgroundColor: "var(--color-surface)",
                                    borderColor: "var(--color-border)",
                                }}
                            >
                                <div className="flex items-center gap-2">
                                    <FileText className="w-4 h-4" style={{ color: "var(--color-accent)" }} />
                                    <h2 className="font-bold text-base" style={{ color: "var(--color-text-primary)" }}>
                                        Startup information
                                    </h2>
                                </div>

                                <div className="space-y-5">
                                    {/* Row 1: Startup Name + Industry */}
                                    <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                                        <div>
                                            <label className="block text-xs font-semibold mb-1.5" style={{ color: "var(--color-text-primary)" }}>
                                                Startup name *
                                            </label>
                                            <input
                                                required
                                                placeholder="Real-time dynamic pricing engine..."
                                                value={form.startup_name}
                                                onChange={(e) => setForm({ ...form, startup_name: e.target.value })}
                                                className="w-full rounded-xl px-4 py-2.5 text-sm outline-none transition-all placeholder:text-muted-foreground/60"
                                                style={{
                                                    backgroundColor: "var(--color-canvas)",
                                                    border: "1px solid var(--color-border)",
                                                    color: "var(--color-text-primary)",
                                                }}
                                                onFocus={e => {
                                                    e.target.style.borderColor = "var(--color-accent)";
                                                    e.target.style.boxShadow = "0 0 0 3px color-mix(in srgb, var(--color-accent) 15%, transparent)";
                                                }}
                                                onBlur={e => {
                                                    e.target.style.borderColor = "var(--color-border)";
                                                    e.target.style.boxShadow = "none";
                                                }}
                                            />
                                        </div>

                                        <div>
                                            <label className="block text-xs font-semibold mb-1.5" style={{ color: "var(--color-text-primary)" }}>
                                                Industry *
                                            </label>
                                            <CustomSelect
                                                value={form.industry}
                                                onChange={(val) => setForm({ ...form, industry: val })}
                                                options={INDUSTRIES}
                                                placeholder="Select industry..."
                                            />
                                        </div>
                                    </div>

                                    {/* Row 2: Target Country + Target Customers */}
                                    <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                                        <div>
                                            <label className="block text-xs font-semibold mb-1.5" style={{ color: "var(--color-text-primary)" }}>
                                                Target country *
                                            </label>
                                            <CustomSelect
                                                value={form.target_country}
                                                onChange={(val) => setForm({ ...form, target_country: val })}
                                                options={COUNTRIES_OPTIONS}
                                                placeholder="Select country..."
                                            />
                                        </div>

                                        <div>
                                            <label className="block text-xs font-semibold mb-1.5" style={{ color: "var(--color-text-primary)" }}>
                                                Target customers *
                                            </label>
                                            <input
                                                required
                                                placeholder="e.g. Small business owners in retail, aged 25-45, tech-savvy"
                                                value={form.target_customers}
                                                onChange={(e) => setForm({ ...form, target_customers: e.target.value })}
                                                className="w-full rounded-xl px-4 py-2.5 text-sm outline-none transition-all placeholder:text-muted-foreground/60"
                                                style={{
                                                    backgroundColor: "var(--color-canvas)",
                                                    border: "1px solid var(--color-border)",
                                                    color: "var(--color-text-primary)",
                                                }}
                                                onFocus={e => {
                                                    e.target.style.borderColor = "var(--color-accent)";
                                                    e.target.style.boxShadow = "0 0 0 3px color-mix(in srgb, var(--color-accent) 15%, transparent)";
                                                }}
                                                onBlur={e => {
                                                    e.target.style.borderColor = "var(--color-border)";
                                                    e.target.style.boxShadow = "none";
                                                }}
                                            />
                                        </div>
                                    </div>

                                    {/* Row 3: Startup Idea */}
                                    <div>
                                        <label className="block text-xs font-semibold mb-1.5" style={{ color: "var(--color-text-primary)" }}>
                                            Startup idea *
                                        </label>
                                        <textarea
                                            required
                                            rows={3}
                                            minLength={20}
                                            placeholder="Describe your startup idea in detail. What problem does it solve? How does it work?"
                                            value={form.idea}
                                            onChange={(e) => setForm({ ...form, idea: e.target.value })}
                                            className="w-full rounded-2xl px-4 py-3 text-sm outline-none transition-all resize-none min-h-[105px] placeholder:text-muted-foreground/60"
                                            style={{
                                                backgroundColor: "var(--color-canvas)",
                                                border: "1px solid var(--color-border)",
                                                color: "var(--color-text-primary)",
                                            }}
                                            onFocus={e => {
                                                e.target.style.borderColor = "var(--color-accent)";
                                                e.target.style.boxShadow = "0 0 0 3px color-mix(in srgb, var(--color-accent) 15%, transparent)";
                                            }}
                                            onBlur={e => {
                                                e.target.style.borderColor = "var(--color-border)";
                                                e.target.style.boxShadow = "none";
                                            }}
                                        />
                                        <div className="text-right text-xs mt-1 font-medium" style={{ color: "var(--color-text-muted)" }}>
                                            {form.idea.length} chars
                                        </div>
                                    </div>

                                    {/* Row 4: Business Model (optional) */}
                                    <div>
                                        <label className="block text-xs font-semibold mb-1.5" style={{ color: "var(--color-text-primary)" }}>
                                            Business model (optional)
                                        </label>
                                        <input
                                            placeholder="e.g. SaaS subscription $29/month, freemium with paid tiers"
                                            value={form.business_model}
                                            onChange={(e) => setForm({ ...form, business_model: e.target.value })}
                                            className="w-full rounded-xl px-4 py-2.5 text-sm outline-none transition-all placeholder:text-muted-foreground/60"
                                            style={{
                                                backgroundColor: "var(--color-canvas)",
                                                border: "1px solid var(--color-border)",
                                                color: "var(--color-text-primary)",
                                            }}
                                            onFocus={e => {
                                                e.target.style.borderColor = "var(--color-accent)";
                                                e.target.style.boxShadow = "0 0 0 3px color-mix(in srgb, var(--color-accent) 15%, transparent)";
                                            }}
                                            onBlur={e => {
                                                e.target.style.borderColor = "var(--color-border)";
                                                e.target.style.boxShadow = "none";
                                            }}
                                        />
                                    </div>

                                    {/* Row 5: Advanced details Accordion */}
                                    <div>
                                        <button
                                            type="button"
                                            onClick={() => setShowAdvanced(!showAdvanced)}
                                            className="w-full rounded-xl px-4 py-3 text-sm flex items-center justify-between text-left transition-colors border"
                                            style={{
                                                backgroundColor: "var(--color-canvas)",
                                                borderColor: "var(--color-border)",
                                            }}
                                        >
                                            <div className="flex items-center gap-2">
                                                <Settings className="w-4 h-4" style={{ color: "var(--color-accent)" }} />
                                                <span className="font-semibold text-xs" style={{ color: "var(--color-accent)" }}>
                                                    Advanced details
                                                </span>
                                                <span className="text-xs" style={{ color: "var(--color-text-muted)" }}>
                                                    (improves AI accuracy)
                                                </span>
                                            </div>
                                            <ChevronDown
                                                className={`w-4 h-4 transition-transform duration-200 ${showAdvanced ? "rotate-180" : ""}`}
                                                style={{ color: "var(--color-accent)" }}
                                            />
                                        </button>

                                        <AnimatePresence>
                                            {showAdvanced && (
                                                <motion.div
                                                    initial={{ opacity: 0, height: 0 }}
                                                    animate={{ opacity: 1, height: "auto" }}
                                                    exit={{ opacity: 0, height: 0 }}
                                                    className="overflow-hidden"
                                                >
                                                    <div
                                                        className="rounded-2xl p-5 border space-y-4 mt-3"
                                                        style={{
                                                            backgroundColor: "color-mix(in srgb, var(--color-canvas) 70%, var(--color-surface))",
                                                            borderColor: "var(--color-border)",
                                                        }}
                                                    >
                                                        <div className="flex items-center gap-2 text-xs font-semibold" style={{ color: "var(--color-accent)" }}>
                                                            <Globe className="w-3.5 h-3.5" />
                                                            <span>Advanced context</span>
                                                        </div>

                                                        <div>
                                                            <label className="block text-xs font-semibold mb-1.5" style={{ color: "var(--color-text-primary)" }}>
                                                                Current stage <span style={{ color: "var(--color-text-muted)" }}>(optional)</span>
                                                            </label>
                                                            <CustomSelect
                                                                value={form.current_stage}
                                                                onChange={(val) => setForm({ ...form, current_stage: val })}
                                                                options={["Just an Idea", "Building MVP", "Beta Launched", "Early Revenue", "Scaling / Growth"]}
                                                                placeholder="Select your current stage..."
                                                            />
                                                        </div>

                                                        <div>
                                                            <label className="block text-xs font-semibold mb-1.5" style={{ color: "var(--color-text-primary)" }}>
                                                                Key competitors <span style={{ color: "var(--color-text-muted)" }}>(optional)</span>
                                                            </label>
                                                            <input
                                                                placeholder="e.g. Stripe, PayPal, local legacy providers..."
                                                                value={form.key_competitors}
                                                                onChange={(e) => setForm({ ...form, key_competitors: e.target.value })}
                                                                className="w-full rounded-xl px-4 py-2.5 text-sm outline-none transition-all placeholder:text-muted-foreground/60"
                                                                style={{
                                                                    backgroundColor: "var(--color-surface)",
                                                                    border: "1px solid var(--color-border)",
                                                                    color: "var(--color-text-primary)",
                                                                }}
                                                                onFocus={e => {
                                                                    e.target.style.borderColor = "var(--color-accent)";
                                                                    e.target.style.boxShadow = "0 0 0 3px color-mix(in srgb, var(--color-accent) 15%, transparent)";
                                                                }}
                                                                onBlur={e => {
                                                                    e.target.style.borderColor = "var(--color-border)";
                                                                    e.target.style.boxShadow = "none";
                                                                }}
                                                            />
                                                        </div>

                                                        <div>
                                                            <label className="block text-xs font-semibold mb-1.5" style={{ color: "var(--color-text-primary)" }}>
                                                                Unique differentiator <span style={{ color: "var(--color-text-muted)" }}>(optional)</span>
                                                            </label>
                                                            <input
                                                                placeholder="e.g. Proprietary algorithm, deep industry network, 10x cheaper..."
                                                                value={form.unique_differentiator}
                                                                onChange={(e) => setForm({ ...form, unique_differentiator: e.target.value })}
                                                                className="w-full rounded-xl px-4 py-2.5 text-sm outline-none transition-all placeholder:text-muted-foreground/60"
                                                                style={{
                                                                    backgroundColor: "var(--color-surface)",
                                                                    border: "1px solid var(--color-border)",
                                                                    color: "var(--color-text-primary)",
                                                                }}
                                                                onFocus={e => {
                                                                    e.target.style.borderColor = "var(--color-accent)";
                                                                    e.target.style.boxShadow = "0 0 0 3px color-mix(in srgb, var(--color-accent) 15%, transparent)";
                                                                }}
                                                                onBlur={e => {
                                                                    e.target.style.borderColor = "var(--color-border)";
                                                                    e.target.style.boxShadow = "none";
                                                                }}
                                                            />
                                                        </div>
                                                    </div>
                                                </motion.div>
                                            )}
                                        </AnimatePresence>
                                    </div>
                                </div>
                            </div>

                            {/* Full-width "Validate startup" CTA Button */}
                            <button
                                type="submit"
                                disabled={loading}
                                className="w-full rounded-2xl py-3.5 sm:py-4 px-6 flex items-center justify-center gap-2.5 text-white font-semibold text-base transition-all duration-200 shadow-lg hover:brightness-105 active:scale-[0.99] disabled:opacity-50 cursor-pointer"
                                style={{
                                    background: "linear-gradient(135deg, #7650B8 0%, #8B5CF6 50%, #9B6DE0 100%)",
                                    boxShadow: "0 10px 25px -5px rgba(118, 80, 184, 0.4)",
                                }}
                            >
                                {loading ? (
                                    <>
                                        <Loader2 className="w-5 h-5 animate-spin" />
                                        <span>Launching agents...</span>
                                    </>
                                ) : (
                                    <>
                                        <Zap className="w-5 h-5 fill-white/20" />
                                        <span>Validate startup</span>
                                        <ChevronRight className="w-4 h-4 ml-0.5" />
                                    </>
                                )}
                            </button>
                        </form>
                    </motion.div>
                ) : (
                    <motion.div
                        key="progress"
                        initial={{ opacity: 0, y: 15 }}
                        animate={{ opacity: 1, y: 0 }}
                        className="max-w-3xl mx-auto space-y-6"
                    >
                        {/* Progress Header Card */}
                        <div
                            className="rounded-3xl p-6 sm:p-8 border shadow-xs transition-colors"
                            style={{
                                backgroundColor: "var(--color-surface)",
                                borderColor: "var(--color-border)",
                            }}
                        >
                            <div className="flex items-center gap-3 mb-2">
                                <div
                                    className="w-10 h-10 rounded-2xl flex items-center justify-center shrink-0 border"
                                    style={{
                                        backgroundColor: "var(--color-canvas)",
                                        borderColor: "var(--color-border)",
                                        color: "var(--color-accent)",
                                    }}
                                >
                                    <Zap className="w-5 h-5" />
                                </div>
                                <div>
                                    <h1 className="text-2xl font-bold" style={{ color: "var(--color-text-primary)" }}>
                                        Validating "{form.startup_name}"
                                    </h1>
                                    <p className="text-xs" style={{ color: "var(--color-text-secondary)" }}>
                                        9 specialized AI agents are evaluating your startup across market, competitors, risks, and unit economics.
                                    </p>
                                </div>
                            </div>

                            {/* Progress bar */}
                            <div className="mt-5">
                                <div className="h-2 rounded-full overflow-hidden" style={{ backgroundColor: "var(--color-canvas)" }}>
                                    <motion.div
                                        className="h-full rounded-full"
                                        style={{
                                            background: "linear-gradient(135deg, #7650B8 0%, #8B5CF6 50%, #9B6DE0 100%)",
                                        }}
                                        animate={{ width: `${(completedCount / agents.length) * 100}%` }}
                                        transition={{ duration: 0.5 }}
                                    />
                                </div>
                                <div className="flex items-center justify-between text-xs mt-2 font-medium" style={{ color: "var(--color-text-secondary)" }}>
                                    <span>Pipeline progress</span>
                                    <span>{completedCount}/{agents.length} agents complete</span>
                                </div>
                            </div>
                        </div>

                        {/* Agents List */}
                        <div className="space-y-3">
                            {agents.map((agent, idx) => {
                                const Icon = AGENT_ICONS[agent.name] || Brain;
                                const isRunning = agent.status === "running";
                                const isCompleted = agent.status === "completed";
                                const isFailed = agent.status === "failed";

                                return (
                                    <motion.div
                                        key={agent.name}
                                        initial={{ opacity: 0, x: -10 }}
                                        animate={{ opacity: 1, x: 0 }}
                                        transition={{ delay: idx * 0.04 }}
                                        className="rounded-2xl p-4 transition-all duration-200 border"
                                        style={{
                                            backgroundColor: isRunning
                                                ? "color-mix(in srgb, var(--color-accent) 6%, var(--color-surface))"
                                                : isCompleted
                                                ? "color-mix(in srgb, #10b981 5%, var(--color-surface))"
                                                : isFailed
                                                ? "color-mix(in srgb, #ef4444 5%, var(--color-surface))"
                                                : "var(--color-surface)",
                                            borderColor: isRunning
                                                ? "var(--color-accent)"
                                                : isCompleted
                                                ? "rgba(16, 185, 129, 0.3)"
                                                : isFailed
                                                ? "rgba(239, 68, 68, 0.3)"
                                                : "var(--color-border)",
                                        }}
                                    >
                                        <div className="flex items-center gap-3.5">
                                            <div
                                                className="w-10 h-10 rounded-xl flex items-center justify-center shrink-0 border"
                                                style={{
                                                    backgroundColor: isRunning
                                                        ? "color-mix(in srgb, var(--color-accent) 15%, transparent)"
                                                        : isCompleted
                                                        ? "rgba(16, 185, 129, 0.12)"
                                                        : isFailed
                                                        ? "rgba(239, 68, 68, 0.12)"
                                                        : "var(--color-canvas)",
                                                    borderColor: isRunning
                                                        ? "var(--color-accent)"
                                                        : isCompleted
                                                        ? "rgba(16, 185, 129, 0.25)"
                                                        : isFailed
                                                        ? "rgba(239, 68, 68, 0.25)"
                                                        : "var(--color-border)",
                                                }}
                                            >
                                                {isRunning ? (
                                                    <Loader2 className="w-5 h-5 animate-spin" style={{ color: "var(--color-accent)" }} />
                                                ) : isCompleted ? (
                                                    <CheckCircle2 className="w-5 h-5 text-emerald-500" />
                                                ) : isFailed ? (
                                                    <AlertCircle className="w-5 h-5 text-red-500" />
                                                ) : (
                                                    <Icon className="w-5 h-5" style={{ color: "var(--color-text-secondary)" }} />
                                                )}
                                            </div>
                                            <div className="flex-1 min-w-0">
                                                <div className="flex items-center justify-between">
                                                    <span
                                                        className="text-sm font-semibold truncate"
                                                        style={{
                                                            color: isRunning
                                                                ? "var(--color-accent)"
                                                                : isCompleted
                                                                ? "#10b981"
                                                                : isFailed
                                                                ? "#ef4444"
                                                                : "var(--color-text-primary)",
                                                        }}
                                                    >
                                                        {agent.name}
                                                    </span>
                                                    <span
                                                        className="text-xs px-2.5 py-0.5 rounded-full font-medium capitalize"
                                                        style={{
                                                            backgroundColor: isRunning
                                                                ? "color-mix(in srgb, var(--color-accent) 15%, transparent)"
                                                                : isCompleted
                                                                ? "rgba(16, 185, 129, 0.12)"
                                                                : isFailed
                                                                ? "rgba(239, 68, 68, 0.12)"
                                                                : "var(--color-canvas)",
                                                            color: isRunning
                                                                ? "var(--color-accent)"
                                                                : isCompleted
                                                                ? "#10b981"
                                                                : isFailed
                                                                ? "#ef4444"
                                                                : "var(--color-text-secondary)",
                                                        }}
                                                    >
                                                        {agent.status}
                                                    </span>
                                                </div>
                                                {agent.message && (
                                                    <p className="text-xs mt-1 truncate" style={{ color: "var(--color-text-secondary)" }}>
                                                        {agent.message}
                                                    </p>
                                                )}
                                            </div>
                                        </div>
                                    </motion.div>
                                );
                            })}
                        </div>

                        {reportId && (
                            <motion.div
                                initial={{ opacity: 0, scale: 0.96 }}
                                animate={{ opacity: 1, scale: 1 }}
                                className="p-7 rounded-3xl text-center border shadow-md transition-colors"
                                style={{
                                    backgroundColor: "var(--color-surface)",
                                    borderColor: "rgba(16, 185, 129, 0.35)",
                                }}
                            >
                                <div className="w-12 h-12 rounded-full bg-emerald-500/10 flex items-center justify-center mx-auto mb-3">
                                    <CheckCircle2 className="w-7 h-7 text-emerald-500" />
                                </div>
                                <h3 className="text-lg font-bold mb-1" style={{ color: "var(--color-text-primary)" }}>
                                    Validation complete!
                                </h3>
                                <p className="text-xs mb-5" style={{ color: "var(--color-text-secondary)" }}>
                                    All 9 AI agents have finished their analysis. Your interactive startup viability report is ready.
                                </p>
                                <button
                                    onClick={() => router.push(`/dashboard/reports/${reportId}`)}
                                    className="text-white px-7 py-3 rounded-2xl font-semibold text-sm transition-all duration-200 shadow-md hover:brightness-105 active:scale-[0.99] cursor-pointer inline-flex items-center gap-2"
                                    style={{
                                        background: "linear-gradient(135deg, #7650B8 0%, #9B6DE0 100%)",
                                        boxShadow: "0 6px 20px rgba(118, 80, 184, 0.35)",
                                    }}
                                >
                                    <span>View full report</span>
                                    <ChevronRight className="w-4 h-4" />
                                </button>
                            </motion.div>
                        )}
                    </motion.div>
                )}
            </AnimatePresence>
        </div>
    );
}
