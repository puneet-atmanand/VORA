"use client";
import { useState, useEffect, Suspense } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { motion } from "framer-motion";
import { Lock, AlertCircle, Eye, EyeOff, CheckCircle2 } from "lucide-react";
import { VoraLogo } from "@/components/ui/VoraLogo";
import { authApi } from "@/lib/api";

function ResetPasswordContent() {
    const searchParams = useSearchParams();
    const token = searchParams.get("token");
    const router = useRouter();

    const [form, setForm] = useState({ password: "", confirmPassword: "" });
    const [showPassword, setShowPassword] = useState(false);
    const [showConfirmPassword, setShowConfirmPassword] = useState(false);

    const [status, setStatus] = useState<"idle" | "loading" | "success" | "error">("idle");
    const [message, setMessage] = useState("");

    const getStrength = (pw: string) => {
        let score = 0;
        if (pw.length >= 8) score += 1;
        if (/[A-Z]/.test(pw) && /[0-9]/.test(pw)) score += 1;
        if (/[^A-Za-z0-9]/.test(pw)) score += 1;
        return score;
    };
    const strength = getStrength(form.password);

    useEffect(() => {
        if (!token) {
            setStatus("error");
            setMessage("Invalid or missing reset token.");
        }
    }, [token]);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();

        if (!token) return;

        setStatus("idle");
        setMessage("");

        if (form.password.length < 8) {
            setStatus("error");
            setMessage("Password must be at least 8 characters");
            return;
        }
        if (form.password !== form.confirmPassword) {
            setStatus("error");
            setMessage("Passwords do not match");
            return;
        }

        setStatus("loading");
        try {
            await authApi.resetPassword(token, form.password);
            setStatus("success");
            setMessage("Your password has been successfully reset! You can now log in.");

            setTimeout(() => {
                router.push("/auth/login");
            }, 3000);
        } catch (err: any) {
            setStatus("error");
            setMessage(err?.response?.data?.detail || "Could not reset password. The token may be expired.");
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
                    <h1 className="text-xl font-semibold mb-1.5" style={{ color: "var(--color-text-primary)" }}>Set New Password</h1>
                    <p className="text-xs mb-6" style={{ color: "var(--color-text-secondary)" }}>
                        Please enter a new, secure password for your account.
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
                            }}
                        >
                            <div className="w-10 h-10 rounded-full flex items-center justify-center mx-auto mb-3" style={{ backgroundColor: "color-mix(in srgb, #10b981 15%, transparent)" }}>
                                <CheckCircle2 className="w-5 h-5 text-emerald-600 dark:text-emerald-400" />
                            </div>
                            <h3 className="font-semibold text-sm mb-1 text-emerald-700 dark:text-emerald-300">Success!</h3>
                            <p className="text-xs leading-relaxed mb-4 text-emerald-700 dark:text-emerald-300">{message}</p>
                            <span className="w-4 h-4 border-2 border-t-transparent border-emerald-500 rounded-full animate-spin inline-block mx-auto" />
                        </div>
                    ) : (
                        <form onSubmit={handleSubmit} className="space-y-4">
                            <div>
                                <label className="block text-xs font-medium mb-1.5" style={{ color: "var(--color-text-secondary)" }}>New Password</label>
                                <div className="relative">
                                    <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4" style={{ color: "var(--color-text-secondary)" }} />
                                    <input
                                        type={showPassword ? "text" : "password"}
                                        required
                                        placeholder="••••••••"
                                        value={form.password}
                                        onChange={(e) => setForm({ ...form, password: e.target.value })}
                                        className="w-full rounded-xl px-4 py-2.5 pl-10 pr-10 text-sm outline-none transition-all"
                                        style={{
                                            backgroundColor: "var(--color-canvas)",
                                            border: "1px solid var(--color-border)",
                                            color: "var(--color-text-primary)",
                                        }}
                                        onFocus={e => (e.target.style.borderColor = "var(--color-accent)")}
                                        onBlur={e => (e.target.style.borderColor = "var(--color-border)")}
                                    />
                                    <button
                                        type="button"
                                        onClick={() => setShowPassword(!showPassword)}
                                        className="absolute right-3 top-1/2 -translate-y-1/2 transition-colors"
                                        style={{ color: "var(--color-text-secondary)" }}
                                    >
                                        {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                                    </button>
                                </div>
                                {form.password && (
                                    <div className="mt-2.5 flex gap-1 h-1 w-full px-1">
                                        <div className={`flex-1 rounded-full transition-colors duration-300 ${strength >= 1 ? (strength === 1 ? 'bg-red-500' : strength === 2 ? 'bg-amber-500' : 'bg-emerald-500') : 'bg-gray-200 dark:bg-gray-700'}`} />
                                        <div className={`flex-1 rounded-full transition-colors duration-300 ${strength >= 2 ? (strength === 2 ? 'bg-amber-500' : 'bg-emerald-500') : 'bg-gray-200 dark:bg-gray-700'}`} />
                                        <div className={`flex-1 rounded-full transition-colors duration-300 ${strength >= 3 ? 'bg-emerald-500' : 'bg-gray-200 dark:bg-gray-700'}`} />
                                    </div>
                                )}
                            </div>

                            <div>
                                <label className="block text-xs font-medium mb-1.5" style={{ color: "var(--color-text-secondary)" }}>Confirm New Password</label>
                                <div className="relative">
                                    <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4" style={{ color: "var(--color-text-secondary)" }} />
                                    <input
                                        type={showConfirmPassword ? "text" : "password"}
                                        required
                                        placeholder="••••••••"
                                        value={form.confirmPassword}
                                        onChange={(e) => setForm({ ...form, confirmPassword: e.target.value })}
                                        className="w-full rounded-xl px-4 py-2.5 pl-10 pr-10 text-sm outline-none transition-all"
                                        style={{
                                            backgroundColor: "var(--color-canvas)",
                                            border: "1px solid var(--color-border)",
                                            color: "var(--color-text-primary)",
                                        }}
                                        onFocus={e => (e.target.style.borderColor = "var(--color-accent)")}
                                        onBlur={e => (e.target.style.borderColor = "var(--color-border)")}
                                    />
                                    <button
                                        type="button"
                                        onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                                        className="absolute right-3 top-1/2 -translate-y-1/2 transition-colors"
                                        style={{ color: "var(--color-text-secondary)" }}
                                    >
                                        {showConfirmPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                                    </button>
                                </div>
                            </div>

                            <button
                                type="submit"
                                disabled={status === "loading" || !token}
                                className="w-full mt-5 text-white font-medium py-2.5 rounded-xl transition-opacity hover:opacity-90 disabled:opacity-60 text-sm"
                                style={{ backgroundColor: "var(--color-accent)" }}
                            >
                                {status === "loading" ? "Resetting..." : "Reset Password"}
                            </button>
                        </form>
                    )}
                </div>
            </motion.div>
        </div>
    );
}

export default function ResetPasswordPage() {
    return (
        <Suspense fallback={<div className="min-h-screen flex items-center justify-center" style={{ backgroundColor: "var(--color-canvas)" }} />}>
            <ResetPasswordContent />
        </Suspense>
    );
}
