"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { CheckCircle, XCircle } from "lucide-react";
import { VoraLogo } from "@/components/ui/VoraLogo";

export default function AuthCallbackPage() {
    const router = useRouter();
    const [status, setStatus] = useState<"loading" | "success" | "error">("loading");
    const [errorMsg, setErrorMsg] = useState("");

    useEffect(() => {
        // Check hash first (secure token passing), fallback to search (errors)
        const hashStr = window.location.hash ? window.location.hash.substring(1) : "";
        const searchStr = window.location.search ? window.location.search.substring(1) : "";
        const params = new URLSearchParams(hashStr || searchStr);

        // Error from backend
        const error = params.get("error");
        if (error) {
            const messages: Record<string, string> = {
                google_denied: "Google sign-in was cancelled.",
                google_failed: "Failed to connect to Google. Please try again.",
                no_email: "Your Google account did not provide an email address.",
                db_error: "A server error occurred. Please try again.",
            };
            setErrorMsg(messages[error] || "An unknown error occurred.");
            setStatus("error");
            return;
        }

        const authCode = params.get("code");

        if (!authCode) {
            setErrorMsg("Authorization code missing. Please try again.");
            setStatus("error");
            return;
        }

        // Immediately hide the code from the URL to prevent leaks
        window.history.replaceState(null, "", window.location.pathname);

        // Exchange the code for tokens
        const exchangeCode = async () => {
            try {
                const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/api/auth/exchange`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ code: authCode }),
                });

                if (!response.ok) {
                    throw new Error("Failed to exchange code");
                }

                const data = await response.json();

                // Save tokens & user info — same keys as the existing email auth
                localStorage.setItem("vora_access_token", data.access_token);
                localStorage.setItem("vora_refresh_token", data.refresh_token);
                localStorage.setItem("vora_user", JSON.stringify(data.user));

                setStatus("success");
                setTimeout(() => router.replace("/dashboard"), 1200);
            } catch (err) {
                console.error("Exchange error:", err);
                setErrorMsg("Failed to exchange authorization code. It may have expired.");
                setStatus("error");
            }
        };

        exchangeCode();
    }, [router]);

    return (
        <div
            className="min-h-screen flex items-center justify-center px-4"
            style={{ backgroundColor: "var(--color-canvas)", color: "var(--color-text-primary)" }}
        >
            <motion.div
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                className="relative rounded-2xl p-10 w-full max-w-sm text-center space-y-4 border shadow-sm"
                style={{
                    backgroundColor: "var(--color-surface)",
                    borderColor: "var(--color-border)",
                }}
            >
                {/* Logo */}
                <div className="flex items-center justify-center gap-2.5 mb-2">
                    <div className="flex items-center">
                        <VoraLogo className="w-8 h-8" />
                    </div>
                    <span className="text-xl font-bold font-editorial tracking-tight" style={{ color: "var(--color-text-primary)" }}>
                        VORA
                    </span>
                </div>

                {status === "loading" && (
                    <>
                        <div className="flex justify-center my-4">
                            <div className="relative w-12 h-12 flex items-center justify-center">
                                <span className="absolute inset-0 rounded-full border-2 border-t-transparent animate-spin" style={{ borderColor: "var(--color-border)", borderTopColor: "var(--color-accent)" }} />
                                <img
                                    src="https://www.gstatic.com/firebasejs/ui/2.0.0/images/auth/google.svg"
                                    alt="Google"
                                    className="w-5 h-5"
                                />
                            </div>
                        </div>
                        <h2 className="text-lg font-semibold" style={{ color: "var(--color-text-primary)" }}>Signing you in…</h2>
                        <p className="text-xs" style={{ color: "var(--color-text-secondary)" }}>Verifying your Google account with VORA.</p>
                    </>
                )}

                {status === "success" && (
                    <>
                        <motion.div
                            initial={{ scale: 0 }}
                            animate={{ scale: 1 }}
                            transition={{ type: "spring", stiffness: 200 }}
                            className="flex justify-center my-3"
                        >
                            <CheckCircle className="w-12 h-12 text-emerald-500" />
                        </motion.div>
                        <h2 className="text-lg font-semibold" style={{ color: "var(--color-text-primary)" }}>Signed in!</h2>
                        <p className="text-xs" style={{ color: "var(--color-text-secondary)" }}>Redirecting to your dashboard…</p>
                    </>
                )}

                {status === "error" && (
                    <>
                        <div className="flex justify-center my-3">
                            <XCircle className="w-12 h-12 text-red-500" />
                        </div>
                        <h2 className="text-lg font-semibold" style={{ color: "var(--color-text-primary)" }}>Sign-in failed</h2>
                        <p className="text-xs" style={{ color: "var(--color-text-secondary)" }}>{errorMsg}</p>
                        <button
                            onClick={() => router.replace("/auth/login")}
                            className="mt-3 w-full text-white font-medium py-2 rounded-lg transition-opacity hover:opacity-90 text-xs"
                            style={{ backgroundColor: "var(--color-accent)" }}
                        >
                            Back to Login
                        </button>
                    </>
                )}
            </motion.div>
        </div>
    );
}
