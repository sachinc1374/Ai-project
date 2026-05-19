"use client";

import { cn } from "@/lib/utils";

interface StatusDotProps {
  status: "online" | "warning" | "error" | "idle";
  size?: "sm" | "md" | "lg";
  pulse?: boolean;
  className?: string;
}

const statusColors = {
  online: "bg-emerald-400",
  warning: "bg-amber-400",
  error: "bg-rose-400",
  idle: "bg-white/30",
};

const statusGlow = {
  online: "shadow-[0_0_8px_rgba(52,211,153,0.6)]",
  warning: "shadow-[0_0_8px_rgba(251,191,36,0.6)]",
  error: "shadow-[0_0_8px_rgba(251,113,133,0.6)]",
  idle: "",
};

const sizeClasses = {
  sm: "w-1.5 h-1.5",
  md: "w-2 h-2",
  lg: "w-2.5 h-2.5",
};

export function StatusDot({
  status,
  size = "md",
  pulse = true,
  className,
}: StatusDotProps) {
  return (
    <span className={cn("relative inline-flex", className)}>
      <span
        className={cn(
          "rounded-full",
          sizeClasses[size],
          statusColors[status],
          statusGlow[status]
        )}
      />
      {pulse && status !== "idle" && (
        <span
          className={cn(
            "absolute inset-0 rounded-full animate-ping opacity-40",
            statusColors[status]
          )}
        />
      )}
    </span>
  );
}
