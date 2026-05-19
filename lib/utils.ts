import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatCurrency(
  value: number,
  options?: { compact?: boolean; currency?: string }
): string {
  const { compact = false, currency = "USD" } = options || {};

  if (compact) {
    if (value >= 1_000_000_000) {
      return `$${(value / 1_000_000_000).toFixed(1)}B`;
    }
    if (value >= 1_000_000) {
      return `$${(value / 1_000_000).toFixed(1)}M`;
    }
    if (value >= 1_000) {
      return `$${(value / 1_000).toFixed(1)}K`;
    }
  }

  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency,
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(value);
}

export function formatNumber(value: number, compact = false): string {
  if (compact) {
    if (value >= 1_000_000) return `${(value / 1_000_000).toFixed(1)}M`;
    if (value >= 1_000) return `${(value / 1_000).toFixed(1)}K`;
  }
  return new Intl.NumberFormat("en-US").format(value);
}

export function formatPercent(value: number): string {
  return `${value >= 0 ? "+" : ""}${value.toFixed(1)}%`;
}

export function getChangeColor(value: number): string {
  if (value > 0) return "text-emerald-400";
  if (value < 0) return "text-rose-400";
  return "text-white/50";
}

export function getChangeBackground(value: number): string {
  if (value > 0) return "bg-emerald-500/10 border-emerald-500/20";
  if (value < 0) return "bg-rose-500/10 border-rose-500/20";
  return "bg-white/5 border-white/10";
}

export function generateSparklineData(
  points: number = 12,
  min: number = 20,
  max: number = 100,
  trend: "up" | "down" | "flat" = "up"
): number[] {
  const data: number[] = [];
  let current = min + Math.random() * (max - min) * 0.3;

  for (let i = 0; i < points; i++) {
    const trendFactor = trend === "up" ? 0.6 : trend === "down" ? -0.6 : 0;
    const noise = (Math.random() - 0.5) * (max - min) * 0.3;
    const trendValue = ((max - min) / points) * trendFactor;
    current = Math.max(min, Math.min(max, current + trendValue + noise));
    data.push(Math.round(current));
  }

  return data;
}

export function getTimeGreeting(): string {
  const hour = new Date().getHours();
  if (hour < 12) return "Good morning";
  if (hour < 17) return "Good afternoon";
  return "Good evening";
}

export function randomBetween(min: number, max: number): number {
  return Math.floor(Math.random() * (max - min + 1)) + min;
}
