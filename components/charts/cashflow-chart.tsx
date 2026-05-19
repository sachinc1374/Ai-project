"use client";

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Line,
  ComposedChart,
} from "recharts";
import { cashFlowData } from "@/lib/data";
import { formatCurrency } from "@/lib/utils";
import { Card, CardHeader } from "@/components/ui/card";

const CustomTooltip = ({ active, payload, label }: any) => {
  if (!active || !payload) return null;
  return (
    <div className="glass-card p-3 !rounded-xl border border-white/10 min-w-[180px]">
      <p className="text-xs font-medium text-white/60 mb-2">{label}</p>
      {payload.map((entry: any, index: number) => (
        <div key={index} className="flex items-center justify-between gap-4 py-0.5">
          <div className="flex items-center gap-2">
            <div
              className="w-2 h-2 rounded-full"
              style={{ backgroundColor: entry.color }}
            />
            <span className="text-xs text-white/70">{entry.name}</span>
          </div>
          <span className="text-xs font-semibold text-white">
            {formatCurrency(entry.value, { compact: true })}
          </span>
        </div>
      ))}
    </div>
  );
};

export function CashFlowChart() {
  return (
    <Card className="col-span-full lg:col-span-8" delay={0.3}>
      <CardHeader
        title="Cash Flow Analysis"
        subtitle="Monthly inflows, outflows & net position"
        action={
          <div className="flex items-center gap-3">
            <div className="flex items-center gap-1.5">
              <div className="w-2 h-2 rounded-full bg-emerald-400" />
              <span className="text-[11px] text-white/50">Inflow</span>
            </div>
            <div className="flex items-center gap-1.5">
              <div className="w-2 h-2 rounded-full bg-rose-400" />
              <span className="text-[11px] text-white/50">Outflow</span>
            </div>
            <div className="flex items-center gap-1.5">
              <div className="w-2 h-2 rounded-full bg-amber-400" />
              <span className="text-[11px] text-white/50">Net</span>
            </div>
          </div>
        }
      />
      <div className="h-[280px] -mx-2">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={cashFlowData} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
            <CartesianGrid
              strokeDasharray="3 3"
              stroke="rgba(255,255,255,0.04)"
              vertical={false}
            />
            <XAxis
              dataKey="month"
              axisLine={false}
              tickLine={false}
              tick={{ fill: "rgba(255,255,255,0.35)", fontSize: 11 }}
            />
            <YAxis
              axisLine={false}
              tickLine={false}
              tick={{ fill: "rgba(255,255,255,0.35)", fontSize: 11 }}
              tickFormatter={(v) => formatCurrency(v, { compact: true })}
            />
            <Tooltip content={<CustomTooltip />} cursor={{ fill: "rgba(255,255,255,0.02)" }} />
            <Bar
              dataKey="inflow"
              fill="#34d399"
              fillOpacity={0.7}
              radius={[4, 4, 0, 0]}
              maxBarSize={20}
              name="Inflow"
            />
            <Bar
              dataKey="outflow"
              fill="#fb7185"
              fillOpacity={0.7}
              radius={[4, 4, 0, 0]}
              maxBarSize={20}
              name="Outflow"
            />
            <Line
              type="monotone"
              dataKey="net"
              stroke="#fbbf24"
              strokeWidth={2.5}
              dot={false}
              name="Net"
            />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}
