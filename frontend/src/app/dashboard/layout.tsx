"use client";
import { useEffect } from "react";
import { useRouter, usePathname } from "next/navigation";
import Link from "next/link";
import { useTheme } from "next-themes";
import { useAuth } from "@/lib/auth-context";
import { VoraLogo } from "@/components/ui/VoraLogo";
import {
    LayoutDashboard, FileText, History, Settings, User,
    Plus, LogOut, ChevronRight, BarChart3, GitCompare, Globe, ShieldCheck,
    Sun, Moon, Sparkles
} from "lucide-react";

const navItems = [
    { href: "/dashboard", icon: LayoutDashboard, label: "Dashboard" },
    { href: "/dashboard/validate", icon: Sparkles, label: "Validate Startup" },
    { href: "/dashboard/reports", icon: FileText, label: "Reports" },
    { href: "/dashboard/compare", icon: GitCompare, label: "Compare Ideas" },
    { href: "/dashboard/geo", icon: Globe, label: "Geo Expansion" },
    { href: "/dashboard/analytics", icon: BarChart3, label: "Analytics" },
    { href: "/dashboard/history", icon: History, label: "History" },
];

const bottomItems = [
    { href: "/dashboard/settings", icon: Settings, label: "Settings" },
    { href: "/dashboard/profile", icon: User, label: "Profile" },
];

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
    const { user, loading, logout } = useAuth();
    const router = useRouter();
    const pathname = usePathname();
    const { resolvedTheme, setTheme } = useTheme();

    useEffect(() => {
        if (!loading && !user) router.push("/auth/login");
    }, [user, loading, router]);

    if (loading) {
        return (
            <div className="min-h-screen flex items-center justify-center" style={{ backgroundColor: "var(--color-canvas)" }}>
                <div className="w-8 h-8 border-2 border-t-transparent rounded-full animate-spin" style={{ borderColor: "var(--color-accent)", borderTopColor: "transparent" }} />
            </div>
        );
    }

    if (!user) return null;

    const isDark = resolvedTheme === "dark";

    return (
        <div className="h-screen flex overflow-hidden relative" style={{ backgroundColor: "var(--color-canvas)" }}>
            {/* Ambient decorative wave in bottom-left */}
            <div className="absolute bottom-0 left-0 w-96 h-56 pointer-events-none select-none z-0 opacity-40 dark:opacity-15 overflow-hidden">
                <svg viewBox="0 0 400 240" fill="none" xmlns="http://www.w3.org/2000/svg" className="w-full h-full object-cover">
                    <path
                        d="M-20 260C60 190 140 230 220 170C300 110 350 140 420 80L420 260Z"
                        fill="url(#ambient-sunset-wave)"
                    />
                    <defs>
                        <linearGradient id="ambient-sunset-wave" x1="0" y1="120" x2="400" y2="240" gradientUnits="userSpaceOnUse">
                            <stop stopColor="#E6DCFD" stopOpacity="0.8" />
                            <stop offset="0.5" stopColor="#F5D6F2" stopOpacity="0.6" />
                            <stop offset="1" stopColor="#F8D0E5" stopOpacity="0.3" />
                        </linearGradient>
                    </defs>
                </svg>
            </div>

            {/* Sidebar */}
            <aside
                className="w-64 shrink-0 flex flex-col overflow-y-auto scrollbar-none z-10 transition-colors"
                style={{
                    backgroundColor: "var(--color-surface)",
                    borderRight: "1px solid var(--color-border)",
                }}
            >
                {/* Logo + Theme Toggle */}
                <div className="p-5 flex items-center justify-between" style={{ borderBottom: "1px solid var(--color-border)" }}>
                    <Link href="/dashboard" className="flex items-center gap-2.5 group">
                        <div className="transition-transform duration-300 group-hover:scale-105 flex items-center">
                            <VoraLogo className="w-7 h-7" />
                        </div>
                        <div>
                            <span className="text-base font-bold font-editorial tracking-tight" style={{ color: "var(--color-text-primary)" }}>VORA</span>
                            <p className="text-[10px] leading-tight font-medium" style={{ color: "var(--color-text-secondary)" }}>AI Startup Validator</p>
                        </div>
                    </Link>

                    {/* Circular Sun/Moon Toggle */}
                    <button
                        onClick={() => setTheme(isDark ? "light" : "dark")}
                        aria-label="Toggle theme"
                        className="w-8 h-8 rounded-full flex items-center justify-center transition-all duration-200 border"
                        style={{
                            backgroundColor: isDark ? "rgba(167, 139, 250, 0.12)" : "rgba(118, 80, 184, 0.08)",
                            borderColor: "var(--color-border)",
                            color: "var(--color-accent)",
                        }}
                    >
                        {isDark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
                    </button>
                </div>

                {/* Nav */}
                <nav className="flex-1 p-3.5 space-y-1">
                    {navItems.map((item) => {
                        const active = pathname === item.href;
                        return (
                            <Link
                                key={item.href}
                                href={item.href}
                                className={`flex items-center gap-3 px-3.5 py-2.5 rounded-2xl text-sm transition-all duration-150 ${
                                    active ? "font-semibold shadow-xs" : "font-medium"
                                }`}
                                style={active ? {
                                    backgroundColor: isDark ? "#231838" : "#F5EEFF",
                                    border: isDark ? "1px solid #4B3769" : "1px solid #DCCCF7",
                                    color: "var(--color-accent)",
                                } : {
                                    color: "var(--color-text-secondary)",
                                    border: "1px solid transparent",
                                }}
                                onMouseEnter={e => {
                                    if (!active) {
                                        e.currentTarget.style.backgroundColor = isDark ? "#1A122B" : "#FAF5FF";
                                        e.currentTarget.style.color = "var(--color-text-primary)";
                                    }
                                }}
                                onMouseLeave={e => {
                                    if (!active) {
                                        e.currentTarget.style.backgroundColor = "transparent";
                                        e.currentTarget.style.color = "var(--color-text-secondary)";
                                    }
                                }}
                            >
                                <item.icon className="w-4 h-4 shrink-0" style={active ? { color: "var(--color-accent)" } : undefined} />
                                <span>{item.label}</span>
                                {active && <ChevronRight className="w-3.5 h-3.5 ml-auto text-muted-foreground/60" />}
                            </Link>
                        );
                    })}

                    <div className="pt-4">
                        <Link
                            href="/dashboard/validate"
                            className="flex items-center justify-center gap-2 w-full text-white text-sm font-semibold py-2.5 px-4 rounded-2xl transition-all duration-200 shadow-md hover:brightness-105 active:scale-[0.99]"
                            style={{
                                background: "linear-gradient(135deg, #7650B8 0%, #9B6DE0 100%)",
                                boxShadow: "0 6px 18px rgba(118, 80, 184, 0.28)",
                            }}
                        >
                            <Plus className="w-4 h-4" />
                            New Validation
                        </Link>
                    </div>
                </nav>

                {/* Bottom */}
                <div className="p-3.5 space-y-1" style={{ borderTop: "1px solid var(--color-border)" }}>
                    {user?.is_admin && (
                        <Link
                            href="/dashboard/admin"
                            className="flex items-center gap-3 px-3.5 py-2.5 rounded-2xl text-sm font-medium transition-all mb-1.5"
                            style={pathname === "/dashboard/admin" ? {
                                backgroundColor: "rgba(239,68,68,0.1)",
                                color: "#ef4444",
                                border: "1px solid rgba(239,68,68,0.2)",
                            } : {
                                color: "var(--color-text-secondary)",
                                border: "1px solid transparent",
                            }}
                            onMouseEnter={e => {
                                if (pathname !== "/dashboard/admin") {
                                    e.currentTarget.style.backgroundColor = "rgba(239,68,68,0.06)";
                                    e.currentTarget.style.color = "#ef4444";
                                }
                            }}
                            onMouseLeave={e => {
                                if (pathname !== "/dashboard/admin") {
                                    e.currentTarget.style.backgroundColor = "transparent";
                                    e.currentTarget.style.color = "var(--color-text-secondary)";
                                }
                            }}
                        >
                            <ShieldCheck className="w-4 h-4 shrink-0" />
                            Admin Panel
                            {pathname === "/dashboard/admin" && <ChevronRight className="w-3.5 h-3.5 ml-auto" />}
                        </Link>
                    )}
                    {bottomItems.map((item) => {
                        const active = pathname === item.href;
                        return (
                            <Link
                                key={item.href}
                                href={item.href}
                                className="flex items-center gap-3 px-3.5 py-2.5 rounded-2xl text-sm font-medium transition-all"
                                style={active ? {
                                    backgroundColor: isDark ? "#231838" : "#F5EEFF",
                                    border: isDark ? "1px solid #4B3769" : "1px solid #DCCCF7",
                                    color: "var(--color-accent)",
                                } : {
                                    color: "var(--color-text-secondary)",
                                    border: "1px solid transparent",
                                }}
                                onMouseEnter={e => {
                                    if (!active) {
                                        e.currentTarget.style.backgroundColor = isDark ? "#1A122B" : "#FAF5FF";
                                        e.currentTarget.style.color = "var(--color-text-primary)";
                                    }
                                }}
                                onMouseLeave={e => {
                                    if (!active) {
                                        e.currentTarget.style.backgroundColor = "transparent";
                                        e.currentTarget.style.color = "var(--color-text-secondary)";
                                    }
                                }}
                            >
                                <item.icon className="w-4 h-4 shrink-0" />
                                {item.label}
                            </Link>
                        );
                    })}
                    <button
                        onClick={() => { logout(); router.push("/"); }}
                        className="flex items-center gap-3 px-3.5 py-2.5 rounded-2xl text-sm font-medium transition-all w-full text-left"
                        style={{ color: "var(--color-text-secondary)" }}
                        onMouseEnter={e => {
                            e.currentTarget.style.color = "#ef4444";
                            e.currentTarget.style.backgroundColor = "rgba(239,68,68,0.06)";
                        }}
                        onMouseLeave={e => {
                            e.currentTarget.style.color = "var(--color-text-secondary)";
                            e.currentTarget.style.backgroundColor = "transparent";
                        }}
                    >
                        <LogOut className="w-4 h-4 shrink-0" />
                        Sign Out
                    </button>

                    {/* User Profile Card */}
                    <div
                        className="mt-2.5 p-3 rounded-2xl flex items-center gap-3 transition-colors"
                        style={{
                            backgroundColor: isDark ? "#1A122B" : "#F5EEFF",
                            border: "1px solid var(--color-border)",
                        }}
                    >
                        <div
                            className="w-8 h-8 rounded-full flex items-center justify-center text-xs text-white font-bold shrink-0 shadow-sm"
                            style={{
                                background: "linear-gradient(135deg, #7650B8 0%, #9B6DE0 100%)",
                            }}
                        >
                            {(user?.name || user?.email || "U")[0].toUpperCase()}
                        </div>
                        <div className="min-w-0 flex-1">
                            <div className="text-xs font-bold truncate" style={{ color: "var(--color-text-primary)" }}>{user?.name || "User"}</div>
                            <div className="text-[10px] truncate" style={{ color: "var(--color-text-secondary)" }}>{user?.email}</div>
                        </div>
                    </div>
                </div>
            </aside>

            {/* Main Content */}
            <main className="flex-1 overflow-auto scrollbar-thin z-10" style={{ backgroundColor: "var(--color-canvas)" }}>
                {children}
            </main>
        </div>
    );
}
