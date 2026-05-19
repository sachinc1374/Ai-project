"use client";

import { teamPerformance } from "@/lib/data";
import { formatCurrency, cn } from "@/lib/utils";
import { Card, CardHeader } from "@/components/ui/card";
import { ProgressBar } from "@/components/ui/progress-bar";
import { motion } from "framer-motion";
import { Trophy } from "lucide-react";

const avatarColors = [
  "from-brand-500 to-violet-500",
  "from-emerald-400 to-cyan-500",
  "from-rose-400 to-amber-400",
  "from-violet-400 to-brand-400",
  "from-cyan-400 to-emerald-400",
];

export function TeamPerformance() {
  return (
    <Card className="col-span-full lg:col-span-4" delay={0.55} padding="sm">
      <div className="px-4 pt-4">
        <CardHeader
          title="Team Performance"
          subtitle="Sales quota attainment"
          action={
            <div className="flex items-center gap-1.5 px-2 py-1 rounded-lg bg-amber-500/10 border border-amber-500/15">
              <Trophy size={11} className="text-amber-400" />
              <span className="text-[10px] font-semibold text-amber-400">
                Q4
              </span>
            </div>
          }
        />
      </div>
      <div className="space-y-1 pb-2">
        {teamPerformance.map((member, index) => (
          <motion.div
            key={member.name}
            initial={{ opacity: 0, x: -8 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.3, delay: 0.06 * index }}
            className="flex items-center gap-3 px-4 py-2.5 hover:bg-white/[0.02] transition-colors rounded-lg mx-1"
          >
            {/* Avatar */}
            <div
              className={cn(
                "w-8 h-8 rounded-lg bg-gradient-to-br flex items-center justify-center text-[10px] font-bold text-white shrink-0",
                avatarColors[index % avatarColors.length]
              )}
            >
              {member.name
                .split(" ")
                .map((n) => n[0])
                .join("")}
            </div>

            {/* Info */}
            <div className="flex-1 min-w-0">
              <div className="flex items-center justify-between gap-2">
                <div>
                  <p className="text-xs font-medium text-white/80 truncate">
                    {member.name}
                  </p>
                  <p className="text-[10px] text-white/30">{member.role}</p>
                </div>
                <div className="text-right shrink-0">
                  <p className="text-xs font-semibold text-white">
                    {formatCurrency(member.revenue, { compact: true })}
                  </p>
                  <p className="text-[10px] text-white/30">{member.deals} deals</p>
                </div>
              </div>
              <div className="mt-1.5 flex items-center gap-2">
                <ProgressBar
                  value={member.quota}
                  max={120}
                  color={member.quota >= 100 ? "#10b981" : member.quota >= 80 ? "#f59e0b" : "#f43f5e"}
                  size="sm"
                  className="flex-1"
                />
                <span
                  className={cn(
                    "text-[10px] font-semibold shrink-0",
                    member.quota >= 100
                      ? "text-emerald-400"
                      : member.quota >= 80
                      ? "text-amber-400"
                      : "text-rose-400"
                  )}
                >
                  {member.quota}%
                </span>
              </div>
            </div>
          </motion.div>
        ))}
      </div>
    </Card>
  );
}
