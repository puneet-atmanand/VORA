"use client";
import React, { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { motion, useReducedMotion } from "framer-motion";
import { useTheme } from "next-themes";
import { useAuth } from "@/lib/auth-context";
import { Mail, Lock, AlertCircle, Eye, EyeOff, Sun, Moon } from "lucide-react";
import { VoraLogo } from "@/components/ui/VoraLogo";
import { ReportPreview } from "@/components/auth/ReportPreview";

// Centralized API Base URL
const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// Helper for user-friendly error guidance in plain language
function getHelpfulErrorMessage(rawError: string): { title: string; suggestion: string } {
    const lower = (rawError || "").toLowerCase();
    if (lower.includes("invalid credentials") || lower.includes("401") || lower.includes("unauthorized")) {
        return {
            title: "Incorrect email or password",
            suggestion: "Please check your credentials, or select 'Forgot password?' to reset your access.",
        };
    }
    if (lower.includes("google") && (lower.includes("not configured") || lower.includes("support"))) {
        return {
            title: "Google sign-in is currently unavailable",
            suggestion: "Google authentication is not yet enabled on this server. Please sign in with your email and password.",
        };
    }
    if (lower.includes("connect") || lower.includes("network") || lower.includes("failed to fetch")) {
        return {
            title: "Connection problem",
            suggestion: "Unable to connect to the authentication service. Please check your internet connection and try again.",
        };
    }
    return {
        title: "Sign in failed",
        suggestion: rawError || "An unexpected error occurred. Please check your details and try again.",
    };
}

export default function LoginPage() {
    const [form, setForm] = useState({ email: "", password: "" });
    const [showPassword, setShowPassword] = useState(false);
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);
    const [googleLoading, setGoogleLoading] = useState(false);
    const [mounted, setMounted] = useState(false);

    const { login } = useAuth();
    const router = useRouter();
    const { resolvedTheme, setTheme } = useTheme();
    const shouldReduceMotion = useReducedMotion();

    useEffect(() => {
        setMounted(true);
    }, []);

    const isDark = mounted ? resolvedTheme === "dark" : true;

    const handleGoogleLogin = async () => {
        setGoogleLoading(true);
        setError("");
        try {
            const res = await fetch(`${API_URL}/api/auth/google`);
            const data = await res.json();
            if (data.url) {
                window.location.href = data.url;
            } else {
                setError("Google sign-in is not configured. Please contact support.");
            }
        } catch {
            setError("Could not connect to server for Google sign-in.");
        } finally {
            setGoogleLoading(false);
        }
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError("");
        setLoading(true);
        try {
            await login(form.email, form.password);
            router.push("/dashboard");
        } catch (err: unknown) {
            const apiError = err as { response?: { data?: { detail?: string } } };
            setError(apiError?.response?.data?.detail || "Invalid credentials");
        } finally {
            setLoading(false);
        }
    };

    const helpfulError = error ? getHelpfulErrorMessage(error) : null;

    return (
        <main
            className="min-h-screen lg:h-screen lg:max-h-screen lg:overflow-hidden w-full relative flex items-center justify-center p-3 sm:p-4 lg:py-3 lg:px-6 xl:px-8 transition-colors duration-300 font-sans-modern overflow-x-hidden box-border"
            style={{
                backgroundColor: isDark ? "#080517" : "#F4EEFD",
            }}
        >
            {/* ─── Ambient Aurora Background Glows ─── */}
            <div className="absolute inset-0 overflow-hidden pointer-events-none" aria-hidden="true">
                <div
                    className="absolute -top-32 -left-32 w-[500px] h-[500px] rounded-full blur-[110px] transition-opacity duration-500"
                    style={{
                        backgroundColor: isDark ? "rgba(139, 92, 246, 0.28)" : "rgba(183, 122, 255, 0.35)",
                    }}
                />
                <div
                    className="absolute top-1/4 -right-20 w-[550px] h-[550px] rounded-full blur-[120px] transition-opacity duration-500"
                    style={{
                        backgroundColor: isDark ? "rgba(236, 72, 153, 0.22)" : "rgba(255, 182, 218, 0.4)",
                    }}
                />
                <div
                    className="absolute -bottom-32 left-1/4 w-[450px] h-[450px] rounded-full blur-[110px] transition-opacity duration-500"
                    style={{
                        backgroundColor: isDark ? "rgba(124, 58, 237, 0.25)" : "rgba(239, 214, 255, 0.5)",
                    }}
                />
            </div>

            {/* ─── Split Screen Two-Card Grid (Perfect Viewport Fit) ─── */}
            <div className="relative z-10 w-full max-w-[1080px] xl:max-w-[1140px] mx-auto grid grid-cols-1 lg:grid-cols-12 gap-4 lg:gap-6 xl:gap-7 items-stretch justify-center my-auto">
                
                {/* ─── LEFT PANEL: Login Form Card ─── */}
                <motion.section
                    initial={shouldReduceMotion ? { opacity: 1, y: 0 } : { opacity: 0, y: 12 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
                    className="lg:col-span-5 w-full rounded-[24px] xl:rounded-[28px] border transition-all duration-300 flex flex-col justify-between p-5 sm:p-6 xl:p-7 shadow-2xl backdrop-blur-xl"
                    style={{
                        backgroundColor: isDark ? "rgba(17, 13, 39, 0.94)" : "rgba(255, 255, 255, 0.96)",
                        borderColor: isDark ? "#2C2356" : "#EBE3F7",
                        boxShadow: isDark
                            ? "0 20px 50px -15px rgba(0, 0, 0, 0.7), 0 0 35px rgba(139, 92, 246, 0.12)"
                            : "0 20px 50px -15px rgba(139, 92, 246, 0.14), 0 2px 10px rgba(0, 0, 0, 0.02)",
                    }}
                >
                    <div>
                        {/* Header Row: Centered Logo & Wordmark + Corner Theme Toggle */}
                        <header className="relative flex items-center justify-center w-full mb-3.5 xl:mb-5 min-h-[36px]">
                            <Link
                                href="/"
                                className="inline-flex items-center gap-2.5 group focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#8B5CF6] rounded-xl"
                                aria-label="VORA Homepage"
                            >
                                <div className="transition-transform duration-300 group-hover:scale-105 flex items-center">
                                    <VoraLogo className="w-8 h-8" />
                                </div>
                                <span
                                    className="text-[23px] xl:text-[25px] font-bold tracking-tight font-editorial leading-none flex items-center"
                                    style={{ color: isDark ? "#FFFFFF" : "#0C0826" }}
                                >
                                    VORA
                                </span>
                            </Link>

                            {/* Theme Toggle Button pinned to the top-right corner */}
                            <div className="absolute right-0 top-1/2 -translate-y-1/2">
                                {mounted ? (
                                    <button
                                        type="button"
                                        onClick={() => setTheme(isDark ? "light" : "dark")}
                                        aria-label={isDark ? "Switch to light theme" : "Switch to dark theme"}
                                        className="w-9 h-9 rounded-xl border flex items-center justify-center transition-all duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#8B5CF6] hover:scale-105"
                                        style={{
                                            backgroundColor: isDark ? "#171236" : "#F7F3FD",
                                            borderColor: isDark ? "#2C2356" : "#E4DCF2",
                                            color: isDark ? "#FFC6B7" : "#7043AC",
                                        }}
                                    >
                                        {isDark ? (
                                            <Moon className="w-4 h-4 text-[#C5B8E8]" aria-hidden="true" />
                                        ) : (
                                            <Sun className="w-4 h-4 text-[#7043AC]" aria-hidden="true" />
                                        )}
                                    </button>
                                ) : (
                                    <div className="w-9 h-9" aria-hidden="true" />
                                )}
                            </div>
                        </header>

                        {/* Title & Subtitle */}
                        <div className="mb-4 xl:mb-5">
                            <h1
                                className="text-2xl sm:text-[27px] xl:text-[30px] font-bold font-editorial tracking-tight leading-tight"
                                style={{ color: isDark ? "#FFFFFF" : "#0C0826" }}
                            >
                                Welcome back
                            </h1>
                            <p
                                className="text-xs sm:text-[13px] xl:text-sm mt-1 leading-relaxed"
                                style={{ color: isDark ? "#A098BD" : "#6E6686" }}
                            >
                                Sign in to continue your validations.
                            </p>
                        </div>

                        {/* Error Alert Box */}
                        {helpfulError && (
                            <div
                                role="alert"
                                className="flex items-start gap-2 p-2.5 rounded-xl bg-red-500/10 border border-red-500/25 text-red-700 dark:text-red-300 text-xs mb-3.5 leading-snug"
                            >
                                <AlertCircle className="w-4 h-4 shrink-0 text-red-600 dark:text-red-400 mt-0.5" aria-hidden="true" />
                                <div>
                                    <strong className="block font-semibold mb-0.5">{helpfulError.title}</strong>
                                    <span>{helpfulError.suggestion}</span>
                                </div>
                            </div>
                        )}

                        {/* Form */}
                        <form onSubmit={handleSubmit} className="space-y-3 xl:space-y-3.5">
                            {/* Email Address */}
                            <div>
                                <label
                                    htmlFor="login-email"
                                    className="block text-xs font-medium mb-1"
                                    style={{ color: isDark ? "#E6E1F6" : "#241735" }}
                                >
                                    Email address
                                </label>
                                <div className="relative">
                                    <Mail
                                        className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 pointer-events-none"
                                        style={{ color: isDark ? "#7E749F" : "#948AA8" }}
                                        aria-hidden="true"
                                    />
                                    <input
                                        id="login-email"
                                        type="email"
                                        autoComplete="email"
                                        required
                                        placeholder="you@example.com"
                                        value={form.email}
                                        onChange={(e) => setForm({ ...form, email: e.target.value })}
                                        className="w-full h-10 xl:h-11 rounded-xl px-3 pl-9 text-xs sm:text-sm outline-none transition-all border focus:ring-2 focus:ring-[#8B5CF6] focus:border-transparent"
                                        style={{
                                            backgroundColor: isDark ? "#15112F" : "#FFFFFF",
                                            borderColor: isDark ? "#2C2454" : "#E2DBEE",
                                            color: isDark ? "#FFFFFF" : "#0C0826",
                                        }}
                                    />
                                </div>
                            </div>

                            {/* Password */}
                            <div>
                                <div className="flex items-center justify-between mb-1">
                                    <label
                                        htmlFor="login-password"
                                        className="text-xs font-medium"
                                        style={{ color: isDark ? "#E6E1F6" : "#241735" }}
                                    >
                                        Password
                                    </label>
                                    <Link
                                        href="/auth/forgot"
                                        className="text-[11.5px] sm:text-xs font-medium hover:underline transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#8B5CF6] rounded-sm"
                                        style={{ color: isDark ? "#B77AFF" : "#7C3AED" }}
                                    >
                                        Forgot password?
                                    </Link>
                                </div>
                                <div className="relative">
                                    <Lock
                                        className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 pointer-events-none"
                                        style={{ color: isDark ? "#7E749F" : "#948AA8" }}
                                        aria-hidden="true"
                                    />
                                    <input
                                        id="login-password"
                                        type={showPassword ? "text" : "password"}
                                        autoComplete="current-password"
                                        required
                                        placeholder="Enter your password"
                                        value={form.password}
                                        onChange={(e) => setForm({ ...form, password: e.target.value })}
                                        className="w-full h-10 xl:h-11 rounded-xl px-3 pl-9 pr-10 text-xs sm:text-sm outline-none transition-all border focus:ring-2 focus:ring-[#8B5CF6] focus:border-transparent"
                                        style={{
                                            backgroundColor: isDark ? "#15112F" : "#FFFFFF",
                                            borderColor: isDark ? "#2C2454" : "#E2DBEE",
                                            color: isDark ? "#FFFFFF" : "#0C0826",
                                        }}
                                    />
                                    <button
                                        type="button"
                                        onClick={() => setShowPassword(!showPassword)}
                                        aria-label={showPassword ? "Hide password" : "Show password"}
                                        aria-pressed={showPassword}
                                        className="absolute right-3 top-1/2 -translate-y-1/2 p-1 transition-colors rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#8B5CF6]"
                                        style={{ color: isDark ? "#7E749F" : "#948AA8" }}
                                    >
                                        {showPassword ? (
                                            <EyeOff className="w-4 h-4" aria-hidden="true" />
                                        ) : (
                                            <Eye className="w-4 h-4" aria-hidden="true" />
                                        )}
                                    </button>
                                </div>
                            </div>

                            {/* Sign in Button */}
                            <button
                                type="submit"
                                disabled={loading}
                                className="w-full h-10 xl:h-11 mt-1 font-semibold text-xs sm:text-sm rounded-xl transition-all duration-200 text-white shadow-md hover:shadow-lg hover:scale-[1.01] active:scale-[0.99] disabled:opacity-60 flex items-center justify-center gap-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#8B5CF6]"
                                style={{
                                    background: "linear-gradient(135deg, #6B56F6 0%, #B265FA 50%, #F57DBE 100%)",
                                    boxShadow: isDark
                                        ? "0 6px 20px -4px rgba(178, 101, 250, 0.45)"
                                        : "0 6px 20px -4px rgba(107, 86, 246, 0.35)",
                                }}
                            >
                                {loading ? (
                                    <>
                                        <span
                                            className="w-3.5 h-3.5 border-2 border-white/30 border-t-white rounded-full animate-spin"
                                            aria-hidden="true"
                                        />
                                        <span className="sr-only">Signing in</span>
                                        <span>Signing in...</span>
                                    </>
                                ) : (
                                    "Sign in"
                                )}
                            </button>
                        </form>

                        {/* Divider */}
                        <div className="flex items-center gap-3 my-2 xl:my-2.5">
                            <div className="flex-1 h-px" style={{ backgroundColor: isDark ? "#282050" : "#E8E1F3" }} />
                            <span className="text-[11px]" style={{ color: isDark ? "#7E759B" : "#9890AE" }}>
                                or
                            </span>
                            <div className="flex-1 h-px" style={{ backgroundColor: isDark ? "#282050" : "#E8E1F3" }} />
                        </div>

                        {/* Continue with Google Button */}
                        <button
                            type="button"
                            onClick={handleGoogleLogin}
                            disabled={googleLoading}
                            className="w-full h-10 xl:h-11 flex items-center justify-center gap-2.5 rounded-xl border text-xs sm:text-sm font-medium transition-all duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#8B5CF6] disabled:opacity-60 active:scale-[0.99] hover:scale-[1.01]"
                            style={{
                                backgroundColor: isDark ? "#15112F" : "#FFFFFF",
                                borderColor: isDark ? "#2C2454" : "#E2DBEE",
                                color: isDark ? "#FFFFFF" : "#0C0826",
                            }}
                        >
                            {googleLoading ? (
                                <span
                                    className="w-3.5 h-3.5 border-2 border-[#8B5CF6] border-t-transparent rounded-full animate-spin"
                                    aria-hidden="true"
                                />
                            ) : (
                                <svg className="w-4 h-4 shrink-0" viewBox="0 0 24 24" aria-hidden="true">
                                    <path
                                        fill="#4285F4"
                                        d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
                                    />
                                    <path
                                        fill="#34A853"
                                        d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
                                    />
                                    <path
                                        fill="#FBBC05"
                                        d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l3.66-2.84z"
                                    />
                                    <path
                                        fill="#EA4335"
                                        d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"
                                    />
                                </svg>
                            )}
                            Continue with Google
                        </button>
                    </div>

                    {/* Footer Row */}
                    <footer className="text-center text-xs mt-3.5 xl:mt-5 pt-1">
                        <span style={{ color: isDark ? "#A098BD" : "#6E6686" }}>
                            New to VORA?{" "}
                        </span>
                        <Link
                            href="/auth/register"
                            className="font-semibold hover:underline transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#8B5CF6] rounded-sm"
                            style={{ color: isDark ? "#B77AFF" : "#7C3AED" }}
                        >
                            Create an account
                        </Link>
                    </footer>
                </motion.section>

                {/* ─── RIGHT PANEL: Product Illustration Card ─── */}
                <motion.section
                    initial={shouldReduceMotion ? { opacity: 1, y: 0 } : { opacity: 0, y: 12 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.5, delay: 0.08, ease: [0.16, 1, 0.3, 1] }}
                    className="lg:col-span-7 w-full rounded-[24px] xl:rounded-[28px] border transition-all duration-300 flex flex-col justify-between p-5 sm:p-6 xl:p-7 shadow-2xl backdrop-blur-xl"
                    style={{
                        backgroundColor: isDark ? "rgba(17, 13, 39, 0.94)" : "rgba(255, 255, 255, 0.96)",
                        borderColor: isDark ? "#2C2356" : "#EBE3F7",
                        boxShadow: isDark
                            ? "0 20px 50px -15px rgba(0, 0, 0, 0.7), 0 0 35px rgba(139, 92, 246, 0.12)"
                            : "0 20px 50px -15px rgba(139, 92, 246, 0.14), 0 2px 10px rgba(0, 0, 0, 0.02)",
                    }}
                >
                    {/* Top Headline */}
                    <div className="mb-2.5 xl:mb-3.5">
                        <h2
                            className="text-xl sm:text-2xl xl:text-[27px] font-bold font-editorial tracking-tight leading-tight"
                            style={{ color: isDark ? "#FFFFFF" : "#0C0826" }}
                        >
                            Nine AI agents.{" "}
                            <span
                                className="bg-clip-text text-transparent"
                                style={{
                                    backgroundImage: isDark
                                        ? "linear-gradient(135deg, #FFC6B7 0%, #F2A2E8 35%, #B77AFF 70%, #8B5CF6 100%)"
                                        : "linear-gradient(135deg, #7C3AED 0%, #9333EA 50%, #EC4899 100%)",
                                }}
                            >
                                One clear decision.
                            </span>
                        </h2>
                    </div>

                    {/* Report Preview Visual Container */}
                    <div className="w-full flex-1 flex items-center justify-center">
                        <ReportPreview />
                    </div>
                </motion.section>
            </div>
        </main>
    );
}
