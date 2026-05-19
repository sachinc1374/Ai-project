"use client";

import { topProducts } from "@/lib/data";
import { formatCurrency, formatPercent, cn } from "@/lib/utils";
import { Card, CardHeader } from "@/components/ui/card";
import { ProgressBar } from "@/components/ui/progress-bar";
import { motion } from "framer-motion";
import { ArrowUpRight, Package } from "lucide-react";

export function TopProducts() {
  const maxRevenue = Math.max(...topProducts.map((p) => p.revenue));

  return (
    <Card className="col-span-full lg:col-span-4" delay={0.5} padding="sm">
      <div className="px-4 pt-4">
        <CardHeader
          title="Top Products"
          subtitle="Revenue leaders this quarter"
          action={
            <button className="text-[11px] text-brand-400 hover:text-brand-300 font-medium transition-colors">
              See All
            </button>
          }
        />
      </div>
      <div className="space-y-1">
        {topProducts.slice(0, 6).map((product, index) => (
          <motion.div
            key={product.id}
            initial={{ opacity: 0, x: -8 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.3, delay: 0.05 * index }}
            className="flex items-center gap-3 px-4 py-2.5 hover:bg-white/[0.02] transition-colors rounded-lg mx-1 group"
          >
            {/* Rank */}
            <span className="text-[10px] font-mono text-white/20 w-4 text-center">
              {String(index + 1).padStart(2, "0")}
            </span>

            {/* Icon */}
            <div className="w-8 h-8 rounded-lg bg-white/[0.04] border border-white/[0.06] flex items-center justify-center">
              <Package size={14} className="text-white/30" />
            </div>

            {/* Info */}
            <div className="flex-1 min-w-0">
              <div className="flex items-center justify-between gap-2">
                <p className="text-xs font-medium text-white/80 truncate">
                  {product.name}
                </p>
                <span className="text-xs font-semibold text-white shrink-0">
                  {formatCurrency(product.revenue, { compact: true })}
                </span>
              </div>
              <div className="flex items-center justify-between gap-2 mt-1">
                <span className="text-[10px] text-white/30">{product.category}</span>
                <span className="flex items-center gap-0.5 text-[10px] font-medium text-emerald-400">
                  <ArrowUpRight size={9} />
                  {product.growth}%
                </span>
              </div>
              <ProgressBar
                value={product.revenue}
                max={maxRevenue}
                color="#6366f1"
                size="sm"
                className="mt-1.5"
              />
            </div>
          </motion.div>
        ))}
      </div>
    </Card>
  );
}
