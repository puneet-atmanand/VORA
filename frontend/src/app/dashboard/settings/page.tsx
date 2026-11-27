"use client";
import { useEffect, useState } from "react";
import { Settings2, Palette, Bell, Sun, Moon, Monitor } from "lucide-react";
import { useTheme } from "next-themes";

export default function SettingsPage() {
    const { theme, setTheme } = useTheme();
    const [mounted, setMounted] = useState(false);

    useEffect(() => {
        setMounted(true);
    }, []);

    const currentTheme = mounted ? theme : "system";

    return (
        <div className="p-8 max-w-2xl">
            <h1 className="text-2xl font-semibold mb-2" style={{ color: "var(--color-text-primary)" }}>Settings</h1>
            <p className="text-sm mb-8" style={{ color: "var(--color-text-secondary)" }}>Manage your preferences and account settings.</p>

            <div className="space-y-4">
                {/* Appearance — fully functional theme picker */}
                <div
                    className="rounded-2xl p-6"
                    style={{ backgroundColor: "var(--color-surface)", border: "1px solid var(--color-border)" }}
                >
                    <div className="flex items-center gap-3 mb-5">
                        <div
                            className="w-10 h-10 rounded-xl flex items-center justify-center"
                            style={{ backgroundColor: "color-mix(in srgb, var(--color-accent) 12%, transparent)" }}
                        >
                            <Palette className="w-5 h-5" style={{ color: "var(--color-accent)" }} />
                        </div>
                        <div>
                            <div className="font-medium text-sm" style={{ color: "var(--color-text-primary)" }}>Appearance</div>
                            <div className="text-xs mt-0.5" style={{ color: "var(--color-text-secondary)" }}>Choose your preferred interface theme</div>
                        </div>
                    </div>

                    <div className="grid grid-cols-3 gap-3">
                        {[
                            { value: "light",  label: "Light",  Icon: Sun },
                            { value: "dark",   label: "Dark",   Icon: Moon },
                            { value: "system", label: "System", Icon: Monitor },
                        ].map(({ value, label, Icon }) => {
                            const isSelected = currentTheme === value;
                            return (
                                <button
                                    key={value}
                                    onClick={() => setTheme(value)}
                                    className="flex flex-col items-center gap-2 px-4 py-4 rounded-xl border transition-all text-sm font-medium"
                                    style={isSelected ? {
                                        borderColor: "var(--color-accent)",
                                        backgroundColor: "color-mix(in srgb, var(--color-accent) 8%, transparent)",
                                        color: "var(--color-accent)",
                                    } : {
                                        borderColor: "var(--color-border)",
                                        backgroundColor: "var(--color-canvas)",
                                        color: "var(--color-text-secondary)",
                                    }}
                                >
                                    <Icon className="w-5 h-5" style={{ color: isSelected ? "var(--color-accent)" : "var(--color-text-secondary)" }} />
                                    <span>{label}</span>
                                </button>
                            );
                        })}
                    </div>
                </div>

                {/* Notifications */}
                <div
                    className="rounded-2xl p-5 flex items-center gap-4"
                    style={{ backgroundColor: "var(--color-surface)", border: "1px solid var(--color-border)" }}
                >
                    <div
                        className="w-10 h-10 rounded-xl flex items-center justify-center"
                        style={{ backgroundColor: "color-mix(in srgb, var(--color-accent) 12%, transparent)" }}
                    >
                        <Bell className="w-5 h-5" style={{ color: "var(--color-accent)" }} />
                    </div>
                    <div className="flex-1">
                        <div className="font-medium text-sm" style={{ color: "var(--color-text-primary)" }}>Notifications</div>
                        <div className="text-xs mt-0.5" style={{ color: "var(--color-text-secondary)" }}>Email notifications when validation is complete.</div>
                    </div>
                    <span
                        className="text-xs px-2.5 py-1 rounded-full"
                        style={{ backgroundColor: "var(--color-canvas)", color: "var(--color-text-secondary)", border: "1px solid var(--color-border)" }}
                    >
                        Coming soon
                    </span>
                </div>

                {/* API Keys */}
                <div
                    className="rounded-2xl p-5 flex items-center gap-4"
                    style={{ backgroundColor: "var(--color-surface)", border: "1px solid var(--color-border)" }}
                >
                    <div
                        className="w-10 h-10 rounded-xl flex items-center justify-center"
                        style={{ backgroundColor: "color-mix(in srgb, var(--color-accent) 12%, transparent)" }}
                    >
                        <Settings2 className="w-5 h-5" style={{ color: "var(--color-accent)" }} />
                    </div>
                    <div className="flex-1">
                        <div className="font-medium text-sm" style={{ color: "var(--color-text-primary)" }}>API Keys</div>
                        <div className="text-xs mt-0.5" style={{ color: "var(--color-text-secondary)" }}>Connect your own Gemini or Tavily API keys.</div>
                    </div>
                    <span
                        className="text-xs px-2.5 py-1 rounded-full"
                        style={{ backgroundColor: "var(--color-canvas)", color: "var(--color-text-secondary)", border: "1px solid var(--color-border)" }}
                    >
                        Coming soon
                    </span>
                </div>
            </div>
        </div>
    );
}
