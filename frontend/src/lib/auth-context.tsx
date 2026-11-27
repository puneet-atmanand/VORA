"use client";
import { createContext, useContext, useState, useEffect, ReactNode } from "react";
import { authApi } from "@/lib/api";

interface User {
    id: string;
    email: string;
    name?: string;
    avatar_url?: string;
    is_admin?: boolean;
}

interface AuthContextType {
    user: User | null;
    loading: boolean;
    login: (email: string, password: string) => Promise<void>;
    register: (email: string, password: string, name: string) => Promise<void>;
    logout: () => void;
}

const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
    const [user, setUser] = useState<User | null>(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const token = localStorage.getItem("vora_access_token");
        if (token) {
            authApi.me()
                .then((res) => setUser(res.data))
                .catch(() => {
                    localStorage.removeItem("vora_access_token");
                    localStorage.removeItem("vora_refresh_token");
                })
                .finally(() => setLoading(false));
        } else {
            setLoading(false);
        }
    }, []);

    const login = async (email: string, password: string) => {
        const res = await authApi.login({ email, password });
        const { access_token, refresh_token, user: userData } = res.data;
        localStorage.setItem("vora_access_token", access_token);
        localStorage.setItem("vora_refresh_token", refresh_token);
        setUser(userData);
    };

    const register = async (email: string, password: string, name: string) => {
        const res = await authApi.register({ email, password, name });
        const { access_token, refresh_token, user: userData } = res.data;
        localStorage.setItem("vora_access_token", access_token);
        localStorage.setItem("vora_refresh_token", refresh_token);
        setUser(userData);
    };

    const logout = () => {
        localStorage.removeItem("vora_access_token");
        localStorage.removeItem("vora_refresh_token");
        setUser(null);
    };

    return (
        <AuthContext.Provider value={{ user, loading, login, register, logout }}>
            {children}
        </AuthContext.Provider>
    );
}

export const useAuth = () => {
    const ctx = useContext(AuthContext);
    if (!ctx) throw new Error("useAuth must be used within AuthProvider");
    return ctx;
};
