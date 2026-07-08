"use client";

import * as Dialog from "@radix-ui/react-dialog";
import { X, ShieldCheck, Ban, TerminalSquare, Loader2 } from "lucide-react";
import type { FindingInsightResponse, FindingRecord } from "@/lib/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { formatCurrency, titleCase } from "@/lib/utils";

export function ApprovalDialog({
  record,
  insight,
  insightLoading,
  open,
  onOpenChange,
  onApprove,
  onReject,
  busy,
}: {
  record?: FindingRecord | null;
  insight?: FindingInsightResponse;
  insightLoading?: boolean;
  open: boolean;
  onOpenChange: (value: boolean) => void;
  onApprove: () => void;
  onReject: () => void;
  busy?: boolean;
}) {
  if (!record) return null;
  const finding = record.finding;

  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-40 bg-slate-950/70 backdrop-blur-sm" />
        <Dialog.Content className="fixed right-4 top-4 z-50 flex max-h-[calc(100vh-2rem)] w-[min(620px,calc(100vw-2rem))] flex-col overflow-hidden rounded-[2rem] border border-white/10 bg-slate-950/95 shadow-2xl shadow-cyan-950/50 outline-none">
          <div className="border-b border-white/10 p-6">
            <div className="flex items-start justify-between gap-4">
              <div>
                <Dialog.Title className="text-2xl font-semibold tracking-tight text-white">{finding.title}</Dialog.Title>
                <Dialog.Description className="mt-2 text-sm leading-6 text-slate-400">{finding.description}</Dialog.Description>
              </div>
              <Dialog.Close asChild>
                <button className="rounded-full p-2 text-slate-400 hover:bg-white/10 hover:text-white" aria-label="Close">
                  <X className="h-5 w-5" />
                </button>
              </Dialog.Close>
            </div>
            <div className="mt-5 flex flex-wrap gap-2">
              <Badge tone="cyan">Impact {record.impact_score}</Badge>
              <Badge tone="amber">{formatCurrency(finding.estimated_monthly_waste)} / month</Badge>
              <Badge tone={finding.status === "remediated" ? "emerald" : finding.status === "rejected" ? "rose" : "neutral"}>{titleCase(finding.status)}</Badge>
            </div>
          </div>

          <div className="grid gap-5 overflow-y-auto p-6">
            <section className="rounded-3xl border border-white/10 bg-white/[0.04] p-5">
              <p className="text-xs font-semibold uppercase tracking-[0.25em] text-cyan-300/80">decision rationale</p>
              <p className="mt-3 text-sm leading-6 text-slate-300">{record.impact_rationale}</p>
              <p className="mt-3 text-sm leading-6 text-slate-300">{record.action_decision.reason}</p>
              {insight?.summary ? <p className="mt-3 text-sm leading-6 text-cyan-100">{insight.summary}</p> : null}
              {insightLoading ? (
                <p className="mt-3 inline-flex items-center gap-2 text-xs text-slate-400">
                  <Loader2 className="h-3.5 w-3.5 animate-spin" /> Loading decision insight...
                </p>
              ) : null}
            </section>

            <section className="rounded-3xl border border-white/10 bg-white/[0.04] p-5">
              <p className="text-xs font-semibold uppercase tracking-[0.25em] text-cyan-300/80">recommended action</p>
              <p className="mt-3 text-sm leading-6 text-slate-300">{finding.recommended_action}</p>
              <div className="mt-4 flex items-center gap-2 rounded-2xl border border-cyan-300/10 bg-cyan-300/5 p-3 font-mono text-xs text-cyan-100">
                <TerminalSquare className="h-4 w-4" />
                {record.action_decision.remediation_command ?? "recommendation-only"}
              </div>
            </section>

            {insight?.flaw_signals?.length ? (
              <section className="rounded-3xl border border-white/10 bg-white/[0.04] p-5">
                <p className="text-xs font-semibold uppercase tracking-[0.25em] text-cyan-300/80">risk and flaw signals</p>
                <ul className="mt-3 space-y-2 text-sm text-slate-300">
                  {insight.flaw_signals.map((signal) => (
                    <li key={signal} className="rounded-2xl border border-amber-300/10 bg-amber-300/5 p-3">{signal}</li>
                  ))}
                </ul>
              </section>
            ) : null}

            {insight?.recommended_next_actions?.length ? (
              <section className="rounded-3xl border border-white/10 bg-white/[0.04] p-5">
                <p className="text-xs font-semibold uppercase tracking-[0.25em] text-cyan-300/80">next action checklist</p>
                <ol className="mt-3 space-y-2 text-sm text-slate-300">
                  {insight.recommended_next_actions.map((step, index) => (
                    <li key={step} className="flex gap-3 rounded-2xl border border-cyan-300/10 bg-cyan-300/5 p-3">
                      <span className="inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-full border border-cyan-300/30 text-xs text-cyan-100">{index + 1}</span>
                      <span>{step}</span>
                    </li>
                  ))}
                </ol>
              </section>
            ) : null}

            {insight?.memory_enabled ? (
              <section className="rounded-3xl border border-white/10 bg-white/[0.04] p-5">
                <p className="text-xs font-semibold uppercase tracking-[0.25em] text-cyan-300/80">memory context</p>
                <p className="mt-3 text-sm text-slate-300">{insight.related_memory_count} related memory record(s) informed scoring.</p>
                <pre className="mt-3 max-h-48 overflow-auto rounded-2xl bg-slate-900/70 p-4 text-xs leading-5 text-slate-300">
                  {JSON.stringify(insight.related_memory, null, 2)}
                </pre>
              </section>
            ) : null}

            {insight?.audit_events?.length ? (
              <section className="rounded-3xl border border-white/10 bg-white/[0.04] p-5">
                <p className="text-xs font-semibold uppercase tracking-[0.25em] text-cyan-300/80">recent audit evidence</p>
                <div className="mt-3 space-y-2">
                  {insight.audit_events.slice(0, 4).map((event) => (
                    <div key={event.audit_id} className="rounded-2xl border border-white/10 bg-black/20 p-3 text-xs text-slate-300">
                      <p className="font-semibold text-slate-100">{titleCase(event.event_type)}</p>
                      <p className="mt-1">{event.message}</p>
                    </div>
                  ))}
                </div>
              </section>
            ) : null}

            <section className="rounded-3xl border border-white/10 bg-white/[0.04] p-5">
              <p className="text-xs font-semibold uppercase tracking-[0.25em] text-cyan-300/80">evidence packet</p>
              <pre className="mt-3 max-h-56 overflow-auto rounded-2xl bg-slate-900/70 p-4 text-xs leading-5 text-slate-300">
                {JSON.stringify(finding.evidence, null, 2)}
              </pre>
            </section>
          </div>

          <div className="flex items-center justify-end gap-3 border-t border-white/10 p-5">
            <Button variant="danger" disabled={busy || finding.status !== "open"} onClick={onReject}>
              <Ban className="h-4 w-4" /> Reject
            </Button>
            <Button disabled={busy || finding.status !== "open"} onClick={onApprove}>
              <ShieldCheck className="h-4 w-4" /> Approve simulation
            </Button>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
