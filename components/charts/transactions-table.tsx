"use client";

import { recentTransactions } from "@/lib/data";
import { formatCurrency } from "@/lib/utils";
import { Card, CardHeader } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { motion } from "framer-motion";

const statusVariant = {
  completed: "success" as const,
  pending: "warning" as const,
  failed: "danger" as const,
};

export function TransactionsTable() {
  return (
    <Card className="col-span-full lg:col-span-8" delay={0.4} padding="sm">
      <div className="px-4 pt-4">
        <CardHeader
          title="Recent Transactions"
          subtitle="Latest enterprise payments and transfers"
          action={
            <button className="text-[11px] text-brand-400 hover:text-brand-300 font-medium transition-colors">
              View All
            </button>
          }
        />
      </div>
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead>
            <tr className="border-b border-white/[0.04]">
              <th className="text-left text-[11px] font-medium text-white/30 uppercase tracking-wider px-4 py-3">
                Transaction
              </th>
              <th className="text-left text-[11px] font-medium text-white/30 uppercase tracking-wider px-4 py-3">
                Customer
              </th>
              <th className="text-right text-[11px] font-medium text-white/30 uppercase tracking-wider px-4 py-3">
                Amount
              </th>
              <th className="text-center text-[11px] font-medium text-white/30 uppercase tracking-wider px-4 py-3">
                Status
              </th>
              <th className="text-right text-[11px] font-medium text-white/30 uppercase tracking-wider px-4 py-3">
                Method
              </th>
            </tr>
          </thead>
          <tbody>
            {recentTransactions.slice(0, 7).map((txn, index) => (
              <motion.tr
                key={txn.id}
                initial={{ opacity: 0, x: -8 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ duration: 0.3, delay: 0.05 * index }}
                className="border-b border-white/[0.03] hover:bg-white/[0.02] transition-colors"
              >
                <td className="px-4 py-3">
                  <span className="text-xs font-mono text-white/50">{txn.id}</span>
                </td>
                <td className="px-4 py-3">
                  <div>
                    <span className="text-xs font-medium text-white/80">{txn.customer}</span>
                    <p className="text-[10px] text-white/30">{txn.category}</p>
                  </div>
                </td>
                <td className="px-4 py-3 text-right">
                  <span className="text-xs font-semibold text-white">
                    {formatCurrency(txn.amount)}
                  </span>
                </td>
                <td className="px-4 py-3 text-center">
                  <Badge variant={statusVariant[txn.status]} dot>
                    {txn.status}
                  </Badge>
                </td>
                <td className="px-4 py-3 text-right">
                  <span className="text-xs text-white/40">{txn.method}</span>
                </td>
              </motion.tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}
