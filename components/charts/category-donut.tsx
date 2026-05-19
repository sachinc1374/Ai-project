"use client";

import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip } from "recharts";
import { revenueByCategory } from "@/lib/data";
import { formatCurrency } from "@/lib/utils";
import { Card, CardHeader } from "@/components/ui/card";

const CustomTooltip = ({ active, payload }: any) => {
  if (!active || !payload?.[0]) return null;
  const data = payload[0].payload;
  return (
    <div className="glass-card p-3 !rounded-xl border border-white/10">
      <div className="flex items-center gap-2 mb-1">
        <div
          className="w-2.5 h-2.5 rounded-full"
          style={{ backgroundColor: data.color }}
        />
        <span className="text-xs font-medium text-white">{data.name}</span>
      </div>
      <p className="text-sm font-bold text-white">
        {formatCurrency(data.value, { compact: true })}
      </p>
    </div>
  );
};

export function CategoryDonut() {
  const total = revenueByCategory.reduce((sum, item) => sum + item.value, 0);

  return (
    <Card className="col-span-full lg:col-span-4" delay={0.15}>
      <CardHeader
        title="Revenue by Category"
        subtitle="Distribution across product lines"
      />
      <div className="h-[200px] relative">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={revenueByCategory}
              cx="50%"
              cy="50%"
              innerRadius={60}
              outerRadius={85}
              paddingAngle={3}
              dataKey="value"
              stroke="none"
            >
              {revenueByCategory.map((entry, index) => (
                <Cell key={index} fill={entry.color} />
              ))}
            </Pie>
            <Tooltip content={<CustomTooltip />} />
          </PieChart>
        </ResponsiveContainer>
        {/* Center label */}
        <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
          <div className="text-center">
            <p className="text-lg font-bold text-white">
              {formatCurrency(total, { compact: true })}
            </p>
            <p className="text-[10px] text-white/40">Total</p>
          </div>
        </div>
      </div>
      {/* Legend */}
      <div className="mt-4 space-y-2">
        {revenueByCategory.map((item) => (
          <div key={item.name} className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div
                className="w-2 h-2 rounded-full"
                style={{ backgroundColor: item.color }}
              />
              <span className="text-xs text-white/60">{item.name}</span>
            </div>
            <span className="text-xs font-medium text-white/80">
              {((item.value / total) * 100).toFixed(1)}%
            </span>
          </div>
        ))}
      </div>
    </Card>
  );
}
