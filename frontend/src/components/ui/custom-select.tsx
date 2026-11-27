"use client";
import React from "react";
import * as Select from "@radix-ui/react-select";
import { ChevronDown, Check } from "lucide-react";

export type SelectOption = string | {
    value: string;
    label: string;
    icon?: React.ReactNode;
};

interface CustomSelectProps {
    value: string;
    onChange: (val: string) => void;
    options: SelectOption[];
    placeholder?: string;
    className?: string;
}

export function CustomSelect({ value, onChange, options, placeholder = "Select...", className = "" }: CustomSelectProps) {
    const formattedOptions = options.map(opt =>
        typeof opt === "string" ? { value: opt, label: opt, icon: undefined } : opt
    );

    const selectedOption = formattedOptions.find(opt => opt.value === value);
    const selectedLabel = selectedOption?.label || "";
    const selectedIcon = selectedOption?.icon;

    return (
        <Select.Root value={value} onValueChange={onChange}>
            <Select.Trigger
                className={`w-full rounded-xl px-4 py-2.5 text-sm outline-none transition-all flex items-center justify-between text-left ${className}`}
                style={{
                    backgroundColor: "var(--color-surface)",
                    border: "1px solid var(--color-border)",
                    color: "var(--color-text-primary)",
                }}
                onFocus={e => {
                    e.currentTarget.style.borderColor = "var(--color-accent)";
                    e.currentTarget.style.boxShadow = "0 0 0 3px color-mix(in srgb, var(--color-accent) 15%, transparent)";
                }}
                onBlur={e => {
                    e.currentTarget.style.borderColor = "var(--color-border)";
                    e.currentTarget.style.boxShadow = "none";
                }}
            >
                <Select.Value placeholder={placeholder}>
                    {selectedOption ? (
                        <span className="flex items-center gap-2.5 truncate min-w-0">
                            {selectedIcon && (
                                <span className="shrink-0 inline-flex items-center justify-center">
                                    {selectedIcon}
                                </span>
                            )}
                            <span className="truncate">{selectedLabel}</span>
                        </span>
                    ) : (
                        <span className="truncate text-muted-foreground/60">{placeholder}</span>
                    )}
                </Select.Value>
                <Select.Icon>
                    <ChevronDown className="w-4 h-4 shrink-0 transition-transform duration-200" style={{ color: "var(--color-text-secondary)" }} />
                </Select.Icon>
            </Select.Trigger>
            <Select.Portal>
                <Select.Content
                    position="popper"
                    sideOffset={6}
                    className="w-[var(--radix-select-trigger-width)] max-h-[300px] overflow-hidden rounded-2xl shadow-xl z-[100] backdrop-blur-md animate-in fade-in-80"
                    style={{
                        backgroundColor: "var(--color-surface)",
                        border: "1px solid var(--color-border)",
                        boxShadow: "0 10px 30px -5px rgba(57, 36, 84, 0.15)",
                    }}
                >
                    <Select.ScrollUpButton
                        className="flex items-center justify-center h-7 cursor-default"
                        style={{ color: "var(--color-text-secondary)", backgroundColor: "var(--color-surface)" }}
                    >
                        <ChevronDown className="w-4 h-4 rotate-180" />
                    </Select.ScrollUpButton>
                    <Select.Viewport className="p-1.5 space-y-0.5">
                        {formattedOptions.map((opt) => (
                            <Select.Item
                                key={opt.value}
                                value={opt.value}
                                className="relative flex items-center pl-8 pr-3 py-2.5 text-sm font-medium rounded-xl outline-none select-none cursor-pointer transition-colors data-[highlighted]:outline-none"
                                style={{ color: "var(--color-text-primary)" }}
                                onMouseEnter={e => {
                                    (e.currentTarget as HTMLElement).style.backgroundColor = "color-mix(in srgb, var(--color-accent) 12%, transparent)";
                                    (e.currentTarget as HTMLElement).style.color = "var(--color-accent)";
                                }}
                                onMouseLeave={e => {
                                    (e.currentTarget as HTMLElement).style.backgroundColor = "transparent";
        
                                    (e.currentTarget as HTMLElement).style.color = "var(--color-text-primary)";
                                }}
                            >
                                <div className="flex items-center gap-2.5 min-w-0">
                                    {opt.icon && (
                                        <span className="shrink-0 inline-flex items-center justify-center">
                                            {opt.icon}
                                        </span>
                                    )}
                                    <Select.ItemText>{opt.label}</Select.ItemText>
                                </div>
                                <Select.ItemIndicator className="absolute left-2.5 flex items-center justify-center">
                                    <Check className="w-4 h-4" style={{ color: "var(--color-accent)" }} />
                                </Select.ItemIndicator>
                            </Select.Item>
                        ))}
                    </Select.Viewport>
                    <Select.ScrollDownButton
                        className="flex items-center justify-center h-7 cursor-default"
                        style={{ color: "var(--color-text-secondary)", backgroundColor: "var(--color-surface)" }}
                    >
                        <ChevronDown className="w-4 h-4" />
                    </Select.ScrollDownButton>
                </Select.Content>
            </Select.Portal>
        </Select.Root>
    );
}
