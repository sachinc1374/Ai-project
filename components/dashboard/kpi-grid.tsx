"use client";

import { motion } from "framer-motion";
import { kpiMetrics } from "@/lib/data";
import {
  formatCurrency,
  formatNumber,
  formatPercent,
  cn,
  getChangeColor,
} from "@/lib/utils";
import { Sparkline } from "@/components/ui/sparkline";
import {
  DollarSign,
  TrendingUp,
  ShoppingCart,
  Receipt,
  Users,
  Target,
  ArrowUpRight,
  ArrowDownRight,
} from "lucide-react";

const iconMap: Record<string, React.ReactNode> = {
  DollarSign: <DollarSign size={18} />,
  TrendingUp: <TrendingUp size={18} />,
  ShoppingCart: <ShoppingCart size={18} />,
  Receipt: <Receipt size={18} />,
  Users: <Users size={18} />,
  Target: <Target size={18} />,
};

const colorMap: Record<string, { bg: string; text: string; glow: string; sparkline: string }> = {
  brand: {
    bg: "bg-brand-500/10",
    text: "text-brand-400",
    glow: "shadow-[0_0_12px_rgba(99,102,241,0.15)]",
    sparkline: "#6366f1",
  },
  emerald: {
    bg: "bg-emerald-500/10",
    text: "text-emerald-400",
    glow: "shadow-[0_0_12px_rgba(16,185,129,0.15)]",
    sparkline: "#10b981",
  },
  violet: {
    bg: "bg-violet-500/10",
    text: "text-violet-400",
    glow: "shadow-[0_0_12px_rgba(139,92,246,0.15)]",
    sparkline: "#8b5cf6",
  },
  amber: {
    bg: "bg-amber-500/10",
    text: "text-amber-400",
    glow: "shadow-[0_0_12px_rgba(245,158,11,0.15)]",
    sparkline: "#f59e0b",
  },
  cyan: {
    bg: "bg-cyan-500/10",
    text: "text-cyan-400",
    glow: "shadow-[0_0_12px_rgba(6,182,212,0.15)]",
    sparkline: "#06b6d4",
  },
  rose: {
    bg: "bg-rose-500/10",
    text: "text-rose-400",
    glow: "shadow-[0_0_12px_rgba(244,63,94,0.15)]",
    sparkline: "#f43f5e",
  },
};

function formatValue(value: number, format: string): string {
  switch (format) {
    case "currency":
      return formatCurrency(value, { compact: true });
    case "number":
      return formatNumber(value, true);
    case "percent":
      return `${value}%`;
    default:
      return value.toString();
  }
}

export function KPIGrid() {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
      {kpiMetrics.map((metric, index) => {
        const colors = colorMap[metric.color];
        const isPositive = metric.change >= 0;

        return (
          <motion.div
            key={metric.id}
            initial={{ opacity: 0, y: 16, scale: 0.97 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            transition={{
              duration: 0.4,
              delay: 0.06 * index,
              ease: [0.25, 0.46, 0.45, 0.94],
            }}
            className="glass-card-hover p-4 group relative overflow-hidden"
          >
            {/* Ambient glow on hover */}
            <div
              className="absolute -top-8 -right-8 w-24 h-24 rounded-full blur-2xl opacity-0 group-hover:opacity-100 transition-opacity duration-500"
              style={{ backgroundColor: colors.sparkline + "15" }}
            />

            {/* Header: Icon + Change */}
            <div className="flex items-center justify-between mb-3 relative">
              <div
                className={cn(
                  "w-9 h-9 rounded-xl flex items-center justify-center",
                  colors.bg,
                  colors.text
                )}
              >
                {iconMap[metric.icon]}
              </div>
              <div
                className={cn(
                  "flex items-center gap-0.5 px-1.5 py-0.5 rounded-md text-[11px] font-semibold",
                  isPositive
                    ? "bg-emerald-500/10 text-emerald-400"
                    : "bg-rose-500/10 text-rose-400"
                )}
              >
                {isPositive ? (
                  <ArrowUpRight size={11} />
                ) : (
                  <ArrowDownRight size={11} />
                )}
                {Math.abs(metric.change).toFixed(1)}%
              </div>
            </div>

            {/* Value */}
            <div className="relative mb-1">
              <p className="text-xl font-bold text-white tracking-tight">
                {formatValue(metric.value, metric.format)}
              </p>
            </div>

            {/* Label */}
            <p className="text-[11px] text-white/40 font-medium mb-3">
              {metric.label}
            </p>

            {/* Sparkline */}
            <div className="mt-auto">
              <Sparkline
                data={metric.trend}
                color={colors.sparkline}
                width={120}
                height={28}
                strokeWidth={1.5}
              />
            </div>
          </motion.div>
        );
      })}
    </div>
  );
}
