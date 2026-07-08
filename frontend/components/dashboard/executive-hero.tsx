"use client";

import { motion } from "motion/react";
import { BrainCircuit, DatabaseZap, ShieldCheck } from "lucide-react";
import type { AuditTimelineResponse, RoiMetrics } from "@/lib/types";
import { Badge } from "@/components/ui/badge";
import { formatCurrency } from "@/lib/utils";

export function ExecutiveHero({ metrics, audit }: { metrics?: RoiMetrics; audit?: AuditTimelineResponse }) {
  return (
    <section className="relative overflow-hidden rounded-[2rem] border border-white/10 bg-[radial-gradient(circle_at_top_left,rgba(34,211,238,0.28),transparent_32%),linear-gradient(135deg,rgba(15,23,42,0.96),rgba(2,6,23,0.96))] p-8 shadow-2xl shadow-cyan-950/30">
      <div className="absolute right-8 top-8 hidden rounded-full border border-cyan-300/20 bg-cyan-300/10 px-4 py-2 text-sm text-cyan-100 md:block">
        Agentic Operations Command Center
      </div>
      <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.55 }} className="max-w-4xl">
        <Badge tone="cyan">Agentic FinOps Intelligence</Badge>
        <h1 className="mt-5 max-w-4xl text-4xl font-semibold tracking-tight text-white md:text-6xl">
          Find cost issues fast, take safe action, and track business impact.
        </h1>
        <p className="mt-5 max-w-3xl text-base leading-7 text-slate-300 md:text-lg">
          This dashboard helps teams detect waste, review recommendations, approve actions, and keep a clear audit record.
        </p>
      </motion.div>

      <div className="mt-8 grid gap-4 md:grid-cols-3">
        <div className="rounded-3xl border border-white/10 bg-white/[0.06] p-5">
          <BrainCircuit className="h-6 w-6 text-cyan-200" />
          <p className="mt-4 text-2xl font-semibold text-white">4 agents</p>
          <p className="mt-1 text-sm text-slate-400">Cloud, license, workforce, vendor</p>
        </div>
        <div className="rounded-3xl border border-white/10 bg-white/[0.06] p-5">
          <DatabaseZap className="h-6 w-6 text-emerald-200" />
          <p className="mt-4 text-2xl font-semibold text-white">{formatCurrency(metrics?.estimated_monthly_savings ?? 0)}</p>
          <p className="mt-1 text-sm text-slate-400">Projected monthly savings</p>
        </div>
        <div className="rounded-3xl border border-white/10 bg-white/[0.06] p-5">
          <ShieldCheck className="h-6 w-6 text-violet-200" />
          <p className="mt-4 text-2xl font-semibold text-white">{audit?.summary.total_events ?? 0}</p>
          <p className="mt-1 text-sm text-slate-400">Audit events captured</p>
        </div>
      </div>
    </section>
  );
}
