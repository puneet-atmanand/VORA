import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import { AuthProvider } from "@/lib/auth-context";
import { ThemeProvider } from "@/components/theme-provider";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
    title: "VORA – AI Startup Validator",
    description: "Multi-Agent AI Startup Idea Validation & Viability Scoring Platform",
    keywords: "startup, validation, AI, market analysis, competitor analysis, viability score",
    openGraph: {
        title: "VORA – AI Startup Validator",
        description: "Validate your startup idea with AI-powered multi-agent analysis",
        type: "website",
    },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
    return (
        <html lang="en" suppressHydrationWarning>
            <body className={inter.className}>
                <ThemeProvider attribute="class" defaultTheme="system" enableSystem={true}>
                    <AuthProvider>
                        {children}
                    </AuthProvider>
                </ThemeProvider>
            </body>
        </html>
    );
}
