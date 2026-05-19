"use client";

import { cn } from "@/lib/utils";
import { motion } from "framer-motion";
import { StatusDot } from "@/components/ui/status-dot";
import {
  LayoutDashboard,
  TrendingUp,
  DollarSign,
  Users,
  ShoppingCart,
  BarChart3,
  PieChart,
  Settings,
  Bell,
  HelpCircle,
  LogOut,
  Zap,
  ChevronDown,
} from "lucide-react";

interface NavItem {
  label: string;
  icon: React.ReactNode;
  active?: boolean;
  badge?: string;
}

const mainNavItems: NavItem[] = [
  { label: "Overview", icon: <LayoutDashboard size={18} />, active: true },
  { label: "Revenue", icon: <DollarSign size={18} /> },
  { label: "Analytics", icon: <BarChart3 size={18} />, badge: "3" },
  { label: "Sales", icon: <ShoppingCart size={18} /> },
  { label: "Customers", icon: <Users size={18} /> },
  { label: "Forecasting", icon: <TrendingUp size={18} /> },
  { label: "Reports", icon: <PieChart size={18} /> },
];

const bottomNavItems: NavItem[] = [
  { label: "Notifications", icon: <Bell size={18} />, badge: "5" },
  { label: "Settings", icon: <Settings size={18} /> },
  { label: "Help Center", icon: <HelpCircle size={18} /> },
];

export function Sidebar() {
  return (
    <motion.aside
      initial={{ x: -20, opacity: 0 }}
      animate={{ x: 0, opacity: 1 }}
      transition={{ duration: 0.4, ease: [0.25, 0.46, 0.45, 0.94] }}
      className="fixed left-0 top-0 bottom-0 w-[260px] z-50 flex flex-col border-r border-white/[0.06] bg-surface-50/90 backdrop-blur-2xl"
    >
      {/* Logo */}
      <div className="flex items-center gap-3 px-5 h-16 border-b border-white/[0.04]">
        <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-brand-500 to-violet-500 flex items-center justify-center shadow-glow">
          <Zap size={16} className="text-white" />
        </div>
        <div>
          <h1 className="text-sm font-bold text-white tracking-tight">Apex Finance</h1>
          <p className="text-[10px] text-white/30">Enterprise Dashboard</p>
        </div>
      </div>

      {/* Main Navigation */}
      <div className="flex-1 overflow-y-auto py-4 px-3">
        <div className="mb-2 px-3">
          <span className="text-[10px] font-semibold uppercase tracking-widest text-white/20">
            Main Menu
          </span>
        </div>
        <nav className="space-y-1">
          {mainNavItems.map((item, index) => (
            <motion.button
              key={item.label}
              initial={{ opacity: 0, x: -12 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ duration: 0.3, delay: 0.04 * index }}
              className={cn(
                "w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-200",
                item.active
                  ? "text-white bg-brand-500/10 border border-brand-500/20 shadow-[0_0_20px_rgba(99,102,241,0.06)]"
                  : "text-white/45 hover:text-white/75 hover:bg-white/[0.04] border border-transparent"
              )}
            >
              <span className={cn(item.active ? "text-brand-400" : "text-white/35")}>
                {item.icon}
              </span>
              <span className="flex-1 text-left">{item.label}</span>
              {item.badge && (
                <span
                  className={cn(
                    "px-1.5 py-0.5 rounded-md text-[10px] font-semibold",
                    item.active
                      ? "bg-brand-500/20 text-brand-300"
                      : "bg-white/[0.06] text-white/40"
                  )}
                >
                  {item.badge}
                </span>
              )}
            </motion.button>
          ))}
        </nav>

        {/* Insight Card */}
        <div className="mt-6 mx-1">
          <div className="relative overflow-hidden rounded-xl border border-white/[0.06] bg-gradient-to-br from-brand-500/10 to-violet-500/5 p-4">
            <div className="absolute top-0 right-0 w-20 h-20 bg-brand-500/10 rounded-full blur-2xl" />
            <div className="relative">
              <div className="flex items-center gap-2 mb-2">
                <TrendingUp size={14} className="text-emerald-400" />
                <span className="text-[10px] font-semibold text-emerald-400 uppercase tracking-wider">
                  Insight
                </span>
              </div>
              <p className="text-xs text-white/70 leading-relaxed">
                Revenue is up <span className="text-emerald-400 font-semibold">14.5%</span> this quarter.
                You&apos;re on track to exceed annual targets.
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Bottom Navigation */}
      <div className="border-t border-white/[0.04] py-3 px-3">
        <nav className="space-y-1">
          {bottomNavItems.map((item) => (
            <button
              key={item.label}
              className="w-full flex items-center gap-3 px-3 py-2 rounded-xl text-sm font-medium text-white/40 hover:text-white/70 hover:bg-white/[0.03] transition-all duration-200 border border-transparent"
            >
              <span>{item.icon}</span>
              <span className="flex-1 text-left">{item.label}</span>
              {item.badge && (
                <span className="px-1.5 py-0.5 rounded-md text-[10px] font-semibold bg-rose-500/15 text-rose-400">
                  {item.badge}
                </span>
              )}
            </button>
          ))}
        </nav>
      </div>

      {/* User Profile */}
      <div className="border-t border-white/[0.04] p-3">
        <button className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl hover:bg-white/[0.03] transition-colors group">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-emerald-400 to-cyan-500 flex items-center justify-center text-xs font-bold text-white">
            SC
          </div>
          <div className="flex-1 text-left">
            <p className="text-xs font-medium text-white/80">Sachin C.</p>
            <div className="flex items-center gap-1.5">
              <StatusDot status="online" size="sm" pulse={false} />
              <p className="text-[10px] text-white/30">CFO</p>
            </div>
          </div>
          <ChevronDown size={14} className="text-white/20 group-hover:text-white/40 transition-colors" />
        </button>
      </div>
    </motion.aside>
  );
}
