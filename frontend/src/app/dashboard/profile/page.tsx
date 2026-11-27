"use client";
import { useEffect, useState } from "react";
import { useAuth } from "@/lib/auth-context";
import { User, Mail, Zap, AlertCircle, Edit2, Building2, Linkedin, Globe, Briefcase, Camera, Clock, DollarSign, Save, X, ArrowUpRight, Copy, CheckCircle2, MapPin, Github, Twitter, UserCheck, Activity, Calendar, FileText, Bookmark, Target, Star } from "lucide-react";
import { authApi } from "@/lib/api";
import { motion } from "framer-motion";
import { CustomSelect } from "@/components/ui/custom-select";
import { useCountUp } from "@/lib/useCountUp";

export default function ProfilePage() {
    const { user } = useAuth();
    const [usage, setUsage] = useState<{ used: number; limit: number; current_month: string } | null>(null);
    const [stats, setStats] = useState({ memberSince: "—", reportsGenerated: 0, starredReports: 0 });
    const [editMode, setEditMode] = useState(false);

    // Mock user profile data since the backend doesn't support these fields yet
    const [profile, setProfile] = useState({
        name: user?.name || "",
        jobTitle: "Founder & CEO",
        company: "Stripe",
        roleType: "Founder",
        industry: "Web3, FinTech",
        linkedin: "https://linkedin.com/in/user",
        github: "https://github.com/user",
        twitter: "https://twitter.com/user",
        location: "San Francisco, CA",
        currency: "USD ($)",
        timezone: "(UTC+05:30) Asia/Kolkata",
        bio: "Serial entrepreneur passionate about AI and FinTech.",
        skills: ["Go-to-Market Strategy", "Product Development", "AI/ML"]
    });

    const [copiedStates, setCopiedStates] = useState<Record<string, boolean>>({});

    const handleCopy = (text: string, key: string) => {
        navigator.clipboard.writeText(text);
        setCopiedStates({ ...copiedStates, [key]: true });
        setTimeout(() => {
            setCopiedStates(prev => ({ ...prev, [key]: false }));
        }, 2000);
    };

    const formatUrl = (url: string) => url.replace(/^https?:\/\//, '');

    useEffect(() => {
        authApi.usage().then((res) => {
            setUsage(res.data);
        }).catch(() => { });

        authApi.stats().then((res) => {
            const data = res.data;
            const ds = data.created_at ? new Date(data.created_at) : new Date();
            const month = ds.toLocaleString('en-US', { month: 'short' });
            const year = ds.getFullYear();
            setStats({
                memberSince: `${month} ${year}`,
                reportsGenerated: data.reports_generated || 0,
                starredReports: data.starred_reports || 0
            });
        }).catch(() => { });
    }, []);

    const pct = usage ? Math.min(100, Math.round((usage.used / usage.limit) * 100)) : 0;
    const isWarn = pct > 80;

    // Count-up for quota used number
    const countUsed = useCountUp(usage?.used ?? 0, 750, !!usage);

    return (
        <div className="p-8 max-w-6xl mx-auto">
            <h1 className="text-3xl font-bold text-[color:var(--color-text-primary)] mb-6">Profile & Usage</h1>
            <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">

                {/* Left Column (Profile) */}
                <div className="xl:col-span-2 space-y-6">

                    {/* Profile Info */}
                    <div className="rounded-2xl p-6 mb-6">
                        <div className="flex items-center justify-between mb-6">
                            <div className="flex items-center gap-4">
                                <div className="relative group">
                                    <div className="w-16 h-16 rounded-full bg-gradient-to-br from-vora-500 to-purple-600 flex items-center justify-center text-2xl font-bold text-[color:var(--color-text-primary)] overflow-hidden">
                                        {(profile.name || user?.email || "U")[0].toUpperCase()}
                                    </div>
                                    {editMode && (
                                        <div className="absolute inset-0 bg-[color:var(--color-canvas)]/80 rounded-full flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity cursor-pointer">
                                            <Camera className="w-5 h-5 text-[color:var(--color-text-primary)]" />
                                        </div>
                                    )}
                                </div>
                                <div>
                                    <div className="flex items-center gap-2">
                                        <h2 className="text-2xl font-bold text-[color:var(--color-text-primary)] tracking-tight">{profile.name || "User"}</h2>
                                        <div className="flex items-center gap-1 bg-vora-500/10 text-[color:var(--color-accent)] px-2.5 py-0.5 rounded-full text-xs font-semibold border border-vora-500/20">
                                            <CheckCircle2 className="w-3 h-3" /> Pro Member
                                        </div>
                                    </div>
                                    <div className="flex items-center gap-2 mt-1">
                                        <span className="text-[color:var(--color-text-secondary)] text-sm">{user?.email}</span>
                                        <button
                                            onClick={() => handleCopy(user?.email || '', 'email')}
                                            className="text-[color:var(--color-text-secondary)] hover:text-[color:var(--color-text-primary)] transition-colors"
                                            title="Copy Email"
                                        >
                                            {copiedStates['email'] ? <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                                        </button>
                                    </div>
                                    {!editMode && (
                                        <div className="flex items-center gap-2 mt-3">
                                            {profile.linkedin && (
                                                <a href={profile.linkedin} target="_blank" rel="noopener noreferrer" className="p-1.5 bg-[color:var(--color-canvas)] hover:bg-[color:var(--color-surface)] rounded-md border border-[color:var(--color-border)] transition-colors group">
                                                    <Linkedin className="w-4 h-4 text-[color:var(--color-text-secondary)] group-hover:text-[#0A66C2]" />
                                                </a>
                                            )}
                                            {profile.github && (
                                                <a href={profile.github} target="_blank" rel="noopener noreferrer" className="p-1.5 bg-[color:var(--color-canvas)] hover:bg-[color:var(--color-surface)] rounded-md border border-[color:var(--color-border)] transition-colors group">
                                                    <Github className="w-4 h-4 text-[color:var(--color-text-secondary)] group-hover:text-[color:var(--color-text-primary)]" />
                                                </a>
                                            )}
                                            {profile.twitter && (
                                                <a href={profile.twitter} target="_blank" rel="noopener noreferrer" className="p-1.5 bg-[color:var(--color-canvas)] hover:bg-[color:var(--color-surface)] rounded-md border border-[color:var(--color-border)] transition-colors group">
                                                    <Twitter className="w-4 h-4 text-[color:var(--color-text-secondary)] group-hover:text-[#1DA1F2]" />
                                                </a>
                                            )}
                                        </div>
                                    )}
                                </div>
                            </div>
                            {editMode ? (
                                <div className="flex gap-2">
                                    <button onClick={() => setEditMode(false)} className="px-4 py-2 rounded-lg text-sm font-medium text-[color:var(--color-text-secondary)] hover:bg-[color:var(--color-canvas)]  transition-colors">
                                        Cancel
                                    </button>
                                    <button onClick={() => setEditMode(false)} className="flex items-center gap-2 bg-[color:var(--color-accent)] hover:opacity-90 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors border border-vora-500/50 shadow-lg shadow-vora-500/20">
                                        <Save className="w-4 h-4" /> Save Profile
                                    </button>
                                </div>
                            ) : (
                                <button onClick={() => setEditMode(true)} className="flex items-center gap-2 bg-[color:var(--color-canvas)] hover:bg-[color:var(--color-surface)] text-[color:var(--color-text-primary)] px-4 py-2 rounded-lg text-sm font-medium transition-colors border border-[color:var(--color-border)]">
                                    <Edit2 className="w-4 h-4" /> Edit Profile
                                </button>
                            )}
                        </div>

                        {editMode ? (
                            <div className="grid grid-cols-2 gap-4">
                                <div className="col-span-2 sm:col-span-1">
                                    <label className="block text-xs text-[color:var(--color-text-secondary)] mb-1">Full Name</label>
                                    <input value={profile.name} onChange={e => setProfile({ ...profile, name: e.target.value })} className="w-full bg-[color:var(--color-surface)] border border-[color:var(--color-border)] focus:border-[color:var(--color-accent)] rounded-lg px-3 py-2 text-[color:var(--color-text-primary)] text-sm outline-none" />
                                </div>
                                <div className="col-span-2 sm:col-span-1">
                                    <label className="block text-xs text-[color:var(--color-text-secondary)] mb-1">Job Title</label>
                                    <input value={profile.jobTitle} onChange={e => setProfile({ ...profile, jobTitle: e.target.value })} className="w-full bg-[color:var(--color-surface)] border border-[color:var(--color-border)] focus:border-[color:var(--color-accent)] rounded-lg px-3 py-2 text-[color:var(--color-text-primary)] text-sm outline-none" />
                                </div>
                                <div className="col-span-2 sm:col-span-1">
                                    <label className="block text-xs text-[color:var(--color-text-secondary)] mb-1">Company</label>
                                    <input value={profile.company} onChange={e => setProfile({ ...profile, company: e.target.value })} className="w-full bg-[color:var(--color-surface)] border border-[color:var(--color-border)] focus:border-[color:var(--color-accent)] rounded-lg px-3 py-2 text-[color:var(--color-text-primary)] text-sm outline-none" />
                                </div>
                                <div className="col-span-2 sm:col-span-1">
                                    <label className="block text-xs text-[color:var(--color-text-secondary)] mb-1">Role Type</label>
                                    <input value={profile.roleType} onChange={e => setProfile({ ...profile, roleType: e.target.value })} className="w-full bg-[color:var(--color-surface)] border border-[color:var(--color-border)] focus:border-[color:var(--color-accent)] rounded-lg px-3 py-2 text-[color:var(--color-text-primary)] text-sm outline-none" />
                                </div>
                                <div className="col-span-2 sm:col-span-1">
                                    <label className="block text-xs text-[color:var(--color-text-secondary)] mb-1">Industry Focus</label>
                                    <input value={profile.industry} onChange={e => setProfile({ ...profile, industry: e.target.value })} className="w-full bg-[color:var(--color-surface)] border border-[color:var(--color-border)] focus:border-[color:var(--color-accent)] rounded-lg px-3 py-2 text-[color:var(--color-text-primary)] text-sm outline-none" />
                                </div>
                                <div className="col-span-2 sm:col-span-1">
                                    <label className="block text-xs text-[color:var(--color-text-secondary)] mb-1">Location</label>
                                    <input value={profile.location} onChange={e => setProfile({ ...profile, location: e.target.value })} className="w-full bg-[color:var(--color-surface)] border border-[color:var(--color-border)] focus:border-[color:var(--color-accent)] rounded-lg px-3 py-2 text-[color:var(--color-text-primary)] text-sm outline-none" />
                                </div>
                                <div className="col-span-2 sm:col-span-1">
                                    <label className="block text-xs text-[color:var(--color-text-secondary)] mb-1">LinkedIn URL</label>
                                    <input value={profile.linkedin} onChange={e => setProfile({ ...profile, linkedin: e.target.value })} className="w-full bg-[color:var(--color-surface)] border border-[color:var(--color-border)] focus:border-[color:var(--color-accent)] rounded-lg px-3 py-2 text-[color:var(--color-text-primary)] text-sm outline-none" />
                                </div>
                                <div className="col-span-2 sm:col-span-1">
                                    <label className="block text-xs text-[color:var(--color-text-secondary)] mb-1">GitHub URL</label>
                                    <input value={profile.github} onChange={e => setProfile({ ...profile, github: e.target.value })} className="w-full bg-[color:var(--color-surface)] border border-[color:var(--color-border)] focus:border-[color:var(--color-accent)] rounded-lg px-3 py-2 text-[color:var(--color-text-primary)] text-sm outline-none" />
                                </div>
                                <div className="col-span-2 sm:col-span-1">
                                    <label className="block text-xs text-[color:var(--color-text-secondary)] mb-1">Twitter/X URL</label>
                                    <input value={profile.twitter} onChange={e => setProfile({ ...profile, twitter: e.target.value })} className="w-full bg-[color:var(--color-surface)] border border-[color:var(--color-border)] focus:border-[color:var(--color-accent)] rounded-lg px-3 py-2 text-[color:var(--color-text-primary)] text-sm outline-none" />
                                </div>
                                <div className="col-span-2 sm:col-span-1">
                                    <label className="block text-xs text-[color:var(--color-text-secondary)] mb-1">Default Currency</label>
                                    <CustomSelect
                                        value={profile.currency}
                                        onChange={val => setProfile({ ...profile, currency: val })}
                                        options={["USD ($)", "EUR (€)", "INR (₹)"]}
                                    />
                                </div>
                                <div className="col-span-2 sm:col-span-1">
                                    <label className="block text-xs text-[color:var(--color-text-secondary)] mb-1">Timezone</label>
                                    <CustomSelect
                                        value={profile.timezone}
                                        onChange={val => setProfile({ ...profile, timezone: val })}
                                        options={["(UTC-08:00) Pacific Time", "(UTC-05:00) Eastern Time", "(UTC+00:00) GMT", "(UTC+05:30) Asia/Kolkata"]}
                                    />
                                </div>
                                <div className="col-span-2">
                                    <label className="block text-xs text-[color:var(--color-text-secondary)] mb-1">Skills (comma separated)</label>
                                    <input value={profile.skills.join(", ")} onChange={e => setProfile({ ...profile, skills: e.target.value.split(",").map(s => s.trim()) })} className="w-full bg-[color:var(--color-surface)] border border-[color:var(--color-border)] focus:border-[color:var(--color-accent)] rounded-lg px-3 py-2 text-[color:var(--color-text-primary)] text-sm outline-none" />
                                </div>
                                <div className="col-span-2">
                                    <label className="block text-xs text-[color:var(--color-text-secondary)] mb-1">Short Bio</label>
                                    <textarea value={profile.bio} onChange={e => setProfile({ ...profile, bio: e.target.value })} rows={2} className="w-full bg-[color:var(--color-surface)] border border-[color:var(--color-border)] focus:border-[color:var(--color-accent)] rounded-lg px-3 py-2 text-[color:var(--color-text-primary)] text-sm outline-none resize-none" />
                                </div>
                            </div>
                        ) : (
                            <div className="grid grid-cols-2 lg:grid-cols-3 gap-3">
                                {[
                                    { label: "Job Title", value: profile.jobTitle, icon: Briefcase },
                                    { label: "Role Type", value: profile.roleType, icon: UserCheck },
                                    { label: "Industry", value: profile.industry, icon: Activity },
                                    { label: "Company", value: profile.company, icon: Building2 },
                                    { label: "Location", value: profile.location, icon: MapPin },
                                    { label: "Timezone", value: profile.timezone, icon: Clock },
                                ].map((field) => (
                                    <div key={field.label} className="col-span-2 sm:col-span-1 flex items-center justify-between group bg-[color:var(--color-canvas)] rounded-xl px-4 py-3 border border-[color:var(--color-border)] hover:border-[color:var(--color-text-secondary)] hover:bg-[color:var(--color-surface)] hover:-translate-y-0.5 hover:shadow-sm transition-all duration-300">
                                        <div className="flex items-center gap-3 overflow-hidden">
                                            <div className="w-8 h-8 rounded-full bg-[color:var(--color-surface)] flex items-center justify-center shrink-0 border border-[color:var(--color-border)] transition-colors group-hover:bg-[color:var(--color-canvas)]">
                                                <field.icon className="w-4 h-4 text-[color:var(--color-text-secondary)] group-hover:text-[color:var(--color-accent)] transition-colors" />
                                            </div>
                                            <div className="overflow-hidden">
                                                <div className="text-xs text-[color:var(--color-text-secondary)] mb-0.5">{field.label}</div>
                                                <div className="text-sm font-medium text-[color:var(--color-text-primary)] truncate">{field.value}</div>
                                            </div>
                                        </div>
                                    </div>
                                ))}
                                {/* Skills Block */}
                                <div className="col-span-2 lg:col-span-3 bg-[color:var(--color-canvas)] rounded-xl px-5 py-4 border border-[color:var(--color-border)] mt-2">
                                    <div className="flex items-center gap-2 mb-3">
                                        <Target className="w-4 h-4 text-[color:var(--color-text-secondary)]" />
                                        <span className="text-xs text-[color:var(--color-text-secondary)] font-medium ">Top Skills</span>
                                    </div>
                                    <div className="flex flex-wrap gap-2">
                                        {profile.skills.filter(s => s).map((skill, i) => (
                                            <span key={i} className="bg-vora-500/10 text-[color:var(--color-accent)] border border-vora-500/20 px-3 py-1 rounded-full text-xs font-semibold">
                                                {skill}
                                            </span>
                                        ))}
                                    </div>
                                </div>

                                {/* About Me Block */}
                                <div className="col-span-2 lg:col-span-3 flex items-start justify-between group bg-[color:var(--color-canvas)] rounded-xl px-4 py-4 border border-[color:var(--color-border)] hover:border-[color:var(--color-text-secondary)] hover:bg-[color:var(--color-surface)] hover:-translate-y-0.5 hover:shadow-sm transition-all duration-300">
                                    <div className="flex items-start gap-3">
                                        <div className="w-8 h-8 rounded-full bg-[color:var(--color-surface)] flex items-center justify-center shrink-0 border border-[color:var(--color-border)] transition-colors group-hover:bg-[color:var(--color-canvas)] mt-0.5">
                                            <Globe className="w-4 h-4 text-[color:var(--color-text-secondary)] group-hover:text-[color:var(--color-accent)] transition-colors" />
                                        </div>
                                        <div>
                                            <div className="text-xs text-[color:var(--color-text-secondary)] mb-1">About Me</div>
                                            <div className="text-sm font-medium text-[color:var(--color-text-primary)] leading-relaxed max-w-prose">{profile.bio}</div>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        )}
                    </div>
                </div>

                {/* Right Column (Usage & Stats) */}
                <div className="xl:col-span-1 space-y-6">

                    {/* Usage Dashboard */}
                    {usage && (
                        <div className="rounded-2xl p-6 relative overflow-hidden border border-[color:var(--color-border)] bg-[color:var(--color-surface)] transition-colors">
                            <div className="absolute top-0 right-0 p-3 opacity-20 dark:opacity-25 pointer-events-none select-none text-[color:var(--color-accent)]">
                                <Zap className="w-32 h-32" />
                            </div>

                            <div className="flex justify-between items-center mb-6">
                                <div className="flex items-center gap-2 relative z-10">
                                    <Zap className="w-5 h-5 text-[color:var(--color-accent)]" />
                                    <h2 className="text-lg font-bold text-[color:var(--color-text-primary)]">AI Quota</h2>
                                </div>
                                <span className="text-[10px] font-bold text-[color:var(--color-text-secondary)] bg-[color:var(--color-canvas)] px-2.5 py-1 rounded-md border border-[color:var(--color-border)] relative z-10">
                                    {usage.current_month}
                                </span>
                            </div>

                            <div className="mb-3 flex justify-between items-end relative z-10">
                                <div>
                                    <span className="text-4xl font-bold font-mono tracking-tight text-[color:var(--color-text-primary)]">{countUsed}</span>
                                    <span className="text-sm font-semibold text-[color:var(--color-text-secondary)] ml-1.5">/ {usage.limit} Used</span>
                                </div>
                                <span className={`text-sm font-bold bg-[color:var(--color-canvas)] px-2 py-1 rounded-md mb-1 ${isWarn ? 'text-red-500 dark:text-red-400' : 'text-emerald-600 dark:text-emerald-400'}`}>
                                    {pct}%
                                </span>
                            </div>

                            <div className="h-2.5 w-full bg-[color:var(--color-canvas)] rounded-full overflow-hidden border border-[color:var(--color-border)] shadow-inner relative z-10">
                                <motion.div
                                    initial={{ width: 0 }}
                                    animate={{ width: `${pct}%` }}
                                    transition={{ duration: 1, ease: "easeOut" }}
                                    className={`h-full ${isWarn ? 'bg-red-500' : 'bg-gradient-to-r from-vora-500 to-purple-500'} rounded-full`}
                                />
                            </div>

                            {isWarn && (
                                <div className="mt-4 flex items-center gap-2 text-xs font-medium text-red-400 bg-red-500/10 p-3 rounded-lg border border-red-500/20 relative z-10">
                                    <AlertCircle className="w-4 h-4 shrink-0" />
                                    Approaching monthly quota limit.
                                </div>
                            )}
                        </div>
                    )}

                    {/* Platform Stats */}
                    <div className="rounded-2xl p-6 border border-[color:var(--color-border)] bg-[color:var(--color-surface)]">
                        <h3 className="text-xs font-bold text-[color:var(--color-text-secondary)] uppercase tracking-widest mb-4">Platform Stats</h3>
                        <div className="space-y-3">
                            <div className="flex items-center justify-between p-3.5 rounded-xl bg-[color:var(--color-canvas)] border border-[color:var(--color-border)] hover:bg-[color:var(--color-surface)] transition-colors">
                                <div className="flex items-center gap-3">
                                    <div className="p-2.5 bg-blue-500/10 rounded-lg border border-blue-500/10">
                                        <FileText className="w-4 h-4 text-blue-400" />
                                    </div>
                                    <div className="text-sm font-semibold text-[color:var(--color-text-primary)]">Generated</div>
                                </div>
                                <div className="text-xl font-bold font-mono tracking-tight text-[color:var(--color-text-primary)]">{stats.reportsGenerated}</div>
                            </div>

                            <div className="flex items-center justify-between p-3.5 rounded-xl bg-[color:var(--color-canvas)] border border-[color:var(--color-border)] hover:bg-[color:var(--color-surface)] transition-colors">
                                <div className="flex items-center gap-3">
                                    <div className="p-2.5 bg-yellow-500/10 rounded-lg border border-yellow-500/10">
                                        <Star className="w-4 h-4 text-yellow-500" />
                                    </div>
                                    <div className="text-sm font-semibold text-[color:var(--color-text-primary)]">Starred</div>
                                </div>
                                <div className="text-xl font-bold font-mono tracking-tight text-[color:var(--color-text-primary)]">{stats.starredReports}</div>
                            </div>

                            <div className="flex items-center justify-between p-3.5 rounded-xl bg-[color:var(--color-canvas)] border border-[color:var(--color-border)] hover:bg-[color:var(--color-surface)] transition-colors">
                                <div className="flex items-center gap-3">
                                    <div className="p-2.5 bg-purple-500/10 rounded-lg border border-purple-500/10">
                                        <Calendar className="w-4 h-4 text-purple-400" />
                                    </div>
                                    <div className="text-sm font-semibold text-[color:var(--color-text-primary)]">Joined</div>
                                </div>
                                <div className="text-sm font-bold text-[color:var(--color-text-primary)]">{stats.memberSince}</div>
                            </div>
                        </div>
                    </div>

                </div>
            </div>
        </div>
    );
}
