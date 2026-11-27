import Link from "next/link";
import { ArrowLeft, ShieldCheck } from "lucide-react";
import { VoraLogo } from "@/components/ui/VoraLogo";

export default function TermsPage() {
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
                        <ShieldCheck className="w-3.5 h-3.5" />
                        Legal Documentation
                    </div>
                    <h1 className="text-3xl md:text-4xl font-semibold mb-4 tracking-tight" style={{ color: "var(--color-text-primary)" }}>Terms of Service</h1>
                    <p className="text-sm mb-4" style={{ color: "var(--color-text-secondary)" }}>Effective Date: September 2026</p>
                    <p className="text-sm max-w-2xl leading-relaxed" style={{ color: "var(--color-text-secondary)" }}>
                        These Terms of Service ("Terms") govern your access to and use of the VORA AI Platform.
                        Please read them carefully before leveraging our validation infrastructure.
                    </p>
                </header>

                <div className="grid grid-cols-1 lg:grid-cols-[220px_1fr] gap-12">
                    {/* Sticky Sidebar Navigation */}
                    <aside className="hidden lg:block relative">
                        <div className="sticky top-12">
                            <h3 className="text-xs font-medium mb-4" style={{ color: "var(--color-text-secondary)" }}>Contents</h3>
                            <ul className="space-y-3">
                                <li><a href="#acceptance" className="text-sm transition-colors" style={{ color: "var(--color-text-secondary)" }}>1. Acceptance of Terms</a></li>
                                <li><a href="#ai-generation" className="text-sm transition-colors" style={{ color: "var(--color-text-secondary)" }}>2. AI-Generated Content</a></li>
                                <li><a href="#intellectual-property" className="text-sm transition-colors" style={{ color: "var(--color-text-secondary)" }}>3. Intellectual Property</a></li>
                                <li><a href="#api-usage" className="text-sm transition-colors" style={{ color: "var(--color-text-secondary)" }}>4. Third-Party APIs</a></li>
                                <li><a href="#liability" className="text-sm transition-colors" style={{ color: "var(--color-text-secondary)" }}>5. Limitation of Liability</a></li>
                            </ul>
                        </div>
                    </aside>

                    {/* Main Content */}
                    <div className="space-y-8 text-sm leading-relaxed" style={{ color: "var(--color-text-secondary)" }}>
                        <section>
                            <h2 id="acceptance" className="text-lg font-semibold mb-3" style={{ color: "var(--color-text-primary)" }}>1. Acceptance of Terms</h2>
                            <p>
                                By accessing or using the VORA AI Platform ("VORA", "we", "us", or "our"), you agree to be bound by these Terms of Service. If you are using the platform on behalf of an organization, you are agreeing to these Terms for that organization and representing that you have the authority to bind that organization to these terms.
                            </p>
                        </section>

                        <section>
                            <h2 id="ai-generation" className="text-lg font-semibold mb-3" style={{ color: "var(--color-text-primary)" }}>2. AI-Generated Content & Validation Accuracy</h2>
                            <p className="mb-3">
                                VORA utilizes advanced Large Language Models (LLMs) and automated web-scraping agents to generate startup validation reports, market research, and Pitch Decks.
                            </p>
                            <ul className="list-disc pl-6 space-y-1.5">
                                <li><strong style={{ color: "var(--color-text-primary)" }}>Not Financial Advice:</strong> Validation scores, market cap approximations, and competitor threat analyses generated by VORA do not constitute professional financial, legal, or investment advice.</li>
                                <li><strong style={{ color: "var(--color-text-primary)" }}>AI Hallucinations:</strong> While we employ multi-agent verification (Agents #1-9), generative AI is subject to inaccuracies. Users are responsible for independently verifying all data before making business decisions.</li>
                            </ul>
                        </section>

                        <section>
                            <h2 id="intellectual-property" className="text-lg font-semibold mb-3" style={{ color: "var(--color-text-primary)" }}>3. Your Intellectual Property</h2>
                            <p className="mb-3">
                                <strong style={{ color: "var(--color-text-primary)" }}>We do not steal your ideas.</strong> The startup concepts, target audiences, and specific feature sets you submit to the VORA validation pipeline remain your sole intellectual property.
                            </p>
                            <p>
                                VORA does not use user-submitted proprietary startup concepts to train our core infrastructure LLMs. Your validation reports are securely stored in your personal dashboard and are not accessible by other platform users without your explicit share authorization.
                            </p>
                        </section>

                        <section>
                            <h2 id="api-usage" className="text-lg font-semibold mb-3" style={{ color: "var(--color-text-primary)" }}>4. Third-Party APIs and Data Processing</h2>
                            <p className="mb-3">
                                To process your validation requests in real-time, VORA transmits necessary contextual data to secure third-party API providers, strictly limited to:
                            </p>
                            <ul className="list-disc pl-6 space-y-1.5">
                                <li><strong style={{ color: "var(--color-text-primary)" }}>Google Gemini API:</strong> For natural language processing and report generation.</li>
                                <li><strong style={{ color: "var(--color-text-primary)" }}>World Bank APIs:</strong> For geographic economic data modeling.</li>
                            </ul>
                            <p className="mt-3">
                                Transmission to these services is governed by their respective enterprise-grade data protection agreements.
                            </p>
                        </section>

                        <section>
                            <h2 id="liability" className="text-lg font-semibold mb-3" style={{ color: "var(--color-text-primary)" }}>5. Limitation of Liability</h2>
                            <p>
                                VORA is provided on an "AS IS" and "AS AVAILABLE" basis. To the maximum extent permitted by applicable law, VORA shall not be liable for any indirect, incidental, special, consequential, or punitive damages, including loss of profits, data, or startup capital resulting from your reliance on the AI-generated validation reports.
                            </p>
                        </section>

                        <div
                            className="mt-12 p-6 rounded-2xl border"
                            style={{
                                backgroundColor: "var(--color-surface)",
                                borderColor: "var(--color-border)",
                            }}
                        >
                            <h3 className="font-semibold text-base mb-2" style={{ color: "var(--color-text-primary)" }}>Have questions about our terms?</h3>
                            <p className="text-sm" style={{ color: "var(--color-text-secondary)" }}>
                                Please contact the development team at <a href="mailto:legal@vora.ai" className="underline underline-offset-4" style={{ color: "var(--color-accent)" }}>legal@vora.ai</a>.
                            </p>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
