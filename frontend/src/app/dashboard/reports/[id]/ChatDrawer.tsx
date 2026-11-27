"use client";
import { useState, useRef, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { X, Sparkles, Send, Loader2, Bot, User } from "lucide-react";
import { useTheme } from "next-themes";
import { reportsApi } from "@/lib/api";
import ReactMarkdown from "react-markdown";

interface ChatMessage {
    id: string;
    role: "user" | "vora";
    text: string;
}

export default function ChatDrawer({ reportId, isOpen, onClose }: { reportId: string, isOpen: boolean, onClose: () => void }) {
    const { resolvedTheme } = useTheme();
    const isDark = resolvedTheme === "dark";
    const [messages, setMessages] = useState<ChatMessage[]>([
        { id: "1", role: "vora", text: "Hi! I'm VORA. I just analyzed this startup report. What would you like to know?" }
    ]);
    const [input, setInput] = useState("");
    const [loading, setLoading] = useState(false);
    const messagesEndRef = useRef<HTMLDivElement>(null);

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    };

    useEffect(() => {
        if (isOpen) { scrollToBottom(); }
    }, [messages, isOpen]);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!input.trim()) return;

        const userMsg: ChatMessage = { id: Date.now().toString(), role: "user", text: input.trim() };
        setMessages(prev => [...prev, userMsg]);
        setInput("");
        setLoading(true);

        try {
            const res = await reportsApi.chat(reportId, userMsg.text);
            const voraMsg: ChatMessage = {
                id: (Date.now() + 1).toString(),
                role: "vora",
                text: res.data.reply
            };
            setMessages(prev => [...prev, voraMsg]);
        } catch (error: any) {
            const errorMsg: ChatMessage = {
                id: (Date.now() + 1).toString(),
                role: "vora",
                text: `❌ Error: ${error.response?.data?.detail || "Failed to get a response. Please try again."}`
            };
            setMessages(prev => [...prev, errorMsg]);
        } finally {
            setLoading(false);
        }
    };

    return (
        <AnimatePresence>
            {isOpen && (
                <>
                    {/* Backdrop */}
                    <motion.div
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        onClick={onClose}
                        className="fixed inset-0 z-40 backdrop-blur-sm"
                        style={{ backgroundColor: "rgba(0,0,0,0.3)" }}
                    />

                    {/* Drawer */}
                    <motion.div
                        initial={{ x: "100%" }}
                        animate={{ x: 0 }}
                        exit={{ x: "100%" }}
                        transition={{ type: "spring", damping: 25, stiffness: 200 }}
                        className="fixed inset-y-0 right-0 w-full max-w-md shadow-2xl z-50 flex flex-col"
                        style={{ backgroundColor: "var(--color-surface)", borderLeft: "1px solid var(--color-border)" }}
                    >
                        {/* Header */}
                        <div
                            className="flex items-center justify-between p-4"
                            style={{ borderBottom: "1px solid var(--color-border)" }}
                        >
                            <div className="flex items-center gap-2">
                                <div
                                    className="p-1.5 rounded-lg"
                                    style={{ backgroundColor: "color-mix(in srgb, var(--color-accent) 12%, transparent)" }}
                                >
                                    <Sparkles className="w-5 h-5" style={{ color: "var(--color-accent)" }} />
                                </div>
                                <div>
                                    <h2 className="text-base font-semibold leading-tight" style={{ color: "var(--color-text-primary)" }}>Ask VORA</h2>
                                    <p className="text-xs" style={{ color: "var(--color-text-secondary)" }}>AI report assistant</p>
                                </div>
                            </div>
                            <button
                                onClick={onClose}
                                className="p-1 rounded-lg transition-colors"
                                style={{ color: "var(--color-text-secondary)" }}
                                onMouseEnter={e => (e.currentTarget.style.backgroundColor = "var(--color-canvas)")}
                                onMouseLeave={e => (e.currentTarget.style.backgroundColor = "transparent")}
                            >
                                <X className="w-5 h-5" />
                            </button>
                        </div>

                        {/* Messages */}
                        <div className="flex-1 overflow-y-auto p-4 space-y-4">
                            {messages.map(msg => (
                                <div key={msg.id} className={`flex flex-col ${msg.role === "user" ? "items-end" : "items-start"}`}>
                                    <div className="flex items-center gap-2 mb-1.5 px-1">
                                        {msg.role === "vora" ? (
                                            <>
                                                <Bot className="w-3.5 h-3.5" style={{ color: "var(--color-accent)" }} />
                                                <span className="text-xs font-medium" style={{ color: "var(--color-text-secondary)" }}>VORA</span>
                                            </>
                                        ) : (
                                            <>
                                                <span className="text-xs font-medium" style={{ color: "var(--color-text-secondary)" }}>You</span>
                                                <User className="w-3.5 h-3.5 text-blue-500" />
                                            </>
                                        )}
                                    </div>
                                    <div
                                        className={`px-4 py-3 rounded-2xl max-w-[85%] text-sm leading-relaxed ${isDark ? "prose prose-invert prose-sm" : "prose prose-sm"} ${msg.role === "user" ? "rounded-tr-none" : "rounded-tl-none"}`}
                                        style={msg.role === "user" ? {
                                            backgroundColor: "rgba(59,130,246,0.1)",
                                            border: "1px solid rgba(59,130,246,0.25)",
                                            color: isDark ? "#93c5fd" : "#1d4ed8",
                                        } : {
                                            backgroundColor: "var(--color-canvas)",
                                            border: "1px solid var(--color-border)",
                                            color: "var(--color-text-primary)",
                                        }}
                                    >
                                        {msg.role === "vora" ? (
                                            <ReactMarkdown>{msg.text}</ReactMarkdown>
                                        ) : (
                                            msg.text
                                        )}
                                    </div>
                                </div>
                            ))}
                            {loading && (
                                <div className="flex flex-col items-start">
                                    <div className="flex items-center gap-2 mb-1.5 px-1">
                                        <Bot className="w-3.5 h-3.5" style={{ color: "var(--color-accent)" }} />
                                        <span className="text-xs font-medium" style={{ color: "var(--color-text-secondary)" }}>VORA</span>
                                    </div>
                                    <div
                                        className="px-4 py-3 rounded-2xl rounded-tl-none"
                                        style={{ backgroundColor: "var(--color-canvas)", border: "1px solid var(--color-border)" }}
                                    >
                                        <div className="flex gap-1">
                                            <span className="w-2 h-2 rounded-full animate-bounce [animation-delay:-0.3s]" style={{ backgroundColor: "var(--color-text-secondary)" }} />
                                            <span className="w-2 h-2 rounded-full animate-bounce [animation-delay:-0.15s]" style={{ backgroundColor: "var(--color-text-secondary)" }} />
                                            <span className="w-2 h-2 rounded-full animate-bounce" style={{ backgroundColor: "var(--color-text-secondary)" }} />
                                        </div>
                                    </div>
                                </div>
                            )}
                            <div ref={messagesEndRef} />
                        </div>

                        {/* Input */}
                        <div className="p-4" style={{ borderTop: "1px solid var(--color-border)" }}>
                            <form onSubmit={handleSubmit} className="flex flex-col gap-2">
                                <div className="flex gap-2">
                                    <input
                                        type="text"
                                        value={input}
                                        onChange={(e) => setInput(e.target.value)}
                                        placeholder="Ask about this report..."
                                        className="flex-1 rounded-xl px-4 py-3 text-sm outline-none transition-all"
                                        style={{
                                            backgroundColor: "var(--color-canvas)",
                                            border: "1px solid var(--color-border)",
                                            color: "var(--color-text-primary)",
                                        }}
                                        onFocus={e => (e.target.style.borderColor = "var(--color-accent)")}
                                        onBlur={e => (e.target.style.borderColor = "var(--color-border)")}
                                        disabled={loading}
                                    />
                                    <button
                                        type="submit"
                                        disabled={loading || !input.trim()}
                                        className="text-white p-3 rounded-xl transition-opacity disabled:opacity-50 flex items-center justify-center shrink-0"
                                        style={{ backgroundColor: "var(--color-accent)" }}
                                    >
                                        {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <Send className="w-5 h-5" />}
                                    </button>
                                </div>
                                <div className="text-[10px] text-center" style={{ color: "var(--color-text-secondary)" }}>
                                    Chat sessions are not saved. Context is limited to this report.
                                </div>
                            </form>
                        </div>
                    </motion.div>
                </>
            )}
        </AnimatePresence>
    );
}
