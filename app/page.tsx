"use client";

import { Sidebar } from "@/components/layout/sidebar";
import { Header } from "@/components/layout/header";
import { KPIGrid } from "@/components/dashboard/kpi-grid";
import { RevenueChart } from "@/components/charts/revenue-chart";
import { CategoryDonut } from "@/components/charts/category-donut";
import { SalesChannelChart } from "@/components/charts/sales-channel-chart";
import { ForecastChart } from "@/components/charts/forecast-chart";
import { CashFlowChart } from "@/components/charts/cashflow-chart";
import { FunnelChart } from "@/components/charts/funnel-chart";
import { RegionChart } from "@/components/charts/region-chart";
import { TransactionsTable } from "@/components/charts/transactions-table";
import { TopProducts } from "@/components/dashboard/top-products";
import { TeamPerformance } from "@/components/dashboard/team-performance";
import { motion } from "framer-motion";
import { monthlyTargets } from "@/lib/data";
import { Card, CardHeader } from "@/components/ui/card";
import { ProgressBar } from "@/components/ui/progress-bar";
import { Target, TrendingUp, Users, Star } from "lucide-react";

function TargetsCard() {
  const targets = [
    {
      label: "Revenue Target",
      icon: <TrendingUp size={14} />,
      ...monthlyTargets.revenue,
      color: "#6366f1",
      format: (v: number) => `$${(v / 1000).toFixed(0)}K`,
    },
    {
      label: "New Customers",
      icon: <Users size={14} />,
      ...monthlyTargets.newCustomers,
      color: "#10b981",
      format: (v: number) => v.toString(),
    },
    {
      label: "Retention Rate",
      icon: <Target size={14} />,
      ...monthlyTargets.retention,
      color: "#8b5cf6",
      format: (v: number) => `${v}%`,
    },
    {
      label: "NPS Score",
      icon: <Star size={14} />,
      ...monthlyTargets.nps,
      color: "#f59e0b",
      format: (v: number) => v.toString(),
    },
  ];

  return (
    <Card className="col-span-full lg:col-span-4" delay={0.6}>
      <CardHeader
        title="Monthly Targets"
        subtitle="December 2025 performance goals"
      />
      <div className="space-y-4">
        {targets.map((t, i) => (
          <motion.div
            key={t.label}
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3, delay: 0.08 * i }}
          >
            <div className="flex items-center justify-between mb-1.5">
              <div className="flex items-center gap-2">
                <span style={{ color: t.color }}>{t.icon}</span>
                <span className="text-xs text-white/60 font-medium">{t.label}</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-xs font-semibold text-white">
                  {t.format(t.actual)}
                </span>
                <span className="text-[10px] text-white/25">/</span>
                <span className="text-[10px] text-white/30">{t.format(t.target)}</span>
              </div>
            </div>
            <ProgressBar value={t.progress} max={120} color={t.color} size="md" />
            <div className="flex justify-end mt-1">
              <span
                className="text-[10px] font-semibold"
                style={{ color: t.progress >= 100 ? "#10b981" : t.color }}
              >
                {t.progress.toFixed(1)}% achieved
              </span>
            </div>
          </motion.div>
        ))}
      </div>
    </Card>
  );
}

export default function DashboardPage() {
  return (
    <div className="flex min-h-screen">
      {/* Sidebar */}
      <Sidebar />

      {/* Main Content */}
      <main className="flex-1 ml-[260px]">
        {/* Header */}
        <Header />

        {/* Dashboard Content */}
        <div className="p-8 space-y-6">
          {/* KPI Row */}
          <section>
            <KPIGrid />
          </section>

          {/* Row 2: Revenue Chart + Donut */}
          <section className="grid grid-cols-12 gap-4">
            <RevenueChart />
            <CategoryDonut />
          </section>

          {/* Row 3: Forecast + Sales Channel */}
          <section className="grid grid-cols-12 gap-4">
            <ForecastChart />
            <SalesChannelChart />
          </section>

          {/* Row 4: Transactions + Targets + Region */}
          <section className="grid grid-cols-12 gap-4">
            <TransactionsTable />
            <TargetsCard />
          </section>

          {/* Row 5: Cash Flow + Funnel */}
          <section className="grid grid-cols-12 gap-4">
            <CashFlowChart />
            <FunnelChart />
          </section>

          {/* Row 6: Top Products + Team + Region */}
          <section className="grid grid-cols-12 gap-4">
            <TopProducts />
            <TeamPerformance />
            <RegionChart />
          </section>

          {/* Footer */}
          <footer className="pt-4 pb-2 border-t border-white/[0.04]">
            <div className="flex items-center justify-between">
              <p className="text-[11px] text-white/20">
                Apex Finance Dashboard v1.0 — Real-time analytics engine
              </p>
              <p className="text-[11px] text-white/20">
                Last updated: {new Date().toLocaleString()}
              </p>
            </div>
          </footer>
        </div>
      </main>
    </div>
  );
}
