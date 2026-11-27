import axios from "axios";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export const api = axios.create({
    baseURL: API_URL,
    headers: { "Content-Type": "application/json" },
});

// Attach JWT token to every request
api.interceptors.request.use((config) => {
    if (typeof window !== "undefined") {
        const token = localStorage.getItem("vora_access_token");
        if (token) config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
});

// Auto-refresh on 401
api.interceptors.response.use(
    (res) => res,
    async (error) => {
        if (error.response?.status === 401 && typeof window !== "undefined") {
            const refresh = localStorage.getItem("vora_refresh_token");
            if (refresh) {
                try {
                    const res = await axios.post(`${API_URL}/api/auth/refresh`, null, {
                        headers: { Authorization: `Bearer ${refresh}` },
                    });
                    const newToken = res.data.access_token;
                    localStorage.setItem("vora_access_token", newToken);
                    error.config.headers.Authorization = `Bearer ${newToken}`;
                    return api(error.config);
                } catch {
                    localStorage.clear();
                    window.location.href = "/auth/login";
                }
            }
        }
        return Promise.reject(error);
    }
);

// Auth
export const authApi = {
    register: (data: { email: string; password: string; name: string }) =>
        api.post("/api/auth/register", data),
    login: (data: { email: string; password: string }) =>
        api.post("/api/auth/login", data),
    forgotPassword: (email: string) => api.post("/api/auth/forgot-password", { email }),
    resetPassword: (token: string, new_password: string) => api.post("/api/auth/reset-password", { token, new_password }),
    me: () => api.get("/api/auth/me"),
    usage: () => api.get("/api/auth/usage"),
    stats: () => api.get("/api/auth/stats"),
};

// Validation
export const validationApi = {
    validate: (data: {
        startup_name: string;
        idea: string;
        industry: string;
        target_customers: string;
        target_country: string;
        business_model?: string;
    }) => api.post("/api/validate", data),
    getProjectStatus: (projectId: string) =>
        api.get(`/api/projects/${projectId}/status`),
    getProjectReport: (projectId: string) =>
        api.get(`/api/projects/${projectId}/report`),
};

// Reports
export const reportsApi = {
    list: () => api.get("/api/reports"),
    get: (id: string) => api.get(`/api/reports/${id}`),
    downloadPdf: (id: string) =>
        api.get(`/api/reports/${id}/pdf`, { responseType: "blob" }),
    downloadPitchDeck: (id: string) =>
        api.get(`/api/reports/${id}/pitch-deck`, { responseType: "blob" }),
    share: (id: string) => api.post(`/api/reports/${id}/share`),
    chat: (id: string, message: string) => api.post(`/api/reports/${id}/chat`, { message }),
    toggleStar: (id: string) => api.post(`/api/reports/${id}/star`),
};

// Share
export const shareApi = {
    getPublicReport: (slug: string) => api.get(`/api/share/${slug}`),
    downloadPdf: (slug: string) =>
        api.get(`/api/share/${slug}/pdf`, { responseType: "blob" }),
};

// Versioning
export const startupsApi = {
    history: (startupName: string) =>
        api.get(`/api/startups/${encodeURIComponent(startupName)}/history`),
};

// Analytics
export const analyticsApi = {
    getPlatformStats: () => api.get("/api/analytics"),
};

// Comments
export const commentsApi = {
    list: (reportId: string) => api.get(`/api/reports/${reportId}/comments`),
    create: (reportId: string, data: { text: string; author_name: string; user_id?: string }) => api.post(`/api/reports/${reportId}/comments`, data),
};

// Geographic Expansion
export const geoApi = {
    expand: (data: { project_id: string; target_countries: string[] }) => api.post("/api/geo/expand", data),
    list: (project_id: string) => api.get(`/api/geo/${project_id}`),
};

// Admin
export const adminApi = {
    getStats: () => api.get("/api/admin/stats"),
    getUsers: () => api.get("/api/admin/users"),
    getRecentReports: () => api.get("/api/admin/recent-reports")
};
