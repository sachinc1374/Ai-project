"use client";

import { regionData } from "@/lib/data";
import { formatCurrency, formatPercent } from "@/lib/utils";
import { Card, CardHeader } from "@/components/ui/card";
import { ProgressBar } from "@/components/ui/progress-bar";
import { motion } from "framer-motion";

export function RegionChart() {
  const maxRevenue = Math.max(...regionData.map((r) => r.revenue));

  return (
    <Card className="col-span-full lg:col-span-4" delay={0.45}>
      <CardHeader
        title="Regional Performance"
        subtitle="Revenue breakdown by geography"
      />
      <div className="space-y-5 mt-1">
        {regionData.map((region, index) => (
          <motion.div
            key={region.region}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3, delay: 0.08 * index }}
          >
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-2.5">
                <div
                  className="w-2 h-2 rounded-full"
                  style={{ backgroundColor: region.color }}
                />
                <span className="text-xs font-medium text-white/80">
                  {region.region}
                </span>
              </div>
              <div className="flex items-center gap-3">
                <span className="text-xs font-semibold text-white">
                  {formatCurrency(region.revenue, { compact: true })}
                </span>
                <span className="text-[10px] font-medium text-emerald-400">
                  {formatPercent(region.growth)}
                </span>
              </div>
            </div>
            <ProgressBar
              value={region.revenue}
              max={maxRevenue}
              color={region.color}
              size="sm"
            />
          </motion.div>
        ))}
      </div>
      {/* Total */}
      <div className="mt-5 pt-4 border-t border-white/[0.06]">
        <div className="flex items-center justify-between">
          <span className="text-xs text-white/40">Global Total</span>
          <span className="text-sm font-bold text-white">
            {formatCurrency(
              regionData.reduce((s, r) => s + r.revenue, 0),
              { compact: true }
            )}
          </span>
        </div>
      </div>
    </Card>
  );
}
