"use client";

import { cn } from "@/lib/utils";

type BadgeVariant = "success" | "danger" | "warning" | "info" | "neutral";

interface BadgeProps {
  children: React.ReactNode;
  variant?: BadgeVariant;
  dot?: boolean;
  className?: string;
}

const variantClasses: Record<BadgeVariant, string> = {
  success: "bg-emerald-500/10 text-emerald-400 border-emerald-500/20",
  danger: "bg-rose-500/10 text-rose-400 border-rose-500/20",
  warning: "bg-amber-500/10 text-amber-400 border-amber-500/20",
  info: "bg-brand-500/10 text-brand-400 border-brand-500/20",
  neutral: "bg-white/5 text-white/60 border-white/10",
};

const dotColors: Record<BadgeVariant, string> = {
  success: "bg-emerald-400",
  danger: "bg-rose-400",
  warning: "bg-amber-400",
  info: "bg-brand-400",
  neutral: "bg-white/40",
};

export function Badge({ children, variant = "neutral", dot = false, className }: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-medium border",
        variantClasses[variant],
        className
      )}
    >
      {dot && (
        <span
          className={cn("w-1.5 h-1.5 rounded-full", dotColors[variant])}
          style={{ boxShadow: `0 0 6px currentColor` }}
        />
      )}
      {children}
    </span>
  );
}
