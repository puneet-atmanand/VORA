"use client";
import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import Image from "next/image";
import { motion } from "framer-motion";
import { useTheme } from "next-themes";
import { useAuth } from "@/lib/auth-context";
import { Mail, Lock, User, AlertCircle, Eye, EyeOff, CheckCircle2, Sun, Moon } from "lucide-react";
import { VoraLogo } from "@/components/ui/VoraLogo";
import { marketingImages, registerCarouselSlides } from "@/config/marketingImages";

export default function RegisterPage() {
    const { resolvedTheme, setTheme } = useTheme();
    const [mounted, setMounted] = useState(false);
    useEffect(() => {
        setMounted(true);
    }, []);
    const isDark = mounted ? resolvedTheme === "dark" : true;

    const [form, setForm] = useState({ name: "", email: "", password: "", confirmPassword: "" });
    const [showPassword, setShowPassword] = useState(false);
    const [showConfirmPassword, setShowConfirmPassword] = useState(false);
    const [acceptedTerms, setAcceptedTerms] = useState(false);
    
    // Carousel State
    const [currentSlide, setCurrentSlide] = useState(0);

    // Auto-slide effect
    useEffect(() => {
        const timer = setInterval(() => {
            setCurrentSlide((prev) => (prev + 1) % registerCarouselSlides.length);
        }, 5000);
        return () => clearInterval(timer);
    }, []);

    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);
    const [googleLoading, setGoogleLoading] = useState(false);
    const { register } = useAuth();
    const router = useRouter();

    const calculateStrength = (pass: string) => {
        let score = 0;
        if (pass.length > 5) score += 1;
        if (pass.length > 8) score += 1;
        if (/[A-Z]/.test(pass)) score += 1;
        if (/[0-9]/.test(pass)) score += 1;
        if (/[^A-Za-z0-9]/.test(pass)) score += 1;
        if (score === 0) return 0;
        if (score <= 2) return 1;
        if (score <= 4) return 2;
        return 3;
    };
    const strength = calculateStrength(form.password);

    const handleGoogleLogin = async () => {
        setGoogleLoading(true);
        try {
            const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/api/auth/google`);
            const data = await res.json();
            if (data.url) window.location.href = data.url;
            else setError("Google sign-in is not configured. Please contact support.");
        } catch {
            setError("Could not connect to server for Google sign-in.");
        } finally {
            setGoogleLoading(false);
        }
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError("");

        if (form.password.length < 8) {
            setError("Password must be at least 8 characters");
            return;
        }
        if (form.password !== form.confirmPassword) {
            setError("Passwords do not match");
            return;
        }
        if (!acceptedTerms) {
            setError("You must accept the Terms of Service and Privacy Policy to continue.");
            return;
        }

        setLoading(true);
        try {
            await register(form.email, form.password, form.name);
            router.push("/dashboard");
        } catch (err: any) {
            setError(err?.response?.data?.detail || "Registration failed");
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="min-h-screen lg:h-screen w-full flex flex-col lg:flex-row vora-register-bg p-3 sm:p-4 lg:p-4 xl:p-6 lg:gap-4 xl:gap-6 font-sans overflow-y-auto lg:overflow-hidden transition-colors duration-300 box-border">
            
            {/* LEFT PANEL - SHOWCASE (Integrated Floating Illustrations & Native HTML Typography) */}
            <div className="hidden lg:flex w-[55%] shrink-0 relative flex-col items-center justify-center overflow-hidden lg:rounded-[24px] bg-transparent">
                
                {/* Carousel Slides Track */}
                <div 
                    className="flex w-full h-full transition-transform duration-700 ease-in-out z-10"
                    style={{ transform: `translateX(-${currentSlide * 100}%)` }}
                >
                    {registerCarouselSlides.map((slide, index) => (
                        <div 
                            key={slide.id} 
                            className="w-full h-full flex-[0_0_100%] flex flex-col items-center justify-center relative px-8 py-10 text-center select-none"
                        >
                            {/* Subtle Ambient Glow behind the robot illustration */}
                            <div className="absolute top-[38%] left-1/2 -translate-x-1/2 -translate-y-1/2 w-[380px] xl:w-[460px] h-[380px] xl:h-[460px] pointer-events-none -z-0">
                                {/* Dark Mode Glow: Electric blue & violet ambient light */}
                                <div className="hidden dark:block w-full h-full rounded-full blur-[80px] opacity-70 bg-[radial-gradient(circle,rgba(14,116,233,0.28)_0%,rgba(139,92,246,0.2)_45%,rgba(217,70,239,0.08)_70%,transparent_80%)]" />
                                {/* Light Mode Glow: Soft lavender & pastel pink ambient light */}
                                <div className="block dark:hidden w-full h-full rounded-full blur-[70px] opacity-65 bg-[radial-gradient(circle,rgba(183,122,255,0.25)_0%,rgba(242,162,232,0.18)_50%,transparent_75%)]" />
                            </div>

                            {/* Floating Transparent Robot Illustration */}
                            <div className="relative z-10 w-full max-w-[500px] h-[280px] xl:h-[350px] flex items-center justify-center mb-4 xl:mb-6">
                                {/* Dark Mode Transparent Robot Illustration */}
                                <Image
                                    src={slide.darkSrc}
                                    alt={slide.alt}
                                    width={1024}
                                    height={682}
                                    unoptimized
                                    className="hidden dark:block max-h-full w-auto object-contain drop-shadow-[0_22px_45px_rgba(14,116,233,0.22)] transition-transform duration-500 hover:scale-105 select-none pointer-events-none"
                                    priority={index === 0}
                                />
                                {/* Light Mode Transparent Robot Illustration */}
                                <Image
                                    src={slide.lightSrc}
                                    alt={slide.alt}
                                    width={1024}
                                    height={682}
                                    unoptimized
                                    className="block dark:hidden max-h-full w-auto object-contain drop-shadow-[0_18px_35px_rgba(139,92,246,0.20)] transition-transform duration-500 hover:scale-105 select-none pointer-events-none"
                                    priority={index === 0}
                                />
                            </div>

                            {/* Slide Content: Heading and Description as Native Website Typography */}
                            <div className="relative z-10 max-w-[480px] px-4 space-y-2.5">
                                <h2 className="text-2xl sm:text-3xl xl:text-[30px] font-bold tracking-tight text-[#0B0B1A] dark:text-[#F8F4FF] leading-tight">
                                    {slide.headingPrefix}
                                    <span className="bg-gradient-to-r from-[#7C3AED] via-[#9333EA] to-[#D946EF] dark:from-[#B77AFF] dark:via-[#D946EF] dark:to-[#FFA0C8] bg-clip-text text-transparent">
                                        {slide.highlightedText}
                                    </span>
                                    {slide.headingSuffix || ""}
                                </h2>
                                <p className="text-sm xl:text-[15px] text-[#4B5563] dark:text-[#C5B9D8] font-normal leading-relaxed">
                                    {slide.description}
                                </p>
                            </div>
                        </div>
                    ))}
                </div>

                {/* Interactive Carousel Pagination Indicators */}
                <div className="absolute bottom-6 left-1/2 -translate-x-1/2 flex items-center justify-center gap-2.5 z-20">
                    {registerCarouselSlides.map((_, index) => (
                        <button
                            key={index}
                            onClick={() => setCurrentSlide(index)}
                            className={`transition-all duration-300 focus:outline-none focus:ring-2 focus:ring-[#8B5CF6]/50 dark:focus:ring-[#B77AFF]/60 ${
                                currentSlide === index 
                                    ? "w-8 h-2 rounded-full bg-gradient-to-r from-[#7C3AED] to-[#D946EF] dark:from-[#B77AFF] dark:to-[#D946EF] shadow-[0_0_12px_rgba(183,122,255,0.7)]" 
                                    : "w-2 h-2 rounded-full bg-[#DCCAF5] hover:bg-[#B77AFF]/60 dark:bg-white/30 dark:hover:bg-white/60"
                            }`}
                            aria-label={`Go to slide ${index + 1}`}
                            aria-current={currentSlide === index ? "true" : "false"}
                        />
                    ))}
                </div>
            </div>



            {/* RIGHT PANEL - FORM */}
            <div className="w-full lg:flex-1 h-full flex flex-col items-center justify-center relative px-4 sm:px-6 lg:px-8 xl:px-12 py-2 sm:py-3 xl:py-4 z-10 lg:rounded-[24px] bg-transparent overflow-hidden box-border">
                {/* Mobile Background Gradient */}
                <div className="absolute inset-0 lg:hidden -z-10 opacity-20 blur-[100px] pointer-events-none dark:hidden">
                    <Image 
                        src={marketingImages.vora_gradient_01.src}
                        alt="Background gradient"
                        fill
                        className="object-cover"
                        priority
                    />
                </div>

                <motion.div
                    initial={{ opacity: 0, y: 15 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.5 }}
                    className="w-full max-w-[420px] mx-auto flex flex-col justify-center box-border my-auto"
                >
                    {/* Header: Centered Logo & Corner Theme Toggle */}
                    <header className="relative w-full flex items-center justify-center mb-2.5 sm:mb-3 xl:mb-4 px-1 min-h-[36px]">
                        <Link
                            href="/"
                            className="inline-flex items-center gap-2.5 group focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#8B5CF6] rounded-xl"
                            aria-label="VORA Homepage"
                        >
                            <div className="transition-transform duration-300 group-hover:scale-105 flex items-center">
                                <VoraLogo className="w-7 h-7 sm:w-8 sm:h-8" />
                            </div>
                            <span
                                className="text-[22px] sm:text-[24px] font-bold tracking-tight font-editorial leading-none flex items-center text-[#0C0826] dark:text-white"
                            >
                                VORA
                            </span>
                        </Link>

                        {/* Theme Toggle Button pinned to right corner */}
                        {mounted && (
                            <div className="absolute right-0 top-1/2 -translate-y-1/2">
                                <button
                                    type="button"
                                    onClick={() => setTheme(isDark ? "light" : "dark")}
                                    aria-label={isDark ? "Switch to light theme" : "Switch to dark theme"}
                                    className="w-8 h-8 sm:w-9 sm:h-9 rounded-xl border flex items-center justify-center transition-all duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#8B5CF6] hover:scale-105 bg-white/80 dark:bg-[#181432] border-[#E2E4E9] dark:border-[#2C2356] text-[#7043AC] dark:text-[#C5B8E8] shadow-sm"
                                >
                                    {isDark ? (
                                        <Moon className="w-4 h-4 text-[#C5B8E8]" aria-hidden="true" />
                                    ) : (
                                        <Sun className="w-4 h-4 text-[#7043AC]" aria-hidden="true" />
                                    )}
                                </button>
                            </div>
                        )}
                    </header>

                    <div className="w-full bg-white/95 dark:bg-[#121026] backdrop-blur-xl rounded-[22px] xl:rounded-[24px] p-4 sm:px-6 sm:py-4 xl:px-7 xl:py-5 border border-[#EBE3F7] dark:border-[#2C2356] shadow-[0_12px_40px_rgba(139,92,246,0.09),0_2px_10px_rgba(0,0,0,0.02)] dark:shadow-[0_20px_50px_-15px_rgba(0,0,0,0.8),0_0_35px_rgba(139,92,246,0.18)] box-border">
                        <h1 className="text-xl sm:text-2xl font-semibold mb-0.5 xl:mb-1 text-[#0B0B1A] dark:text-[#F8F4FF] tracking-[-0.02em]">Create account</h1>
                        <p className="text-xs sm:text-sm mb-2.5 xl:mb-3 text-[#6B7280] dark:text-[#C5B9D8]">Start validating your startup ideas for free.</p>

                        {error && (
                            <div className="flex items-center gap-2 bg-red-50 text-red-700 border border-red-200 dark:bg-red-500/10 dark:text-red-400 dark:border-red-500/20 text-xs rounded-xl px-4 py-2.5 mb-3">
                                <AlertCircle className="w-4 h-4 shrink-0" />
                                {error}
                            </div>
                        )}

                        <form onSubmit={handleSubmit} className="space-y-2.5 xl:space-y-3">
                            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 xl:gap-3">
                                <div>
                                    <label className="block text-xs sm:text-sm font-medium mb-1 text-[#111318] dark:text-[#E2DCF0]">Full Name</label>
                                    <div className="relative">
                                        <User className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-[#6B7280] dark:text-[#8D84AA]" />
                                        <input
                                            type="text"
                                            required
                                            placeholder="John Doe"
                                            value={form.name}
                                            onChange={(e) => setForm({ ...form, name: e.target.value })}
                                            className="w-full rounded-xl px-3 py-1.5 sm:py-2 pl-9 text-xs sm:text-sm outline-none transition-all bg-[#FAFAFB] dark:bg-[#181432] border border-[#E2E4E9] dark:border-[#2C2356] text-[#111318] dark:text-[#F8F4FF] placeholder:text-[#9CA3AF] dark:placeholder:text-[#7A7398] focus:border-[#6D5AE6] dark:focus:border-[#8B5CF6] focus:ring-1 focus:ring-[#6D5AE6] dark:focus:ring-[#8B5CF6]"
                                        />
                                    </div>
                                </div>

                                <div>
                                    <label className="block text-xs sm:text-sm font-medium mb-1 text-[#111318] dark:text-[#E2DCF0]">Email Address</label>
                                    <div className="relative">
                                        <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-[#6B7280] dark:text-[#8D84AA]" />
                                        <input
                                            type="email"
                                            required
                                            placeholder="you@email.com"
                                            value={form.email}
                                            onChange={(e) => setForm({ ...form, email: e.target.value })}
                                            className="w-full rounded-xl px-3 py-1.5 sm:py-2 pl-9 text-xs sm:text-sm outline-none transition-all bg-[#FAFAFB] dark:bg-[#181432] border border-[#E2E4E9] dark:border-[#2C2356] text-[#111318] dark:text-[#F8F4FF] placeholder:text-[#9CA3AF] dark:placeholder:text-[#7A7398] focus:border-[#6D5AE6] dark:focus:border-[#8B5CF6] focus:ring-1 focus:ring-[#6D5AE6] dark:focus:ring-[#8B5CF6]"
                                        />
                                    </div>
                                </div>
                            </div>

                            <div>
                                <label className="block text-xs sm:text-sm font-medium mb-1 text-[#111318] dark:text-[#E2DCF0]">Password</label>
                                <div className="relative">
                                    <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-[#6B7280] dark:text-[#8D84AA]" />
                                    <input
                                        type={showPassword ? "text" : "password"}
                                        required
                                        minLength={8}
                                        placeholder="Min. 8 characters"
                                        value={form.password}
                                        onChange={(e) => setForm({ ...form, password: e.target.value })}
                                        className="w-full rounded-xl px-3.5 py-1.5 sm:py-2 pl-9 pr-9 text-xs sm:text-sm outline-none transition-all bg-[#FAFAFB] dark:bg-[#181432] border border-[#E2E4E9] dark:border-[#2C2356] text-[#111318] dark:text-[#F8F4FF] placeholder:text-[#9CA3AF] dark:placeholder:text-[#7A7398] focus:border-[#6D5AE6] dark:focus:border-[#8B5CF6] focus:ring-1 focus:ring-[#6D5AE6] dark:focus:ring-[#8B5CF6]"
                                    />
                                    <button
                                        type="button"
                                        onClick={() => setShowPassword(!showPassword)}
                                        className="absolute right-3.5 top-1/2 -translate-y-1/2 text-[#6B7280] hover:text-[#111318] dark:text-[#8D84AA] dark:hover:text-[#F8F4FF] transition-colors"
                                    >
                                        {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                                    </button>
                                </div>
                                {form.password.length > 0 && (
                                    <div className="mt-1.5 flex gap-1 h-1 w-full px-1">
                                        <div className={`flex-1 rounded-full transition-colors duration-300 ${strength >= 1 ? (strength === 1 ? 'bg-red-500' : strength === 2 ? 'bg-amber-500' : 'bg-emerald-500') : 'bg-[#E2E4E9] dark:bg-[#2C2356]'}`} />
                                        <div className={`flex-1 rounded-full transition-colors duration-300 ${strength >= 2 ? (strength === 2 ? 'bg-amber-500' : 'bg-emerald-500') : 'bg-[#E2E4E9] dark:bg-[#2C2356]'}`} />
                                        <div className={`flex-1 rounded-full transition-colors duration-300 ${strength >= 3 ? 'bg-emerald-500' : 'bg-[#E2E4E9] dark:bg-[#2C2356]'}`} />
                                    </div>
                                )}
                            </div>

                            <div>
                                <label className="block text-xs sm:text-sm font-medium mb-1 text-[#111318] dark:text-[#E2DCF0]">Confirm Password</label>
                                <div className="relative">
                                    <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-[#6B7280] dark:text-[#8D84AA]" />
                                    <input
                                        type={showConfirmPassword ? "text" : "password"}
                                        required
                                        placeholder="Confirm password"
                                        value={form.confirmPassword}
                                        onChange={(e) => setForm({ ...form, confirmPassword: e.target.value })}
                                        className="w-full rounded-xl px-3.5 py-1.5 sm:py-2 pl-9 pr-9 text-xs sm:text-sm outline-none transition-all bg-[#FAFAFB] dark:bg-[#181432] border border-[#E2E4E9] dark:border-[#2C2356] text-[#111318] dark:text-[#F8F4FF] placeholder:text-[#9CA3AF] dark:placeholder:text-[#7A7398] focus:border-[#6D5AE6] dark:focus:border-[#8B5CF6] focus:ring-1 focus:ring-[#6D5AE6] dark:focus:ring-[#8B5CF6]"
                                    />
                                    <button
                                        type="button"
                                        onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                                        className="absolute right-3.5 top-1/2 -translate-y-1/2 text-[#6B7280] hover:text-[#111318] dark:text-[#8D84AA] dark:hover:text-[#F8F4FF] transition-colors"
                                    >
                                        {showConfirmPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                                    </button>
                                </div>
                            </div>

                            <label className="flex items-start gap-2.5 mt-2 xl:mt-2.5 cursor-pointer group">
                                <input
                                    type="checkbox"
                                    checked={acceptedTerms}
                                    onChange={(e) => setAcceptedTerms(e.target.checked)}
                                    className="mt-0.5 rounded border border-[#E2E4E9] dark:border-[#2C2356] dark:bg-[#181432] transition-colors accent-[#6D5AE6] dark:accent-[#8B5CF6] shrink-0"
                                />
                                <p className="text-xs leading-relaxed text-[#6B7280] dark:text-[#A098BD]">
                                    I agree to the{" "}
                                    <Link href="/terms" target="_blank" className="underline underline-offset-2 text-[#111318] dark:text-[#C5B9D8] hover:text-[#6D5AE6] dark:hover:text-[#B77AFF] transition-colors">
                                        Terms of Service
                                    </Link>{" "}
                                    and{" "}
                                    <Link href="/privacy" target="_blank" className="underline underline-offset-2 text-[#111318] dark:text-[#C5B9D8] hover:text-[#6D5AE6] dark:hover:text-[#B77AFF] transition-colors">
                                        Privacy Policy
                                    </Link>.
                                </p>
                            </label>

                            <button
                                type="submit"
                                disabled={loading}
                                className="w-full mt-1.5 xl:mt-2 text-white font-semibold py-2 rounded-xl transition-all duration-200 active:scale-[0.98] disabled:opacity-60 text-xs sm:text-sm flex justify-center items-center h-[38px] xl:h-[40px] bg-[#6D5AE6] hover:bg-[#7C5CFF] shadow-[0_4px_14px_rgba(109,90,230,0.39)] dark:bg-gradient-to-r dark:from-[#7C3AED] dark:via-[#9333EA] dark:to-[#D946EF] dark:hover:opacity-95 dark:shadow-[0_4px_20px_rgba(124,58,237,0.45)] dark:hover:shadow-[0_4px_25px_rgba(217,70,239,0.5)] focus:outline-none dark:focus:ring-2 dark:focus:ring-[#B77AFF]/60 dark:focus:shadow-[0_0_25px_rgba(139,92,246,0.6)]"
                            >
                                {loading ? (
                                    <span className="w-4 h-4 border-2 border-t-transparent border-white rounded-full animate-spin" />
                                ) : "Create account"}
                            </button>
                        </form>

                        {/* Divider */}
                        <div className="flex items-center gap-3 my-2 sm:my-2.5 xl:my-3.5 opacity-60">
                            <div className="flex-1 h-px bg-[#E2E4E9] dark:bg-[#2C2356]" />
                            <span className="text-[11px] sm:text-xs font-medium text-[#6B7280] dark:text-[#8D84AA]">or continue with</span>
                            <div className="flex-1 h-px bg-[#E2E4E9] dark:bg-[#2C2356]" />
                        </div>

                        {/* Google Button */}
                        <button
                            onClick={handleGoogleLogin}
                            disabled={googleLoading}
                            className="w-full flex items-center justify-center gap-2.5 py-2 rounded-xl transition-all hover:bg-[#F4F5F7] dark:hover:bg-[#1F1A3F] active:scale-[0.98] text-xs sm:text-sm font-medium border border-[#E2E4E9] dark:border-[#2C2356] bg-white dark:bg-[#181432] text-[#111318] dark:text-[#F8F4FF] h-[38px] xl:h-[40px]"
                        >
                            {googleLoading ? (
                                <span className="w-4 h-4 border-2 border-t-transparent border-[#111318] dark:border-[#F2F3F5] rounded-full animate-spin" />
                            ) : (
                                <svg className="w-4 h-4" viewBox="0 0 24 24">
                                    <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" />
                                    <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" />
                                    <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l3.66-2.84z" />
                                    <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" />
                                </svg>
                            )}
                            Sign up with Google
                        </button>
                    </div>

                    <p className="mt-2.5 sm:mt-3 xl:mt-4 text-center text-xs sm:text-sm text-[#6B7280] dark:text-[#A098BD]">
                        Already have an account?{" "}
                        <Link href="/auth/login" className="font-semibold text-[#6D5AE6] hover:text-[#7C5CFF] dark:text-[#B77AFF] dark:hover:text-[#D946EF] transition-colors">
                            Log in
                        </Link>
                    </p>
                </motion.div>
            </div>
        </div>
    );
}
