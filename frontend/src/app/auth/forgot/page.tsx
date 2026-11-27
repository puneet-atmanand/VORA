"use client";
import { useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import { Mail, AlertCircle, CheckCircle2, ArrowLeft } from "lucide-react";
import { VoraLogo } from "@/components/ui/VoraLogo";
import { authApi } from "@/lib/api";

export default function ForgotPasswordPage() {
    const [email, setEmail] = useState("");
    const [status, setStatus] = useState<"idle" | "loading" | "success" | "error">("idle");
    const [message, setMessage] = useState("");

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setStatus("loading");
        setMessage("");

        try {
            await authApi.forgotPassword(email);
            setStatus("success");
            setMessage("If an account exists, a reset link has been sent to that email.");
        } catch (err: any) {
            setStatus("error");
            setMessage(err?.response?.data?.detail || "An error occurred. Please try again.");
        }
    };

    return (
        <div
            className="min-h-screen flex items-center justify-center px-4 relative"
            style={{ backgroundColor: "var(--color-canvas)", color: "var(--color-text-primary)" }}
        >
            <motion.div
                initial={{ opacity: 0, y: 15 }}
                animate={{ opacity: 1, y: 0 }}
                className="relative w-full max-w-md z-10 my-12"
            >
                {/* Logo */}
                <div className="text-center mb-8">
                    <Link
                        href="/"
                        className="inline-flex items-center gap-2.5 group focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#8B5CF6] rounded-xl"
                        aria-label="VORA Homepage"
                    >
                        <div className="transition-transform duration-300 group-hover:scale-105 flex items-center">
                            <VoraLogo className="w-8 h-8" />
                        </div>
                        <span className="text-2xl font-bold font-editorial tracking-tight" style={{ color: "var(--color-text-primary)" }}>
                            VORA
                        </span>
                    </Link>
                </div>

                <div
                    className="rounded-2xl p-8 border shadow-sm"
                    style={{
                        backgroundColor: "var(--color-surface)",
                        borderColor: "var(--color-border)",
                    }}
                >
                    <Link
                        href="/auth/login"
                        className="inline-flex items-center gap-2 text-xs font-medium transition-colors mb-6"
                        style={{ color: "var(--color-text-secondary)" }}
                    >
                        <ArrowLeft className="w-4 h-4" /> Back to sign in
                    </Link>

                    <h1 className="text-xl font-semibold mb-1.5" style={{ color: "var(--color-text-primary)" }}>Reset Password</h1>
                    <p className="text-xs mb-6" style={{ color: "var(--color-text-secondary)" }}>
                        Enter your email address and we'll send you a link to reset your password.
                    </p>

                    {status === "error" && (
                        <div className="flex items-center gap-2 bg-red-50 text-red-700 border border-red-200 dark:bg-red-500/10 dark:text-red-400 dark:border-red-500/20 text-xs rounded-lg px-3.5 py-2.5 mb-6">
                            <AlertCircle className="w-4 h-4 shrink-0" />
                            {message}
                        </div>
                    )}

                    {status === "success" ? (
                        <div
                            className="rounded-xl p-6 mb-2 text-center border"
                            style={{
                                backgroundColor: "color-mix(in srgb, #10b981 8%, transparent)",
                                borderColor: "color-mix(in srgb, #10b981 25%, transparent)",
                                color: "#10b981",
                            }}
                        >
                            <div className="w-10 h-10 rounded-full flex items-center justify-center mx-auto mb-3" style={{ backgroundColor: "color-mix(in srgb, #10b981 15%, transparent)" }}>
                                <CheckCircle2 className="w-5 h-5 text-emerald-600 dark:text-emerald-400" />
                            </div>
                            <h3 className="font-semibold text-sm mb-1 text-emerald-700 dark:text-emerald-300">Check your inbox</h3>
                            <p className="text-xs leading-relaxed opacity-90 text-emerald-700 dark:text-emerald-300">{message}</p>
                        </div>
                    ) : (
                        <form onSubmit={handleSubmit} className="space-y-4">
                            <div>
                                <label className="block text-xs font-medium mb-1.5" style={{ color: "var(--color-text-secondary)" }}>Email</label>
                                <div className="relative">
                                    <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4" style={{ color: "var(--color-text-secondary)" }} />
                                    <input
                                        type="email"
                                        required
                                        placeholder="you@example.com"
                                        value={email}
                                        onChange={(e) => setEmail(e.target.value)}
                                        className="w-full rounded-xl px-4 py-2.5 pl-10 text-sm outline-none transition-all"
                                        style={{
                                            backgroundColor: "var(--color-canvas)",
                                            border: "1px solid var(--color-border)",
                                            color: "var(--color-text-primary)",
                                        }}
                                        onFocus={e => (e.target.style.borderColor = "var(--color-accent)")}
                                        onBlur={e => (e.target.style.borderColor = "var(--color-border)")}
                                    />
                                </div>
                            </div>

                            <button
                                type="submit"
                                disabled={status === "loading" || !email}
                                className="w-full mt-5 text-white font-medium py-2.5 rounded-xl transition-opacity hover:opacity-90 disabled:opacity-60 text-sm"
                                style={{ backgroundColor: "var(--color-accent)" }}
                            >
                                {status === "loading" ? "Sending link..." : "Send Reset Link"}
                            </button>
                        </form>
                    )}
                </div>
            </motion.div>
        </div>
    );
}
