"use client";

import { motion } from "motion/react";
import { Activity, CheckCircle2, CircleDollarSign, ShieldCheck, Workflow } from "lucide-react";
import type { RoiMetrics } from "@/lib/types";
import { formatCurrency, formatCompact } from "@/lib/utils";
import { Card } from "@/components/ui/card";

const cards = [
  { key: "estimated_monthly_savings", label: "Projected monthly savings", icon: CircleDollarSign, format: formatCurrency },
  { key: "estimated_annual_savings", label: "Projected annual savings", icon: Activity, format: formatCurrency },
  { key: "open_findings_count", label: "Open findings", icon: Workflow, format: formatCompact },
  { key: "hitl_candidates", label: "HITL actions", icon: ShieldCheck, format: formatCompact },
] as const;

export function RoiCards({ metrics }: { metrics?: RoiMetrics }) {
  return (
    <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
      {cards.map((card, index) => {
        const Icon = card.icon;
        const value = metrics?.[card.key] ?? 0;
        return (
          <motion.div key={card.key} initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: index * 0.06 }}>
            <Card className="relative overflow-hidden">
              <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-cyan-300/60 to-transparent" />
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-sm text-slate-400">{card.label}</p>
                  <p className="mt-3 text-3xl font-semibold tracking-tight text-white">{card.format(Number(value))}</p>
                </div>
                <div className="rounded-2xl border border-cyan-300/20 bg-cyan-300/10 p-3 text-cyan-200">
                  <Icon className="h-5 w-5" />
                </div>
              </div>
              <div className="mt-5 flex items-center gap-2 text-xs text-emerald-200">
                <CheckCircle2 className="h-4 w-4" /> Live from the agentic decision engine
              </div>
            </Card>
          </motion.div>
        );
      })}
    </div>
  );
}
