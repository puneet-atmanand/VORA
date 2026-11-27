"use client";
import { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { X, MessageSquare, Send, Loader2 } from "lucide-react";
import { commentsApi } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

interface Comment {
    id: string;
    text: string;
    author_name: string;
    created_at: string;
}

export default function TeamCommentsDrawer({ reportId, isOpen, onClose }: { reportId: string, isOpen: boolean, onClose: () => void }) {
    const { user } = useAuth();
    const [comments, setComments] = useState<Comment[]>([]);
    const [loading, setLoading] = useState(false);
    const [newComment, setNewComment] = useState("");
    const [submitting, setSubmitting] = useState(false);

    useEffect(() => {
        if (isOpen) {
            setLoading(true);
            commentsApi.list(reportId)
                .then(res => { setComments(res.data); })
                .catch(() => { })
                .finally(() => setLoading(false));
        }
    }, [isOpen, reportId]);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!newComment.trim()) return;

        setSubmitting(true);
        try {
            const res = await commentsApi.create(reportId, {
                text: newComment,
                author_name: user?.name || user?.email || "Guest User",
                user_id: user?.id
            });
            setComments([...comments, res.data]);
            setNewComment("");
        } catch (error) {
            console.error("Failed to post comment");
        } finally {
            setSubmitting(false);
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
                                <MessageSquare className="w-5 h-5" style={{ color: "var(--color-accent)" }} />
                                <h2 className="text-base font-semibold" style={{ color: "var(--color-text-primary)" }}>Team notes</h2>
                                <span
                                    className="ml-2 text-xs px-2 py-0.5 rounded-full"
                                    style={{
                                        backgroundColor: "color-mix(in srgb, var(--color-accent) 12%, transparent)",
                                        color: "var(--color-accent)",
                                    }}
                                >
                                    {comments.length}
                                </span>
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

                        {/* List */}
                        <div className="flex-1 overflow-y-auto p-4 space-y-4">
                            {loading ? (
                                <div className="flex justify-center p-8">
                                    <Loader2 className="w-6 h-6 animate-spin" style={{ color: "var(--color-accent)" }} />
                                </div>
                            ) : comments.length === 0 ? (
                                <div className="text-center py-10 text-sm" style={{ color: "var(--color-text-secondary)" }}>
                                    No comments yet. Start the discussion!
                                </div>
                            ) : (
                                comments.map(c => (
                                    <div
                                        key={c.id}
                                        className="rounded-xl p-4"
                                        style={{ backgroundColor: "var(--color-canvas)", border: "1px solid var(--color-border)" }}
                                    >
                                        <div className="flex items-center justify-between mb-2">
                                            <div className="font-medium text-sm" style={{ color: "var(--color-text-primary)" }}>{c.author_name}</div>
                                            <div className="text-xs" style={{ color: "var(--color-text-secondary)" }}>
                                                {new Date(c.created_at).toLocaleDateString()} {new Date(c.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                                            </div>
                                        </div>
                                        <div className="text-sm leading-relaxed whitespace-pre-wrap" style={{ color: "var(--color-text-primary)" }}>{c.text}</div>
                                    </div>
                                ))
                            )}
                        </div>

                        {/* Input */}
                        <div className="p-4" style={{ borderTop: "1px solid var(--color-border)" }}>
                            <form onSubmit={handleSubmit} className="flex gap-2">
                                <input
                                    type="text"
                                    value={newComment}
                                    onChange={(e) => setNewComment(e.target.value)}
                                    placeholder="Write a note..."
                                    className="flex-1 rounded-lg px-4 py-2 text-sm outline-none transition-all"
                                    style={{
                                        backgroundColor: "var(--color-canvas)",
                                        border: "1px solid var(--color-border)",
                                        color: "var(--color-text-primary)",
                                    }}
                                    onFocus={e => (e.target.style.borderColor = "var(--color-accent)")}
                                    onBlur={e => (e.target.style.borderColor = "var(--color-border)")}
                                    disabled={submitting}
                                />
                                <button
                                    type="submit"
                                    disabled={submitting || !newComment.trim()}
                                    className="text-white p-2.5 rounded-lg transition-opacity disabled:opacity-50 flex items-center justify-center shrink-0"
                                    style={{ backgroundColor: "var(--color-accent)" }}
                                >
                                    {submitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
                                </button>
                            </form>
                        </div>
                    </motion.div>
                </>
            )}
        </AnimatePresence>
    );
}
