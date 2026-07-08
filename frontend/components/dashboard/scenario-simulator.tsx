"use client";

import * as Select from "@radix-ui/react-select";
import { ChevronDown, Play, RotateCcw, Sparkles } from "lucide-react";
import type { ScenarioDefinition } from "@/lib/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { titleCase } from "@/lib/utils";

export function ScenarioSimulator({
  scenarios,
  selectedScenarioId,
  onSelectScenario,
  onRun,
  onReset,
  busy,
}: {
  scenarios: ScenarioDefinition[];
  selectedScenarioId?: string;
  onSelectScenario: (value: string) => void;
  onRun: () => void;
  onReset: () => void;
  busy?: boolean;
}) {
  const selected = scenarios.find((scenario) => scenario.scenario_id === selectedScenarioId) ?? scenarios[0];

  return (
    <Card className="relative overflow-hidden">
      <div className="absolute -right-16 -top-16 h-48 w-48 rounded-full bg-cyan-400/20 blur-3xl" />
      <CardHeader eyebrow="scenario simulator" title="Run sample business scenarios">
        <Badge tone="cyan">operations-ready</Badge>
      </CardHeader>

      <div className="grid gap-5 lg:grid-cols-[0.9fr_1.1fr]">
        <div className="space-y-4">
          <Select.Root value={selectedScenarioId} onValueChange={onSelectScenario}>
            <Select.Trigger className="flex w-full items-center justify-between rounded-2xl border border-white/10 bg-slate-950/60 px-4 py-3 text-left text-sm text-white outline-none ring-cyan-300/20 transition focus:ring-4">
              <Select.Value placeholder="Select scenario" />
              <Select.Icon><ChevronDown className="h-4 w-4" /></Select.Icon>
            </Select.Trigger>
            <Select.Portal>
              <Select.Content className="z-50 overflow-hidden rounded-2xl border border-white/10 bg-slate-950 p-2 text-white shadow-2xl">
                <Select.Viewport>
                  {scenarios.map((scenario) => (
                    <Select.Item key={scenario.scenario_id} value={scenario.scenario_id} className="cursor-pointer rounded-xl px-3 py-2 text-sm outline-none hover:bg-white/10 focus:bg-white/10">
                      <Select.ItemText>{scenario.name}</Select.ItemText>
                    </Select.Item>
                  ))}
                </Select.Viewport>
              </Select.Content>
            </Select.Portal>
          </Select.Root>

          {selected ? (
            <div className="rounded-3xl border border-white/10 bg-white/[0.04] p-5">
              <div className="flex items-center justify-between gap-3">
                <h3 className="text-lg font-semibold text-white">{selected.name}</h3>
                <Badge tone={selected.risk_level === "critical" || selected.risk_level === "high" ? "rose" : "amber"}>{titleCase(selected.risk_level)}</Badge>
              </div>
              <p className="mt-3 text-sm leading-6 text-slate-400">{selected.summary}</p>
              <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
                <div className="rounded-2xl bg-black/20 p-3">
                  <p className="text-slate-500">Business unit</p>
                  <p className="mt-1 font-medium text-white">{selected.business_unit}</p>
                </div>
                <div className="rounded-2xl bg-black/20 p-3">
                  <p className="text-slate-500">Events</p>
                  <p className="mt-1 font-medium text-white">{selected.events.length}</p>
                </div>
              </div>
            </div>
          ) : null}

          <div className="flex flex-col gap-3 sm:flex-row">
            <Button className="flex-1" disabled={busy || !selected} onClick={onRun} size="lg">
              <Play className="h-4 w-4" /> Run scenario
            </Button>
            <Button variant="secondary" disabled={busy} onClick={onReset} size="lg">
              <RotateCcw className="h-4 w-4" /> Reset
            </Button>
          </div>
        </div>

        <div className="rounded-3xl border border-white/10 bg-slate-950/50 p-5">
          <div className="mb-4 flex items-center gap-2 text-sm font-semibold text-cyan-100">
            <Sparkles className="h-4 w-4" /> Scenario narrative
          </div>
          <ol className="space-y-3">
            {(selected?.narrative_steps ?? []).map((step, index) => (
              <li key={step} className="flex gap-3 text-sm leading-6 text-slate-300">
                <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full border border-cyan-300/20 bg-cyan-300/10 text-xs font-semibold text-cyan-100">{index + 1}</span>
                {step}
              </li>
            ))}
          </ol>
        </div>
      </div>
    </Card>
  );
}
