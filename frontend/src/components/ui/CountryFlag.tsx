"use client";
import React from "react";
import { Globe } from "lucide-react";

interface CountryFlagProps {
    country: string;
    className?: string;
}

export function CountryFlag({ country, className = "" }: CountryFlagProps) {
    const norm = (country || "").toLowerCase().trim();
    const baseClass = `w-5 h-3.5 rounded-[2px] shadow-xs shrink-0 border border-black/15 dark:border-white/20 overflow-hidden inline-block align-middle ${className}`;

    // India
    if (norm === "india" || norm === "in" || norm === "ind") {
        return (
            <svg viewBox="0 0 20 14" className={baseClass} fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="India Flag">
                <rect width="20" height="4.67" fill="#FF9933" />
                <rect y="4.67" width="20" height="4.66" fill="#FFFFFF" />
                <rect y="9.33" width="20" height="4.67" fill="#128807" />
                <circle cx="10" cy="7" r="1.9" stroke="#000080" strokeWidth="0.4" fill="none" />
                <circle cx="10" cy="7" r="0.5" fill="#000080" />
                <line x1="10" y1="5.1" x2="10" y2="8.9" stroke="#000080" strokeWidth="0.25" />
                <line x1="8.1" y1="7" x2="11.9" y2="7" stroke="#000080" strokeWidth="0.25" />
                <line x1="8.66" y1="5.66" x2="11.34" y2="8.34" stroke="#000080" strokeWidth="0.25" />
                <line x1="8.66" y1="8.34" x2="11.34" y2="5.66" stroke="#000080" strokeWidth="0.25" />
            </svg>
        );
    }

    // United States
    if (norm === "united states" || norm === "united states of america" || norm === "us" || norm === "usa" || norm === "u.s.") {
        return (
            <svg viewBox="0 0 20 14" className={baseClass} fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="United States Flag">
                <rect width="20" height="14" fill="#B22234" />
                <rect y="1.08" width="20" height="1.08" fill="#FFFFFF" />
                <rect y="3.23" width="20" height="1.08" fill="#FFFFFF" />
                <rect y="5.38" width="20" height="1.08" fill="#FFFFFF" />
                <rect y="7.54" width="20" height="1.08" fill="#FFFFFF" />
                <rect y="9.69" width="20" height="1.08" fill="#FFFFFF" />
                <rect y="11.85" width="20" height="1.08" fill="#FFFFFF" />
                <rect width="8" height="7.54" fill="#3C3B6E" />
                <circle cx="1.6" cy="1.3" r="0.4" fill="#FFFFFF" />
                <circle cx="4.0" cy="1.3" r="0.4" fill="#FFFFFF" />
                <circle cx="6.4" cy="1.3" r="0.4" fill="#FFFFFF" />
                <circle cx="2.8" cy="2.5" r="0.4" fill="#FFFFFF" />
                <circle cx="5.2" cy="2.5" r="0.4" fill="#FFFFFF" />
                <circle cx="1.6" cy="3.8" r="0.4" fill="#FFFFFF" />
                <circle cx="4.0" cy="3.8" r="0.4" fill="#FFFFFF" />
                <circle cx="6.4" cy="3.8" r="0.4" fill="#FFFFFF" />
                <circle cx="2.8" cy="5.0" r="0.4" fill="#FFFFFF" />
                <circle cx="5.2" cy="5.0" r="0.4" fill="#FFFFFF" />
                <circle cx="1.6" cy="6.3" r="0.4" fill="#FFFFFF" />
                <circle cx="4.0" cy="6.3" r="0.4" fill="#FFFFFF" />
                <circle cx="6.4" cy="6.3" r="0.4" fill="#FFFFFF" />
            </svg>
        );
    }

    // United Kingdom
    if (norm === "united kingdom" || norm === "uk" || norm === "gb" || norm === "gbr" || norm === "great britain") {
        return (
            <svg viewBox="0 0 20 14" className={baseClass} fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="United Kingdom Flag">
                <rect width="20" height="14" fill="#012169" />
                <path d="M0 0 L20 14 M20 0 L0 14" stroke="#FFFFFF" strokeWidth="3" />
                <path d="M0 0 L20 14 M20 0 L0 14" stroke="#C8102E" strokeWidth="1.2" />
                <rect x="8" width="4" height="14" fill="#FFFFFF" />
                <rect y="5" width="20" height="4" fill="#FFFFFF" />
                <rect x="8.8" width="2.4" height="14" fill="#C8102E" />
                <rect y="5.8" width="20" height="2.4" fill="#C8102E" />
            </svg>
        );
    }

    // Germany
    if (norm === "germany" || norm === "de" || norm === "deu" || norm === "deutschland") {
        return (
            <svg viewBox="0 0 20 14" className={baseClass} fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="Germany Flag">
                <rect width="20" height="4.67" fill="#000000" />
                <rect y="4.67" width="20" height="4.66" fill="#DD0000" />
                <rect y="9.33" width="20" height="4.67" fill="#FFCE00" />
            </svg>
        );
    }

    // Singapore
    if (norm === "singapore" || norm === "sg" || norm === "sgp") {
        return (
            <svg viewBox="0 0 20 14" className={baseClass} fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="Singapore Flag">
                <rect width="20" height="7" fill="#EE2536" />
                <rect y="7" width="20" height="7" fill="#FFFFFF" />
                <path d="M4 1.8 C2.5 1.8 1.5 2.8 1.5 4.2 C1.5 5.6 2.5 6.6 4 6.6 C3.2 6.6 2.5 5.8 2.5 4.2 C2.5 2.6 3.2 1.8 4 1.8 Z" fill="#FFFFFF" />
                <circle cx="4.8" cy="2.7" r="0.35" fill="#FFFFFF" />
                <circle cx="5.8" cy="3.5" r="0.35" fill="#FFFFFF" />
                <circle cx="5.4" cy="4.8" r="0.35" fill="#FFFFFF" />
                <circle cx="4.2" cy="4.8" r="0.35" fill="#FFFFFF" />
                <circle cx="3.8" cy="3.5" r="0.35" fill="#FFFFFF" />
            </svg>
        );
    }

    // Canada
    if (norm === "canada" || norm === "ca" || norm === "can") {
        return (
            <svg viewBox="0 0 20 14" className={baseClass} fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="Canada Flag">
                <rect width="5" height="14" fill="#D80621" />
                <rect x="5" width="10" height="14" fill="#FFFFFF" />
                <rect x="15" width="5" height="14" fill="#D80621" />
                <path d="M10 2.5 L10.8 5 L12.5 4.5 L11.8 6.2 L13.5 7 L12 8.2 L12.5 10 L10.5 9.2 L10.3 11.5 L9.7 11.5 L9.5 9.2 L7.5 10 L8 8.2 L6.5 7 L8.2 6.2 L7.5 4.5 L9.2 5 Z" fill="#D80621" />
            </svg>
        );
    }

    // Australia
    if (norm === "australia" || norm === "au" || norm === "aus") {
        return (
            <svg viewBox="0 0 20 14" className={baseClass} fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="Australia Flag">
                <rect width="20" height="14" fill="#00008B" />
                <g transform="scale(0.45)">
                    <rect width="20" height="14" fill="#012169" />
                    <path d="M0 0 L20 14 M20 0 L0 14" stroke="#FFFFFF" strokeWidth="3" />
                    <path d="M0 0 L20 14 M20 0 L0 14" stroke="#C8102E" strokeWidth="1.2" />
                    <rect x="8" width="4" height="14" fill="#FFFFFF" />
                    <rect y="5" width="20" height="4" fill="#FFFFFF" />
                    <rect x="8.8" width="2.4" height="14" fill="#C8102E" />
                    <rect y="5.8" width="20" height="2.4" fill="#C8102E" />
                </g>
                <path d="M4.5 9 L5 10.3 L6.3 10.3 L5.3 11 L5.7 12.2 L4.5 11.5 L3.3 12.2 L3.7 11 L2.7 10.3 L4 10.3 Z" fill="#FFFFFF" />
                <circle cx="15" cy="11.5" r="0.6" fill="#FFFFFF" />
                <circle cx="13" cy="7.5" r="0.6" fill="#FFFFFF" />
                <circle cx="15" cy="3" r="0.6" fill="#FFFFFF" />
                <circle cx="17.2" cy="6.2" r="0.6" fill="#FFFFFF" />
                <circle cx="15.8" cy="8.5" r="0.4" fill="#FFFFFF" />
            </svg>
        );
    }

    // United Arab Emirates (UAE)
    if (norm === "uae" || norm === "united arab emirates" || norm === "ae" || norm === "are") {
        return (
            <svg viewBox="0 0 20 14" className={baseClass} fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="United Arab Emirates Flag">
                <rect x="5" y="0" width="15" height="4.67" fill="#00732F" />
                <rect x="5" y="4.67" width="15" height="4.66" fill="#FFFFFF" />
                <rect x="5" y="9.33" width="15" height="4.67" fill="#000000" />
                <rect width="5" height="14" fill="#FF0000" />
            </svg>
        );
    }

    // Brazil
    if (norm === "brazil" || norm === "brasil" || norm === "br" || norm === "bra") {
        return (
            <svg viewBox="0 0 20 14" className={baseClass} fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="Brazil Flag">
                <rect width="20" height="14" fill="#009C3B" />
                <path d="M10 1.5 L18 7 L10 12.5 L2 7 Z" fill="#FFDF00" />
                <circle cx="10" cy="7" r="3.2" fill="#002776" />
                <path d="M7 6.8 C8.5 6.2 11.5 6.6 13 8.2 C12.8 8.4 12.2 8.3 11 7.6 C9.5 7.1 8 7.4 7 7.6 Z" fill="#FFFFFF" />
                <circle cx="9.5" cy="8.5" r="0.25" fill="#FFFFFF" />
                <circle cx="10.5" cy="9.2" r="0.25" fill="#FFFFFF" />
                <circle cx="10" cy="9.8" r="0.2" fill="#FFFFFF" />
            </svg>
        );
    }

    // Indonesia
    if (norm === "indonesia" || norm === "id" || norm === "idn") {
        return (
            <svg viewBox="0 0 20 14" className={baseClass} fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="Indonesia Flag">
                <rect width="20" height="7" fill="#CE1126" />
                <rect y="7" width="20" height="7" fill="#FFFFFF" />
            </svg>
        );
    }

    // France
    if (norm === "france" || norm === "fr" || norm === "fra") {
        return (
            <svg viewBox="0 0 20 14" className={baseClass} fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="France Flag">
                <rect width="6.67" height="14" fill="#002654" />
                <rect x="6.67" width="6.66" height="14" fill="#FFFFFF" />
                <rect x="13.33" width="6.67" height="14" fill="#CE1126" />
            </svg>
        );
    }

    // Japan
    if (norm === "japan" || norm === "jp" || norm === "jpn") {
        return (
            <svg viewBox="0 0 20 14" className={baseClass} fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="Japan Flag">
                <rect width="20" height="14" fill="#FFFFFF" />
                <circle cx="10" cy="7" r="4.2" fill="#BC002D" />
            </svg>
        );
    }

    // China
    if (norm === "china" || norm === "cn" || norm === "chn") {
        return (
            <svg viewBox="0 0 20 14" className={baseClass} fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="China Flag">
                <rect width="20" height="14" fill="#DE2910" />
                <path d="M3.5 1.5 L4 3 L5.5 3 L4.2 4 L4.7 5.5 L3.5 4.5 L2.3 5.5 L2.8 4 L1.5 3 L3 3 Z" fill="#FFDE00" />
                <circle cx="6.5" cy="2" r="0.35" fill="#FFDE00" />
                <circle cx="7.5" cy="3.2" r="0.35" fill="#FFDE00" />
                <circle cx="7.5" cy="4.8" r="0.35" fill="#FFDE00" />
                <circle cx="6.5" cy="6" r="0.35" fill="#FFDE00" />
            </svg>
        );
    }

    // Default / "Other" / Globe
    return (
        <span className={`inline-flex items-center justify-center w-5 h-3.5 shrink-0 ${className}`} aria-label="Global / Other">
            <Globe className="w-3.5 h-3.5 text-[#7650B8] dark:text-[#A78BFA]" />
        </span>
    );
}

