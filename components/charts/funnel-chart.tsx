"use client";

import { funnelData } from "@/lib/data";
import { formatNumber } from "@/lib/utils";
import { Card, CardHeader } from "@/components/ui/card";
import { motion } from "framer-motion";

export function FunnelChart() {
  const maxValue = funnelData[0].value;

  return (
    <Card className="col-span-full lg:col-span-4" delay={0.35}>
      <CardHeader
        title="Sales Funnel"
        subtitle="Lead-to-close conversion pipeline"
      />
      <div className="space-y-3 mt-2">
        {funnelData.map((stage, index) => {
          const widthPercent = (stage.value / maxValue) * 100;
          return (
            <div key={stage.stage} className="group">
              <div className="flex items-center justify-between mb-1.5">
                <span className="text-xs text-white/70 font-medium">
                  {stage.stage}
                </span>
                <div className="flex items-center gap-2">
                  <span className="text-xs font-semibold text-white">
                    {formatNumber(stage.value, true)}
                  </span>
                  {index > 0 && (
                    <span className="text-[10px] text-white/30 font-mono">
                      {stage.conversion}%
                    </span>
                  )}
                </div>
              </div>
              <div className="relative h-7 w-full rounded-lg bg-white/[0.03] overflow-hidden">
                <motion.div
                  initial={{ width: 0 }}
                  animate={{ width: `${widthPercent}%` }}
                  transition={{
                    duration: 0.8,
                    delay: 0.1 * index,
                    ease: [0.25, 0.46, 0.45, 0.94],
                  }}
                  className="absolute inset-y-0 left-0 rounded-lg"
                  style={{
                    backgroundColor: stage.color,
                    opacity: 0.8,
                  }}
                />
                <motion.div
                  initial={{ width: 0 }}
                  animate={{ width: `${widthPercent}%` }}
                  transition={{
                    duration: 0.8,
                    delay: 0.1 * index,
                    ease: [0.25, 0.46, 0.45, 0.94],
                  }}
                  className="absolute inset-y-0 left-0 rounded-lg opacity-40"
                  style={{
                    background: `linear-gradient(90deg, ${stage.color}00, ${stage.color}40)`,
                  }}
                />
              </div>
            </div>
          );
        })}
      </div>
      {/* Overall conversion */}
      <div className="mt-5 pt-4 border-t border-white/[0.06]">
        <div className="flex items-center justify-between">
          <span className="text-xs text-white/50">Overall Conversion</span>
          <span className="text-sm font-bold text-emerald-400">
            {((funnelData[funnelData.length - 1].value / funnelData[0].value) * 100).toFixed(1)}%
          </span>
        </div>
      </div>
    </Card>
  );
}
