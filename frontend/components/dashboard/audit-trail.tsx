"use client";

import { Clock3, FileCheck2, GitBranch, Shield } from "lucide-react";
import type { AuditTimelineResponse } from "@/lib/types";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader } from "@/components/ui/card";
import { titleCase } from "@/lib/utils";

function tone(severity: string): "neutral" | "cyan" | "amber" | "rose" | "emerald" | "violet" {
  if (severity === "critical" || severity === "high") return "rose";
  if (severity === "warning") return "amber";
  return "cyan";
}

function escapeRegExp(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function cleanAuditMessage(message: string, entityType: string, entityId: string): string {
  if (!message || !entityId) return message;

  const escapedId = escapeRegExp(entityId);
  const escapedEntityType = escapeRegExp(entityType);
  let cleaned = message;

  cleaned = cleaned.replace(new RegExp(`\\s+for\\s+finding\\s+${escapedId}(?=[\\s.,;!?]|$)`, "i"), "");
  if (entityType) {
    cleaned = cleaned.replace(new RegExp(`\\s+for\\s+${escapedEntityType}\\s+${escapedId}(?=[\\s.,;!?]|$)`, "i"), "");
  }

  cleaned = cleaned.replace(new RegExp(`\\b${escapedId}\\b`, "i"), "");
  cleaned = cleaned.replace(/\s{2,}/g, " ").replace(/\s+([.,;!?])/g, "$1").trim();
  return cleaned || message;
}

export function AuditTrail({ audit }: { audit?: AuditTimelineResponse }) {
  return (
    <Card className="min-h-[520px]">
      <CardHeader eyebrow="activity log" title="Who did what and when">
        <Badge tone="violet">{audit?.summary.total_events ?? 0} events</Badge>
      </CardHeader>

      <div className="grid grid-cols-4 gap-3 text-center">
        <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-3">
          <FileCheck2 className="mx-auto h-5 w-5 text-emerald-200" />
          <p className="mt-2 text-xl font-semibold text-white">{audit?.summary.approvals ?? 0}</p>
          <p className="text-xs text-slate-400">approvals</p>
        </div>
        <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-3">
          <Shield className="mx-auto h-5 w-5 text-rose-200" />
          <p className="mt-2 text-xl font-semibold text-white">{audit?.summary.high_risk_events ?? 0}</p>
          <p className="text-xs text-slate-400">high risk</p>
        </div>
        <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-3">
          <GitBranch className="mx-auto h-5 w-5 text-cyan-200" />
          <p className="mt-2 text-xl font-semibold text-white">{audit?.summary.simulator_runs ?? 0}</p>
          <p className="text-xs text-slate-400">runs</p>
        </div>
        <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-3">
          <GitBranch className="mx-auto h-5 w-5 text-violet-200" />
          <p className="mt-2 text-xl font-semibold text-white">{audit?.summary.decisions ?? 0}</p>
          <p className="text-xs text-slate-400">decisions</p>
        </div>
      </div>

      <div className="mt-6 space-y-3">
        {(audit?.events ?? []).slice(0, 12).map((event) => (
          <div key={event.audit_id} className="rounded-2xl border border-white/10 bg-white/[0.035] p-4">
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <Badge tone={tone(event.severity)}>{titleCase(event.event_type)}</Badge>
                  <span className="text-xs text-slate-500">{event.actor}</span>
                </div>
                <p className="mt-2 text-sm leading-5 text-slate-200">{cleanAuditMessage(event.message, event.entity_type, event.entity_id)}</p>
                <p className="mt-2 text-xs text-slate-500">
                  {event.entity_type}:{event.entity_id} | {new Date(event.created_at).toLocaleString()}
                </p>
              </div>
              <Clock3 className="h-4 w-4 shrink-0 text-slate-500" />
            </div>
          </div>
        ))}
      </div>
    </Card>
  );
}
