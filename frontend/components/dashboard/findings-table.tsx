"use client";

import { AlertTriangle, CheckCircle2, CircleSlash, ShieldAlert } from "lucide-react";
import type { FindingRecord } from "@/lib/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { formatCurrency, titleCase } from "@/lib/utils";

function statusTone(status: string): "neutral" | "cyan" | "amber" | "rose" | "emerald" | "violet" {
  if (status === "remediated") return "emerald";
  if (status === "rejected") return "rose";
  if (status === "approved") return "cyan";
  return "amber";
}

export function FindingsTable({ findings, onSelect }: { findings: FindingRecord[]; onSelect: (record: FindingRecord) => void }) {
  return (
    <Card className="overflow-hidden p-0">
      <div className="p-5">
        <CardHeader eyebrow="ai findings" title="Cost issues to review">
          <Badge tone="cyan">{findings.length} records</Badge>
        </CardHeader>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[920px] text-left text-sm">
          <thead className="border-y border-white/10 bg-white/[0.03] text-xs uppercase tracking-[0.22em] text-slate-400">
            <tr>
              <th className="px-5 py-4">Finding</th>
              <th className="px-5 py-4">Agent</th>
              <th className="px-5 py-4">Waste</th>
              <th className="px-5 py-4">Impact</th>
              <th className="px-5 py-4">Status</th>
              <th className="px-5 py-4">Action</th>
            </tr>
          </thead>
          <tbody>
            {findings.map((record) => (
              <tr key={record.finding.finding_id} className="border-b border-white/8 transition-colors hover:bg-white/[0.04]">
                <td className="px-5 py-4">
                  <div className="flex items-start gap-3">
                    <div className="mt-1 rounded-xl border border-amber-300/20 bg-amber-300/10 p-2 text-amber-200">
                      {record.finding.status === "rejected" ? <CircleSlash className="h-4 w-4" /> : record.finding.status === "remediated" ? <CheckCircle2 className="h-4 w-4" /> : <AlertTriangle className="h-4 w-4" />}
                    </div>
                    <div>
                      <p className="font-semibold text-white">{record.finding.title}</p>
                      <p className="mt-1 max-w-xl text-xs leading-5 text-slate-400">{record.finding.description}</p>
                    </div>
                  </div>
                </td>
                <td className="px-5 py-4 text-slate-300">{titleCase(record.finding.agent_name.replace("_agent", ""))}</td>
                <td className="px-5 py-4 font-semibold text-white">{formatCurrency(record.finding.estimated_monthly_waste)}</td>
                <td className="px-5 py-4">
                  <div className="flex items-center gap-2">
                    <ShieldAlert className="h-4 w-4 text-cyan-200" />
                    <span className="font-semibold text-white">{record.impact_score}</span>
                  </div>
                </td>
                <td className="px-5 py-4"><Badge tone={statusTone(record.finding.status)}>{titleCase(record.finding.status)}</Badge></td>
                <td className="px-5 py-4">
                  <Button variant="secondary" size="sm" onClick={() => onSelect(record)}>Review</Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}
