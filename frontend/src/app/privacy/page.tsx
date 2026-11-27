import Link from "next/link";
import { ArrowLeft, Lock } from "lucide-react";
import { VoraLogo } from "@/components/ui/VoraLogo";

export default function PrivacyPage() {
    return (
        <div className="min-h-screen py-12 px-4 sm:px-6 lg:px-8 relative overflow-hidden" style={{ backgroundColor: "var(--color-canvas)", color: "var(--color-text-primary)" }}>
            <div className="relative z-10 max-w-4xl mx-auto">
                {/* Navigation */}
                <nav className="flex items-center justify-between mb-16">
                    <Link href="/" className="inline-flex items-center gap-2.5 group">
                        <div
                            className="w-10 h-10 rounded-xl border flex items-center justify-center transition-all"
                            style={{
                                backgroundColor: "var(--color-surface)",
                                borderColor: "var(--color-border)",
                            }}
                        >
                            <ArrowLeft className="w-5 h-5" style={{ color: "var(--color-text-secondary)" }} />
                        </div>
                        <span className="font-medium text-sm transition-colors" style={{ color: "var(--color-text-secondary)" }}>Back</span>
                    </Link>
                    <Link href="/" className="flex items-center gap-2.5 group" aria-label="VORA Homepage">
                        <div className="transition-transform duration-300 group-hover:scale-105 flex items-center">
                            <VoraLogo className="w-8 h-8" />
                        </div>
                        <span className="font-bold font-editorial text-xl tracking-tight" style={{ color: "var(--color-text-primary)" }}>VORA</span>
                    </Link>
                </nav>

                {/* Header */}
                <header className="mb-16 border-b pb-12" style={{ borderColor: "var(--color-border)" }}>
                    <div
                        className="inline-flex items-center gap-2 text-xs font-medium px-3.5 py-1.5 rounded-full mb-6 border"
                        style={{
                            backgroundColor: "color-mix(in srgb, var(--color-accent) 10%, transparent)",
                            borderColor: "color-mix(in srgb, var(--color-accent) 20%, transparent)",
                            color: "var(--color-accent)",
                        }}
                    >
                        <Lock className="w-3.5 h-3.5" />
                        Data Protection
                    </div>
                    <h1 className="text-3xl md:text-4xl font-semibold mb-4 tracking-tight" style={{ color: "var(--color-text-primary)" }}>Privacy Policy</h1>
                    <p className="text-sm mb-4" style={{ color: "var(--color-text-secondary)" }}>Effective Date: September 2026</p>
                    <p className="text-sm max-w-2xl leading-relaxed" style={{ color: "var(--color-text-secondary)" }}>
                        At VORA, we understand that your startup ideas are highly sensitive.
                        This policy outlines exactly how we collect, process, and protect your intellectual property.
                    </p>
                </header>

                <div className="grid grid-cols-1 lg:grid-cols-[220px_1fr] gap-12">
                    {/* Sticky Sidebar Navigation */}
                    <aside className="hidden lg:block relative">
                        <div className="sticky top-12">
                            <h3 className="text-xs font-medium mb-4" style={{ color: "var(--color-text-secondary)" }}>Contents</h3>
                            <ul className="space-y-3">
                                <li><a href="#information-collection" className="text-sm transition-colors" style={{ color: "var(--color-text-secondary)" }}>1. Information We Collect</a></li>
                                <li><a href="#how-we-use" className="text-sm transition-colors" style={{ color: "var(--color-text-secondary)" }}>2. How We Use It</a></li>
                                <li><a href="#data-storage" className="text-sm transition-colors" style={{ color: "var(--color-text-secondary)" }}>3. Data Storage & Security</a></li>
                                <li><a href="#third-parties" className="text-sm transition-colors" style={{ color: "var(--color-text-secondary)" }}>4. Third-Party Sharing</a></li>
                                <li><a href="#your-rights" className="text-sm transition-colors" style={{ color: "var(--color-text-secondary)" }}>5. Your Privacy Rights</a></li>
                            </ul>
                        </div>
                    </aside>

                    {/* Main Content */}
                    <div className="space-y-8 text-sm leading-relaxed" style={{ color: "var(--color-text-secondary)" }}>
                        <section>
                            <h2 id="information-collection" className="text-lg font-semibold mb-3" style={{ color: "var(--color-text-primary)" }}>1. Information We Collect</h2>
                            <p className="mb-3">
                                We collect information you provide directly to us when you register for an account or utilize the VORA Validation Pipeline. This includes:
                            </p>
                            <ul className="list-disc pl-6 space-y-1.5">
                                <li><strong style={{ color: "var(--color-text-primary)" }}>Account Data:</strong> Name, email address, and OAuth authentication credentials.</li>
                                <li><strong style={{ color: "var(--color-text-primary)" }}>Startup Inputs:</strong> The text descriptions, features, and target audience data you enter into the validation AI.</li>
                            </ul>
                        </section>

                        <section>
                            <h2 id="how-we-use" className="text-lg font-semibold mb-3" style={{ color: "var(--color-text-primary)" }}>2. How We Use Your Information</h2>
                            <p className="mb-3">
                                The information we collect is strictly used to operate the VORA platform and provide you with AI-driven market analysis. Specifically:
                            </p>
                            <ul className="list-disc pl-6 space-y-1.5">
                                <li>To execute the 9-Agent Validation workflow on your behalf.</li>
                                <li>To render your personal dashboard, geographic analysis, and Pitch Deck generation.</li>
                                <li>To send critical email notifications (e.g., when a massive report finishes compiling).</li>
                            </ul>
                        </section>

                        <section>
                            <h2 id="data-storage" className="text-lg font-semibold mb-3" style={{ color: "var(--color-text-primary)" }}>3. Data Storage, Security, and LLMs</h2>
                            <p className="mb-3">
                                Your account information and generated validation reports are securely stored in our managed MongoDB Atlas instances, utilizing industry-standard at-rest and in-transit encryption (TLS/SSL).
                            </p>
                            <p>
                                <strong style={{ color: "var(--color-text-primary)" }}>Important regarding AI Models:</strong> VORA does not use your proprietary startup inputs to fine-tune our proprietary AI models. The API requests made to generate your reports are ephemeral and are not stored by our third-party LLM vendors for model training.
                            </p>
                        </section>

                        <section>
                            <h2 id="third-parties" className="text-lg font-semibold mb-3" style={{ color: "var(--color-text-primary)" }}>4. Third-Party Sharing</h2>
                            <p className="mb-3">
                                We do not sell your personal data or startup ideas to data brokers or venture capital firms. We only share data with infrastructure partners strictly necessary for the platform to function:
                            </p>
                            <ul className="list-disc pl-6 space-y-1.5">
                                <li><strong style={{ color: "var(--color-text-primary)" }}>Google (Gemini API):</strong> For natural language generation and analysis.</li>
                                <li><strong style={{ color: "var(--color-text-primary)" }}>Resend:</strong> For transactional email delivery.</li>
                            </ul>
                        </section>

                        <section>
                            <h2 id="your-rights" className="text-lg font-semibold mb-3" style={{ color: "var(--color-text-primary)" }}>5. Your Data Rights</h2>
                            <p>
                                You maintain the right to access, export, or permanently delete your VORA account and all associated validation reports at any time. To request a complete data deletion, please utilize the settings panel in your dashboard or contact our support team.
                            </p>
                        </section>

                        <div
                            className="mt-12 p-6 rounded-2xl border"
                            style={{
                                backgroundColor: "var(--color-surface)",
                                borderColor: "var(--color-border)",
                            }}
                        >
                            <h3 className="font-semibold text-base mb-2" style={{ color: "var(--color-text-primary)" }}>Contact our Privacy Officer</h3>
                            <p className="text-sm" style={{ color: "var(--color-text-secondary)" }}>
                                If you have concerns about how your startup data is processed, reach out at <a href="mailto:privacy@vora.ai" className="underline underline-offset-4" style={{ color: "var(--color-accent)" }}>privacy@vora.ai</a>.
                            </p>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
