"use client";

import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
} from "recharts";
import { forecastData } from "@/lib/data";
import { formatCurrency } from "@/lib/utils";
import { Card, CardHeader } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

const CustomTooltip = ({ active, payload, label }: any) => {
  if (!active || !payload) return null;
  const data = payload[0]?.payload;
  if (!data) return null;

  return (
    <div className="glass-card p-3 !rounded-xl border border-white/10 min-w-[200px]">
      <p className="text-xs font-medium text-white/60 mb-2">{label}</p>
      {data.actual !== null && (
        <div className="flex items-center justify-between gap-4 py-0.5">
          <span className="text-xs text-white/70">Actual</span>
          <span className="text-xs font-semibold text-white">
            {formatCurrency(data.actual, { compact: true })}
          </span>
        </div>
      )}
      <div className="flex items-center justify-between gap-4 py-0.5">
        <span className="text-xs text-violet-300">Forecast</span>
        <span className="text-xs font-semibold text-violet-300">
          {formatCurrency(data.forecast, { compact: true })}
        </span>
      </div>
      <div className="flex items-center justify-between gap-4 py-0.5 mt-1 pt-1 border-t border-white/5">
        <span className="text-[10px] text-white/40">Confidence Band</span>
        <span className="text-[10px] text-white/40">
          {formatCurrency(data.lowerBound, { compact: true })} -{" "}
          {formatCurrency(data.upperBound, { compact: true })}
        </span>
      </div>
    </div>
  );
};

export function ForecastChart() {
  return (
    <Card className="col-span-full lg:col-span-6" delay={0.2}>
      <CardHeader
        title="Revenue Forecast"
        subtitle="ML-powered prediction with 90% confidence interval"
        action={
          <Badge variant="info" dot>
            AI Forecast
          </Badge>
        }
      />
      <div className="h-[280px] -mx-2">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={forecastData} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
            <defs>
              <linearGradient id="forecastBand" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#8b5cf6" stopOpacity={0.12} />
                <stop offset="100%" stopColor="#8b5cf6" stopOpacity={0} />
              </linearGradient>
              <linearGradient id="actualGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#6366f1" stopOpacity={0.3} />
                <stop offset="100%" stopColor="#6366f1" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid
              strokeDasharray="3 3"
              stroke="rgba(255,255,255,0.04)"
              vertical={false}
            />
            <XAxis
              dataKey="month"
              axisLine={false}
              tickLine={false}
              tick={{ fill: "rgba(255,255,255,0.35)", fontSize: 10 }}
            />
            <YAxis
              axisLine={false}
              tickLine={false}
              tick={{ fill: "rgba(255,255,255,0.35)", fontSize: 10 }}
              tickFormatter={(v) => formatCurrency(v, { compact: true })}
            />
            <Tooltip content={<CustomTooltip />} />
            <Area
              type="monotone"
              dataKey="upperBound"
              stroke="none"
              fill="url(#forecastBand)"
              name="Upper"
            />
            <Area
              type="monotone"
              dataKey="lowerBound"
              stroke="none"
              fill="transparent"
              name="Lower"
            />
            <Area
              type="monotone"
              dataKey="forecast"
              stroke="#8b5cf6"
              strokeWidth={2}
              strokeDasharray="6 3"
              fill="none"
              name="Forecast"
            />
            <Area
              type="monotone"
              dataKey="actual"
              stroke="#6366f1"
              strokeWidth={2.5}
              fill="url(#actualGradient)"
              name="Actual"
              connectNulls={false}
            />
            <ReferenceLine
              x="Dec"
              stroke="rgba(255,255,255,0.15)"
              strokeDasharray="3 3"
              label={{
                value: "Today",
                position: "top",
                fill: "rgba(255,255,255,0.4)",
                fontSize: 10,
              }}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}
