"use client";

import { motion } from "framer-motion";
import { getTimeGreeting } from "@/lib/utils";
import { Search, Bell, Calendar, ChevronDown } from "lucide-react";
import { StatusDot } from "@/components/ui/status-dot";

export function Header() {
  return (
    <motion.header
      initial={{ opacity: 0, y: -10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, delay: 0.1 }}
      className="sticky top-0 z-40 h-16 flex items-center justify-between px-8 border-b border-white/[0.04] bg-surface/80 backdrop-blur-xl"
    >
      {/* Left: Greeting */}
      <div>
        <h2 className="text-lg font-semibold text-white tracking-tight">
          {getTimeGreeting()}, Sachin
        </h2>
        <p className="text-xs text-white/35 mt-0.5">
          Here&apos;s your financial overview for today
        </p>
      </div>

      {/* Right: Actions */}
      <div className="flex items-center gap-3">
        {/* Search */}
        <button className="flex items-center gap-2 px-3 py-2 rounded-xl bg-white/[0.03] border border-white/[0.06] hover:border-white/[0.12] transition-colors group">
          <Search size={14} className="text-white/30 group-hover:text-white/50" />
          <span className="text-xs text-white/25 group-hover:text-white/40 hidden sm:block">
            Search...
          </span>
          <kbd className="hidden sm:inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded bg-white/[0.04] border border-white/[0.06] text-[10px] text-white/20 ml-4">
            ⌘K
          </kbd>
        </button>

        {/* Date Selector */}
        <button className="flex items-center gap-2 px-3 py-2 rounded-xl bg-white/[0.03] border border-white/[0.06] hover:border-white/[0.12] transition-colors">
          <Calendar size={14} className="text-white/40" />
          <span className="text-xs text-white/50">Last 30 days</span>
          <ChevronDown size={12} className="text-white/25" />
        </button>

        {/* Notifications */}
        <button className="relative p-2.5 rounded-xl bg-white/[0.03] border border-white/[0.06] hover:border-white/[0.12] transition-colors">
          <Bell size={16} className="text-white/40" />
          <span className="absolute top-1.5 right-1.5">
            <StatusDot status="error" size="sm" />
          </span>
        </button>

        {/* Live Indicator */}
        <div className="flex items-center gap-2 px-3 py-2 rounded-xl bg-emerald-500/5 border border-emerald-500/15">
          <StatusDot status="online" size="sm" />
          <span className="text-[11px] font-medium text-emerald-400">Live</span>
        </div>
      </div>
    </motion.header>
  );
}
