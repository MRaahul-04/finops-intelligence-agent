"use client";

import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { ValueType, NameType } from "recharts/types/component/DefaultTooltipContent";
import type { ReactNode } from "react";
import type { FindingRecord } from "@/lib/types";
import { Card, CardHeader } from "@/components/ui/card";
import { formatCurrency } from "@/lib/utils";

function toNumber(value: ValueType | undefined): number {
  const rawValue = Array.isArray(value) ? value[0] : value;
  const numericValue = typeof rawValue === "number" ? rawValue : Number(rawValue ?? 0);

  return Number.isFinite(numericValue) ? numericValue : 0;
}

function tooltipFormatter(value: ValueType | undefined, name: NameType | undefined): [ReactNode, ReactNode] {
  const metricName = String(name ?? "");

  if (metricName === "waste") {
    return [formatCurrency(toNumber(value)), "Projected waste"];
  }

  return [toNumber(value), metricName];
}

export function SavingsChart({ findings }: { findings: FindingRecord[] }) {
  const data = findings
    .slice()
    .reverse()
    .map((record, index) => ({
      name: `${index + 1}`,
      waste: record.finding.estimated_monthly_waste,
      score: record.impact_score,
      agent: record.finding.agent_name.replace("_agent", ""),
    }));

  return (
    <Card className="min-h-[360px]">
      <CardHeader eyebrow="savings trend" title="How savings are distributed across findings" />
      <div className="h-[280px]">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
            <defs>
              <linearGradient id="wasteGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="rgb(34 211 238)" stopOpacity={0.55} />
                <stop offset="95%" stopColor="rgb(34 211 238)" stopOpacity={0.02} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(148, 163, 184, 0.16)" />
            <XAxis dataKey="name" stroke="rgb(148 163 184)" tickLine={false} axisLine={false} />
            <YAxis
              stroke="rgb(148 163 184)"
              tickLine={false}
              axisLine={false}
              tickFormatter={(value) => `$${Number(value) / 1000}k`}
            />
            <Tooltip
              contentStyle={{
                background: "rgba(15,23,42,0.95)",
                border: "1px solid rgba(255,255,255,0.12)",
                borderRadius: 16,
                color: "white",
              }}
              formatter={tooltipFormatter}
            />
            <Area
              type="monotone"
              dataKey="waste"
              stroke="rgb(34 211 238)"
              fill="url(#wasteGradient)"
              strokeWidth={3}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}
