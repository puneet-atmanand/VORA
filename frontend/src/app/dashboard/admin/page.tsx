"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { Users, FileText, Pickaxe, ShieldCheck, Mail, Activity, ArrowUpRight } from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { adminApi } from "@/lib/api";

type Stats = {
    total_users: number;
    total_projects: number;
    total_reports: number;
};

type User = {
    id: string;
    email: string;
    name: string;
    is_admin: boolean;
    created_at: string;
};

type Report = {
    id: string;
    startup_name: string;
    industry: string;
    overall_score: number;
    verdict: string;
    created_at: string;
};

export default function AdminDashboardPage() {
    const { user, loading: authLoading } = useAuth();
    const router = useRouter();
    const [loading, setLoading] = useState(true);
    const [stats, setStats] = useState<Stats | null>(null);
    const [users, setUsers] = useState<User[]>([]);
    const [reports, setReports] = useState<Report[]>([]);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        if (!authLoading && !user) {
            router.push("/auth/login");
            return;
        }
        if (!authLoading && user && !user.is_admin) {
            setError("You do not have administrative privileges to view this page.");
            setLoading(false);
            return;
        }

        const fetchAdminData = async () => {
            try {
                const [statsRes, usersRes, reportsRes] = await Promise.all([
                    adminApi.getStats(),
                    adminApi.getUsers(),
                    adminApi.getRecentReports()
                ]);

                setStats(statsRes.data);
                setUsers(usersRes.data);
                setReports(reportsRes.data);
            } catch (err) {
                console.error(err);
                setError("Failed to load admin data. Ensure you have admin privileges and the server is running.");
            } finally {
                setLoading(false);
            }
        };

        if (user?.is_admin) {
            fetchAdminData();
        }
    }, [user, authLoading, router]);

    if (authLoading || loading) {
        return (
            <div className="flex flex-col items-center justify-center min-h-[60vh]">
                <div className="w-10 h-10 border-4 border-vora-500/30 border-t-vora-500 rounded-full animate-spin mb-4" />
                <p className="text-[color:var(--color-text-secondary)] font-medium">Verifying Credentials...</p>
            </div>
        );
    }

    if (error) {
        return (
            <div className="flex flex-col items-center justify-center min-h-[60vh] text-center max-w-md mx-auto">
                <div className="w-16 h-16 bg-red-500/10 rounded-full flex items-center justify-center mb-6">
                    <ShieldCheck className="w-8 h-8 text-red-500" />
                </div>
                <h2 className="text-2xl font-bold text-[color:var(--color-text-primary)] mb-2">Access Denied</h2>
                <p className="text-[color:var(--color-text-secondary)] mb-6">{error}</p>
                <div className="p-4 bg-white  border border-[color:var(--color-border)]  rounded-xl text-left w-full">
                    <p className="text-xs text-[color:var(--color-text-secondary)] font-mono mb-2"># Grant admin access via MongoDB Shell:</p>
                    <code className="text-xs text-[color:var(--color-accent)] font-mono break-all leading-relaxed">
                        db.users.updateOne(&#123; email: "{user?.email || 'your-email@example.com'}" &#125;, &#123; $set: &#123; is_admin: true &#125; &#125;)
                    </code>
                </div>
            </div>
        );
    }

    return (
        <div className="space-y-8 animate-in fade-in duration-500 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 w-full">
            <header className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div>
                    <h1 className="text-3xl font-bold text-[color:var(--color-text-primary)] flex items-center gap-3">
                        <ShieldCheck className="w-8 h-8 text-vora-500" />
                        Platform Administration
                    </h1>
                    <p className="text-[color:var(--color-text-secondary)] mt-1">Manage users, monitor generations, and track system health.</p>
                </div>
                <div className="flex items-center gap-2 bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 px-4 py-2 rounded-xl text-sm font-medium">
                    <Activity className="w-4 h-4" /> System Operational
                </div>
            </header>

            {/* Stats Grid */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                {[
                    { title: "Total Registered Users", value: stats?.total_users || 0, icon: Users, color: "from-blue-500 to-indigo-600" },
                    { title: "Total Saved Projects", value: stats?.total_projects || 0, icon: Pickaxe, color: "from-purple-500 to-vora-600" },
                    { title: "Total Complete Reports", value: stats?.total_reports || 0, icon: FileText, color: "from-emerald-500 to-teal-600" },
                ].map((stat, i) => (
                    <motion.div
                        key={stat.title}
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: i * 0.1 }}
                        className="p-6 rounded-2xl border border-[color:var(--color-border)]  relative overflow-hidden group"
                    >
                        <div className={`absolute -right-12 -top-12 w-32 h-32 bg-gradient-to-br ${stat.color} opacity-10 rounded-full blur-2xl group-hover:opacity-20 transition-opacity`} />
                        <div className="flex items-center gap-4 mb-4">
                            <div className="w-10 h-10 bg-white  border border-[color:var(--color-border)]  rounded-xl flex items-center justify-center">
                                <stat.icon className="w-5 h-5 text-[color:var(--color-text-secondary)]" />
                            </div>
                            <h3 className="text-sm font-medium text-[color:var(--color-text-secondary)]">{stat.title}</h3>
                        </div>
                        <p className="text-4xl font-bold text-[color:var(--color-text-primary)]">{stat.value.toLocaleString()}</p>
                    </motion.div>
                ))}
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
                {/* Users List */}
                <div className="rounded-2xl border border-[color:var(--color-border)]  flex flex-col overflow-hidden">
                    <div className="p-6 border-b border-[color:var(--color-border)]  flex items-center justify-between">
                        <h2 className="text-lg font-bold text-[color:var(--color-text-primary)] flex items-center gap-2">
                            <Users className="w-5 h-5 text-[color:var(--color-accent)]" />
                            Recent Users
                        </h2>
                        <span className="text-xs bg-white  border border-[color:var(--color-border)]  px-3 py-1 rounded-full text-[color:var(--color-text-secondary)]">Total: {users.length}</span>
                    </div>

                    <div className="flex-1 overflow-auto max-h-[500px]">
                        {users.length === 0 ? (
                            <div className="p-8 text-center text-[color:var(--color-text-secondary)] text-sm">No users found.</div>
                        ) : (
                            <table className="w-full text-left border-collapse">
                                <thead className="bg-[#11111a] sticky top-0 z-10 text-xs font-semibold text-[color:var(--color-text-secondary)] ">
                                    <tr>
                                        <th className="px-6 py-4">User</th>
                                        <th className="px-6 py-4">Status</th>
                                        <th className="px-6 py-4 text-right">Joined</th>
                                    </tr>
                                </thead>
                                <tbody className="divide-y divide-gray-800/50">
                                    {users.map((u) => (
                                        <tr key={u.id} className="hover:bg-white/[0.02] transition-colors">
                                            <td className="px-6 py-4">
                                                <div className="flex items-center gap-3">
                                                    <div className="w-8 h-8 rounded-full bg-white  flex flex-shrink-0 items-center justify-center text-sm font-bold text-slate-700 ">
                                                        {(u.name || "?").charAt(0).toUpperCase()}
                                                    </div>
                                                    <div className="flex flex-col min-w-0">
                                                        <span className="text-sm font-semibold text-[color:var(--color-text-primary)] truncate max-w-[150px]">{u.name || "Unknown User"}</span>
                                                        <span className="text-xs text-[color:var(--color-text-secondary)] truncate max-w-[150px] flex items-center gap-1">
                                                            <Mail className="w-3 h-3" /> {u.email}
                                                        </span>
                                                    </div>
                                                </div>
                                            </td>
                                            <td className="px-6 py-4">
                                                {u.is_admin ? (
                                                    <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[10px] font-bold bg-vora-500/20 text-[color:var(--color-accent)] border border-vora-500/30">
                                                        <ShieldCheck className="w-3 h-3" /> ADMIN
                                                    </span>
                                                ) : (
                                                    <span className="inline-flex px-2.5 py-1 rounded-full text-[10px] font-medium bg-[color:var(--color-canvas)]  text-[color:var(--color-text-secondary)]">
                                                        USER
                                                    </span>
                                                )}
                                            </td>
                                            <td className="px-6 py-4 text-right text-xs text-[color:var(--color-text-secondary)]">
                                                {new Date(u.created_at).toLocaleDateString()}
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        )}
                    </div>
                </div>

                {/* Reports List */}
                <div className="rounded-2xl border border-[color:var(--color-border)]  flex flex-col overflow-hidden">
                    <div className="p-6 border-b border-[color:var(--color-border)]  flex items-center justify-between">
                        <h2 className="text-lg font-bold text-[color:var(--color-text-primary)] flex items-center gap-2">
                            <Activity className="w-5 h-5 text-[color:var(--color-accent)]" />
                            Recent Pipeline Activity
                        </h2>
                    </div>

                    <div className="flex-1 overflow-auto max-h-[500px]">
                        {reports.length === 0 ? (
                            <div className="p-8 text-center text-[color:var(--color-text-secondary)] text-sm">No reports generated yet.</div>
                        ) : (
                            <table className="w-full text-left border-collapse">
                                <thead className="bg-[#11111a] sticky top-0 z-10 text-xs font-semibold text-[color:var(--color-text-secondary)] ">
                                    <tr>
                                        <th className="px-6 py-4">Startup Project</th>
                                        <th className="px-6 py-4">Performance</th>
                                    </tr>
                                </thead>
                                <tbody className="divide-y divide-gray-800/50">
                                    {reports.map((r) => (
                                        <tr key={r.id} className="hover:bg-white/[0.02] transition-colors group">
                                            <td className="px-6 py-4">
                                                <div className="flex items-center gap-3">
                                                    <div className="w-10 h-10 rounded-xl bg-white  border border-[color:var(--color-border)]  flex flex-shrink-0 items-center justify-center">
                                                        <FileText className="w-4 h-4 text-[color:var(--color-text-secondary)]" />
                                                    </div>
                                                    <div className="flex flex-col min-w-0">
                                                        <span className="text-sm font-semibold text-[color:var(--color-text-primary)] truncate max-w-[180px]">{r.startup_name}</span>
                                                        <span className="text-xs text-[color:var(--color-text-secondary)] truncate max-w-[180px]">{r.industry}</span>
                                                    </div>
                                                </div>
                                            </td>
                                            <td className="px-6 py-4">
                                                <div className="flex items-center gap-2">
                                                    <div className="flex flex-col items-end">
                                                        <span className="text-sm font-bold text-[color:var(--color-text-primary)]">{r.overall_score}/100</span>
                                                        <span className={`text-[10px] uppercase font-bold tracking-wider ${r.verdict === 'Strong' ? 'text-emerald-400' :
                                                                r.verdict === 'Promising' ? 'text-blue-400' :
                                                                    r.verdict === 'Potential' ? 'text-amber-400' :
                                                                        'text-red-400'
                                                            }`}>
                                                            {r.verdict}
                                                        </span>
                                                    </div>
                                                    <a href={`/dashboard/reports/${r.id}`} target="_blank" rel="noreferrer" className="w-8 h-8 rounded-lg bg-[color:var(--color-canvas)]  hover:bg-gray-700 ml-2 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity">
                                                        <ArrowUpRight className="w-4 h-4 text-[color:var(--color-text-secondary)]" />
                                                    </a>
                                                </div>
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
}
