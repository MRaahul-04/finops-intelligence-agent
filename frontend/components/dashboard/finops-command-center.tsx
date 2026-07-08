"use client";

import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { motion } from "motion/react";
import { toast } from "sonner";
import { AlertCircle, Bot, CheckCircle2, ChevronUp, Eraser, HardDriveDownload, Loader2, Network, ShieldCheck, Sparkles } from "lucide-react";
import { finopsApi } from "@/lib/api";
import type { FindingInsightResponse, FindingRecord } from "@/lib/types";
import { AuditTrail } from "@/components/dashboard/audit-trail";
import { ApprovalDialog } from "@/components/dashboard/approval-dialog";
import { ExecutiveHero } from "@/components/dashboard/executive-hero";
import { FindingsTable } from "@/components/dashboard/findings-table";
import { RoiCards } from "@/components/dashboard/roi-cards";
import { SavingsChart } from "@/components/dashboard/savings-chart";
import { ScenarioSimulator } from "@/components/dashboard/scenario-simulator";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { formatCurrency, titleCase } from "@/lib/utils";

const queryKeys = ["roi", "findings", "audit", "scenarios"] as const;
const governanceQueryKeys = ["governance-policy-preview", "governance-inbox", "governance-integrations", "governance-traces", "governance-evals", "governance-snapshots"] as const;
const savingsQueryKeys = ["savings-confidence", "savings-clusters"] as const;
type DashboardTab = "overview" | "findings" | "savings" | "governance";
type InboxPayloadView = "readable" | "json";
type IntegrationActivityView = "current" | "history";
const DEFAULT_INBOX_RESPONSE_COUNT = 2;

function asRecord(value: unknown): Record<string, unknown> | null {
  if (value && typeof value === "object" && !Array.isArray(value)) {
    return value as Record<string, unknown>;
  }
  return null;
}

function toStringValue(value: unknown): string {
  if (typeof value === "string") return value;
  if (typeof value === "number" || typeof value === "boolean") return String(value);
  return "";
}

function renderReadablePayload(payload: Record<string, unknown>) {
  const intent = toStringValue(payload.intent);

  if (intent === "top_risky_findings") {
    const rawItems = Array.isArray(payload.items) ? payload.items : [];
    const items = rawItems
      .map((item) => asRecord(item))
      .filter((item): item is Record<string, unknown> => item !== null);

    return (
      <div className="space-y-2 text-xs text-slate-200">
        <p className="font-semibold text-cyan-100">Top risky findings</p>
        {items.length === 0 ? <p className="text-slate-400">No findings found for this query.</p> : null}
        {items.map((item) => (
          <div key={toStringValue(item.finding_id) || JSON.stringify(item)} className="rounded-lg border border-white/10 bg-white/[0.03] p-2">
            <p className="font-medium text-slate-100">{toStringValue(item.title) || "Untitled finding"}</p>
            <p className="mt-1 text-slate-400">
              Impact {toStringValue(item.impact_score)} | Status {titleCase(toStringValue(item.status) || "unknown")}
            </p>
            {toStringValue(item.estimated_monthly_waste) ? (
              <p className="mt-1 text-slate-500">Estimated monthly waste: {toStringValue(item.estimated_monthly_waste)}</p>
            ) : null}
          </div>
        ))}
      </div>
    );
  }

  if (intent === "open_findings_by_team") {
    const rawItems = Array.isArray(payload.items) ? payload.items : [];
    const items = rawItems
      .map((item) => asRecord(item))
      .filter((item): item is Record<string, unknown> => item !== null);

    return (
      <div className="space-y-2 text-xs text-slate-200">
        <p className="font-semibold text-cyan-100">Open findings by team</p>
        {items.length === 0 ? <p className="text-slate-400">No open findings available.</p> : null}
        {items.map((item) => (
          <div key={toStringValue(item.team) || JSON.stringify(item)} className="rounded-lg border border-white/10 bg-white/[0.03] p-2">
            <p className="font-medium text-slate-100">{toStringValue(item.team) || "Unassigned"}</p>
            <p className="mt-1 text-slate-400">
              Open findings: {toStringValue(item.open_findings)} | Est. waste: {toStringValue(item.estimated_monthly_waste)}
            </p>
          </div>
        ))}
      </div>
    );
  }

  if (intent === "remediated_findings" || intent === "highest_savings_findings") {
    const rawItems = Array.isArray(payload.items) ? payload.items : [];
    const items = rawItems
      .map((item) => asRecord(item))
      .filter((item): item is Record<string, unknown> => item !== null);
    const heading = intent === "remediated_findings" ? "Remediated findings" : "Highest savings findings";

    return (
      <div className="space-y-2 text-xs text-slate-200">
        <p className="font-semibold text-cyan-100">{heading}</p>
        {items.length === 0 ? <p className="text-slate-400">No findings found for this query.</p> : null}
        {items.map((item) => (
          <div key={toStringValue(item.finding_id) || JSON.stringify(item)} className="rounded-lg border border-white/10 bg-white/[0.03] p-2">
            <p className="font-medium text-slate-100">{toStringValue(item.title) || "Untitled finding"}</p>
            <p className="mt-1 text-slate-400">
              Team {toStringValue(item.team) || "Unassigned"} | Impact {toStringValue(item.impact_score)} | Status{" "}
              {titleCase(toStringValue(item.status) || "unknown")}
            </p>
            <p className="mt-1 text-slate-500">Estimated monthly waste: {toStringValue(item.estimated_monthly_waste)}</p>
          </div>
        ))}
      </div>
    );
  }

  if (intent === "executive_summary") {
    const summary = asRecord(payload.summary);
    const nextActionsRaw = summary && Array.isArray(summary.next_actions) ? summary.next_actions : [];
    const nextActions = nextActionsRaw.map((item) => toStringValue(item)).filter(Boolean);

    return (
      <div className="space-y-2 text-xs text-slate-200">
        <p className="font-semibold text-cyan-100">{summary ? toStringValue(summary.headline) : "Executive summary"}</p>
        <p className="text-slate-300">{summary ? toStringValue(summary.summary) : "No summary text available."}</p>
        {nextActions.length > 0 ? (
          <div className="rounded-lg border border-white/10 bg-white/[0.03] p-2">
            <p className="mb-1 font-medium text-slate-100">Suggested next steps</p>
            <div className="space-y-1 text-slate-300">
              {nextActions.slice(0, 3).map((step) => (
                <p key={step}>- {step}</p>
              ))}
            </div>
          </div>
        ) : null}
      </div>
    );
  }

  if (intent === "help") {
    const commandsRaw = Array.isArray(payload.supported_commands) ? payload.supported_commands : [];
    const commands = commandsRaw.map((item) => toStringValue(item)).filter(Boolean);
    const notesRaw = Array.isArray(payload.notes) ? payload.notes : [];
    const notes = notesRaw.map((item) => toStringValue(item)).filter(Boolean);

    return (
      <div className="space-y-2 text-xs text-slate-300">
        <p>{toStringValue(payload.message) || "Try a command like: show top 5 risky findings this week."}</p>
        {commands.length > 0 ? (
          <div className="rounded-lg border border-white/10 bg-white/[0.03] p-2 text-slate-200">
            <p className="mb-1 font-semibold text-cyan-100">Supported commands</p>
            <div className="space-y-1">
              {commands.map((command) => (
                <p key={command}>- {command}</p>
              ))}
            </div>
          </div>
        ) : null}
        {notes.length > 0 ? (
          <div className="space-y-1 text-slate-400">
            {notes.map((note) => (
              <p key={note}>- {note}</p>
            ))}
          </div>
        ) : null}
      </div>
    );
  }

  const entries = Object.entries(payload).slice(0, 6);
  return (
    <div className="space-y-1 text-xs text-slate-300">
      {entries.map(([key, value]) => (
        <p key={key}>
          <span className="font-medium text-slate-100">{titleCase(key)}:</span>{" "}
          {typeof value === "string" || typeof value === "number" || typeof value === "boolean"
            ? String(value)
            : JSON.stringify(value)}
        </p>
      ))}
    </div>
  );
}

export function FinOpsCommandCenter() {
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState<DashboardTab>("overview");
  const [selectedScenarioId, setSelectedScenarioId] = useState<string | undefined>();
  const [selectedFinding, setSelectedFinding] = useState<FindingRecord | null>(null);
  const [command, setCommand] = useState("show top 5 risky findings this week");
  const [integrationActivityView, setIntegrationActivityView] = useState<IntegrationActivityView>("current");
  const [visibleInboxResponseCount, setVisibleInboxResponseCount] = useState(DEFAULT_INBOX_RESPONSE_COUNT);
  const [clearedInboxResponseIds, setClearedInboxResponseIds] = useState<Record<string, boolean>>({});
  const [expandedInboxResponses, setExpandedInboxResponses] = useState<Record<string, boolean>>({});
  const [inboxPayloadViews, setInboxPayloadViews] = useState<Record<string, InboxPayloadView>>({});
  const [policyConfig, setPolicyConfig] = useState({
    action_auto_enabled: true,
    auto_remediate_max_monthly_waste: 2500,
    hitl_monthly_waste_threshold: 4500,
    force_hitl_teams: ["Retail Delivery"],
    limit: 120,
  });

  const health = useQuery({ queryKey: ["health"], queryFn: finopsApi.health, refetchInterval: 15000 });
  const roi = useQuery({ queryKey: ["roi"], queryFn: finopsApi.roi });
  const findings = useQuery({ queryKey: ["findings"], queryFn: finopsApi.findings });
  const audit = useQuery({ queryKey: ["audit"], queryFn: finopsApi.audit });
  const narrative = useQuery({
    queryKey: ["overview-narrative"],
    queryFn: finopsApi.executiveNarrative,
    enabled: activeTab === "overview",
  });
  const savingsConfidence = useQuery({
    queryKey: ["savings-confidence"],
    queryFn: finopsApi.savingsConfidence,
    enabled: activeTab === "savings",
  });
  const savingsClusters = useQuery({
    queryKey: ["savings-clusters"],
    queryFn: finopsApi.rootCauseClusters,
    enabled: activeTab === "savings",
  });
  const governanceInbox = useQuery({
    queryKey: ["governance-inbox"],
    queryFn: finopsApi.inboxMessages,
    enabled: activeTab === "governance",
    refetchInterval: activeTab === "governance" ? 20000 : false,
  });
  const governanceIntegrations = useQuery({
    queryKey: ["governance-integrations"],
    queryFn: finopsApi.mockIntegrations,
    enabled: activeTab === "governance",
  });
  const governanceTraces = useQuery({
    queryKey: ["governance-traces"],
    queryFn: finopsApi.traceObservability,
    enabled: activeTab === "governance",
  });
  const governanceEvals = useQuery({
    queryKey: ["governance-evals"],
    queryFn: finopsApi.qualityEvals,
    enabled: activeTab === "governance",
  });
  const governanceSnapshots = useQuery({
    queryKey: ["governance-snapshots"],
    queryFn: finopsApi.snapshots,
    enabled: activeTab === "governance",
  });

  const findingInsight = useQuery<FindingInsightResponse>({
    queryKey: ["finding-insight", selectedFinding?.finding.finding_id],
    queryFn: () => finopsApi.findingInsight(selectedFinding!.finding.finding_id),
    enabled: Boolean(selectedFinding?.finding.finding_id),
  });
  const CONFIG_REFRESH_MS = Number(
    process.env.NEXT_PUBLIC_CONFIG_REFRESH_MS ?? 30000,
  );

  const scenarios = useQuery({
    queryKey: ["scenarios"],
    queryFn: finopsApi.scenarios,
    refetchInterval: CONFIG_REFRESH_MS,
  });

  const effectiveScenarioId = selectedScenarioId ?? scenarios.data?.[0]?.scenario_id;

  const refreshAll = async () => {
    await Promise.all(queryKeys.map((key) => queryClient.invalidateQueries({ queryKey: [key] })));
  };
  const refreshSavings = async () => {
    await Promise.all(savingsQueryKeys.map((key) => queryClient.invalidateQueries({ queryKey: [key] })));
  };
  const refreshGovernance = async () => {
    await Promise.all(governanceQueryKeys.map((key) => queryClient.invalidateQueries({ queryKey: [key] })));
  };

  const runScenario = useMutation({
    mutationFn: () => finopsApi.runScenario(effectiveScenarioId ?? "full-enterprise-cost-war-room", true),
    onSuccess: async (data) => {
      toast.success(`${data.scenario_name} completed`, {
        description: `${data.findings_count} findings generated from ${data.events_count} event(s).`,
      });
      await Promise.all([refreshAll(), refreshSavings(), refreshGovernance()]);
    },
    onError: (error: Error) => toast.error("Scenario run failed", { description: error.message }),
  });

  const reset = useMutation({
    mutationFn: finopsApi.reset,
    onSuccess: async () => {
      toast.success("Simulation data reset");
      setSelectedFinding(null);
      await Promise.all([refreshAll(), refreshSavings(), refreshGovernance()]);
    },
    onError: (error: Error) => toast.error("Reset failed", { description: error.message }),
  });

  const approve = useMutation({
    mutationFn: (findingId: string) => finopsApi.approve(findingId),
    onSuccess: async () => {
      toast.success("Action approved", { description: "The system recorded the remediation result." });
      setSelectedFinding(null);
      await Promise.all([refreshAll(), refreshSavings(), refreshGovernance()]);
    },
    onError: (error: Error) => toast.error("Approval failed", { description: error.message }),
  });

  const reject = useMutation({
    mutationFn: (findingId: string) => finopsApi.reject(findingId),
    onSuccess: async () => {
      toast.success("Action rejected", { description: "The decision was saved in the activity log." });
      setSelectedFinding(null);
      await Promise.all([refreshAll(), refreshSavings(), refreshGovernance()]);
    },
    onError: (error: Error) => toast.error("Rejection failed", { description: error.message }),
  });

  const policyPreview = useMutation({
    mutationFn: () => finopsApi.policySandboxPreview(policyConfig),
    onError: (error: Error) => toast.error("Could not preview policy impact", { description: error.message }),
  });

  const sendCommand = useMutation({
    mutationFn: () => finopsApi.sendInboxCommand(command),
    onSuccess: async () => {
      toast.success("Message sent to AI Ops Console");
      await refreshGovernance();
    },
    onError: (error: Error) => toast.error("Message failed", { description: error.message }),
  });

  const dispatchIntegrations = useMutation({
    mutationFn: () => finopsApi.dispatchMockIntegrations({ integrations: ["slack", "jira", "aws_cost_explorer"], limit: 5 }),
    onSuccess: async (data) => {
      toast.success("Integration updates processed", {
        description: `${data.dispatched_count} created, ${data.skipped_count} skipped.`,
      });
      await refreshGovernance();
    },
    onError: (error: Error) => toast.error("Could not send updates", { description: error.message }),
  });

  const createSnapshot = useMutation({
    mutationFn: () => finopsApi.createSnapshot(),
    onSuccess: async (data) => {
      toast.success("State snapshot saved", { description: data.snapshot_name });
      await refreshGovernance();
    },
    onError: (error: Error) => toast.error("Snapshot failed", { description: error.message }),
  });

  const restoreSnapshot = useMutation({
    mutationFn: (snapshotId: string) => finopsApi.restoreSnapshot(snapshotId),
    onSuccess: async () => {
      toast.success("State snapshot restored");
      await Promise.all([refreshAll(), refreshSavings(), refreshGovernance()]);
    },
    onError: (error: Error) => toast.error("Restore failed", { description: error.message }),
  });

  const sortedFindings = useMemo(() => [...(findings.data ?? [])].sort((a, b) => b.impact_score - a.impact_score), [findings.data]);
  const busy = runScenario.isPending || reset.isPending || approve.isPending || reject.isPending || policyPreview.isPending || sendCommand.isPending;
  const backendOnline = health.data?.status === "ok";
  const topClusters = (savingsClusters.data?.clusters ?? []).slice(0, 4);
  const allInboxResponseMessages = (governanceInbox.data?.messages ?? []).filter((message) => message.message_type === "command_response");
  const inboxResponseMessages = allInboxResponseMessages.filter((message) => !clearedInboxResponseIds[message.message_id]);
  const visibleInboxResponseMessages = inboxResponseMessages.slice(0, visibleInboxResponseCount);
  const hasOlderInboxResponses = inboxResponseMessages.length > visibleInboxResponseCount;
  const canHideOlderInboxResponses = visibleInboxResponseCount > DEFAULT_INBOX_RESPONSE_COUNT && inboxResponseMessages.length > DEFAULT_INBOX_RESPONSE_COUNT;
  const integrationCurrentEvents = governanceIntegrations.data?.current_events ?? governanceIntegrations.data?.events ?? [];
  const integrationHistoryEvents = governanceIntegrations.data?.history_events ?? governanceIntegrations.data?.events ?? [];
  const visibleIntegrationEvents = integrationActivityView === "history" ? integrationHistoryEvents : integrationCurrentEvents;
  const recentIntegrationEvents = visibleIntegrationEvents.slice(0, 6);
  const recentSnapshots = (governanceSnapshots.data?.snapshots ?? []).slice(0, 4);

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100">
      <div className="pointer-events-none fixed inset-0 bg-[radial-gradient(circle_at_top_right,rgba(59,130,246,0.16),transparent_28%),radial-gradient(circle_at_20%_20%,rgba(34,211,238,0.18),transparent_26%),linear-gradient(180deg,rgba(15,23,42,0.2),rgba(2,6,23,0.95))]" />
      <div className="relative mx-auto flex w-full max-w-[1720px] flex-col gap-6 px-4 py-6 md:px-8">
        <header className="flex flex-wrap items-center justify-between gap-4 rounded-3xl border border-white/10 bg-white/[0.04] px-5 py-4 backdrop-blur-xl">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-cyan-300 text-slate-950 shadow-lg shadow-cyan-500/20">
              <Network className="h-5 w-5" />
            </div>
            <div>
              <p className="text-sm font-semibold text-white">FinOps Intelligence Agent</p>
              <p className="text-xs text-slate-400">Enterprise operations command center</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Badge tone={backendOnline ? "emerald" : "rose"}>
              {backendOnline ? <CheckCircle2 className="mr-1 h-3.5 w-3.5" /> : <AlertCircle className="mr-1 h-3.5 w-3.5" />}
              Backend {backendOnline ? "online" : "offline"}
            </Badge>
            {busy ? <Badge tone="amber"><Loader2 className="mr-1 h-3.5 w-3.5 animate-spin" /> Working</Badge> : null}
          </div>
        </header>

        <Card className="p-3">
          <div className="flex flex-wrap gap-2">
            <Button variant={activeTab === "overview" ? "primary" : "secondary"} size="sm" onClick={() => setActiveTab("overview")}>
              Overview
            </Button>
            <Button variant={activeTab === "findings" ? "primary" : "secondary"} size="sm" onClick={() => setActiveTab("findings")}>
              Findings
            </Button>
            <Button variant={activeTab === "savings" ? "primary" : "secondary"} size="sm" onClick={() => setActiveTab("savings")}>
              Savings
            </Button>
            <Button variant={activeTab === "governance" ? "primary" : "secondary"} size="sm" onClick={() => setActiveTab("governance")}>
              Governance & AI
            </Button>
          </div>
        </Card>

        {activeTab === "overview" ? (
          <>
            <ExecutiveHero metrics={roi.data} audit={audit.data} />
            <RoiCards metrics={roi.data} />
            <div className="grid gap-6 xl:grid-cols-[1.15fr_0.85fr]">
              <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} className="space-y-6">
                <ScenarioSimulator
                  scenarios={scenarios.data ?? []}
                  selectedScenarioId={effectiveScenarioId}
                  onSelectScenario={setSelectedScenarioId}
                  onRun={() => runScenario.mutate()}
                  onReset={() => reset.mutate()}
                  busy={busy}
                />
              </motion.div>
              <Card className="h-full">
                <p className="text-xs font-semibold uppercase tracking-[0.24em] text-cyan-300/80">Today In Plain English</p>
                <p className="mt-3 text-xl font-semibold text-white">
                  {narrative.data?.headline ?? "Run a scenario to generate a simple business summary."}
                </p>
                <p className="mt-3 text-sm leading-6 text-slate-300">
                  {narrative.data?.summary ?? "This section explains what changed, where savings are, and what the next action should be."}
                </p>
                <div className="mt-4 space-y-2">
                  {(narrative.data?.next_actions ?? []).slice(0, 3).map((nextAction) => (
                    <div key={nextAction} className="rounded-2xl border border-white/10 bg-white/[0.04] p-3 text-sm text-slate-200">
                      {nextAction}
                    </div>
                  ))}
                </div>
              </Card>
            </div>
          </>
        ) : null}

        {activeTab === "findings" ? (
          <div className="grid gap-6 xl:grid-cols-[1.15fr_0.85fr]">
            <FindingsTable findings={sortedFindings} onSelect={setSelectedFinding} />
            <Card>
              <p className="text-xs font-semibold uppercase tracking-[0.24em] text-cyan-300/80">Selected Finding</p>
              {selectedFinding ? (
                <>
                  <p className="mt-3 text-lg font-semibold text-white">{selectedFinding.finding.title}</p>
                  <p className="mt-2 text-sm text-slate-300">{selectedFinding.finding.description}</p>
                  <div className="mt-4 grid grid-cols-2 gap-3">
                    <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-3">
                      <p className="text-xs text-slate-400">Impact score</p>
                      <p className="mt-1 text-lg font-semibold text-white">{selectedFinding.impact_score}</p>
                    </div>
                    <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-3">
                      <p className="text-xs text-slate-400">Estimated monthly waste</p>
                      <p className="mt-1 text-lg font-semibold text-white">{formatCurrency(selectedFinding.finding.estimated_monthly_waste)}</p>
                    </div>
                  </div>
                  <p className="mt-4 text-sm text-slate-300">
                    Click <span className="font-semibold text-white">Review</span> in the table to open full evidence, recommendation details, and approve/reject actions.
                  </p>
                </>
              ) : (
                <p className="mt-3 text-sm text-slate-300">
                  Pick any record in the table to review details and evidence. You can approve or reject directly from the review panel.
                </p>
              )}
            </Card>
          </div>
        ) : null}

        {activeTab === "savings" ? (
          <div className="space-y-6">
            <div className="grid gap-6 xl:grid-cols-[1.15fr_0.85fr]">
              <SavingsChart findings={sortedFindings} />
              <Card>
                <p className="text-xs font-semibold uppercase tracking-[0.24em] text-cyan-300/80">Savings Range</p>
                <div className="mt-4 grid grid-cols-3 gap-3 text-sm">
                  <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-3">
                    <p className="text-slate-400">Cautious</p>
                    <p className="mt-1 font-semibold text-white">{formatCurrency(savingsConfidence.data?.worst_case_monthly ?? 0)}</p>
                  </div>
                  <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-3">
                    <p className="text-slate-400">Expected</p>
                    <p className="mt-1 font-semibold text-white">{formatCurrency(savingsConfidence.data?.estimated_monthly_base ?? 0)}</p>
                  </div>
                  <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-3">
                    <p className="text-slate-400">Best</p>
                    <p className="mt-1 font-semibold text-white">{formatCurrency(savingsConfidence.data?.best_case_monthly ?? 0)}</p>
                  </div>
                </div>
                <p className="mt-4 text-xs text-slate-400">
                  Confidence: {Math.round((savingsConfidence.data?.confidence_index ?? 0) * 100)}% | Tracked outcomes: {savingsConfidence.data?.outcomes_tracked ?? 0}
                </p>
              </Card>
            </div>
            <Card>
              <p className="text-xs font-semibold uppercase tracking-[0.24em] text-cyan-300/80">Where Savings Are Concentrated</p>
              <div className="mt-4 grid gap-3 md:grid-cols-2">
                {topClusters.map((cluster) => (
                  <div key={cluster.cluster_id} className="rounded-2xl border border-white/10 bg-white/[0.04] p-3">
                    <p className="text-sm font-semibold text-white">{cluster.label}</p>
                    <p className="mt-1 text-xs text-slate-400">
                      {cluster.findings_count} findings | {formatCurrency(cluster.estimated_monthly_waste)} | Average impact {cluster.avg_impact_score}
                    </p>
                  </div>
                ))}
              </div>
            </Card>
          </div>
        ) : null}

        {activeTab === "governance" ? (
          <div className="space-y-6">
            <AuditTrail audit={audit.data} />
            <div className="grid gap-6 xl:grid-cols-2">
              <Card>
                <div className="flex items-center justify-between gap-3">
                  <p className="text-xs font-semibold uppercase tracking-[0.24em] text-cyan-300/80">Policy Preview</p>
                  <Button size="sm" variant="secondary" onClick={() => policyPreview.mutate()} disabled={policyPreview.isPending}>
                    <ShieldCheck className="h-4 w-4" /> Check Impact
                  </Button>
                </div>
                <div className="mt-4 grid gap-3 md:grid-cols-2">
                  <label className="text-xs text-slate-300">
                    Auto-fix small issues
                    <select
                      className="mt-1 w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-sm"
                      value={policyConfig.action_auto_enabled ? "true" : "false"}
                      onChange={(event) => setPolicyConfig((prev) => ({ ...prev, action_auto_enabled: event.target.value === "true" }))}
                    >
                      <option value="true">Enabled</option>
                      <option value="false">Disabled</option>
                    </select>
                  </label>
                  <label className="text-xs text-slate-300">
                    Max monthly waste for auto-fix
                    <input
                      className="mt-1 w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-sm"
                      type="number"
                      value={policyConfig.auto_remediate_max_monthly_waste}
                      onChange={(event) =>
                        setPolicyConfig((prev) => ({ ...prev, auto_remediate_max_monthly_waste: Number(event.target.value || 0) }))
                      }
                    />
                  </label>
                  <label className="text-xs text-slate-300">
                    Human review threshold
                    <input
                      className="mt-1 w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-sm"
                      type="number"
                      value={policyConfig.hitl_monthly_waste_threshold}
                      onChange={(event) => setPolicyConfig((prev) => ({ ...prev, hitl_monthly_waste_threshold: Number(event.target.value || 0) }))}
                    />
                  </label>
                </div>
                {policyPreview.data ? (
                  <p className="mt-4 text-sm text-slate-300">
                    {policyPreview.data.changed_count} of {policyPreview.data.total} findings would follow a different path.
                  </p>
                ) : null}
                <div className="mt-3 space-y-2">
                  {(policyPreview.data?.previews ?? []).slice(0, 4).map((preview) => (
                    <div key={preview.finding_id} className="rounded-2xl border border-white/10 bg-white/[0.04] p-3 text-xs text-slate-200">
                      {preview.title} | {preview.current_action_type} {"->"} {preview.sandbox_action_type}
                    </div>
                  ))}
                </div>
              </Card>

              <Card>
                <div className="flex items-center justify-between gap-3">
                  <p className="text-xs font-semibold uppercase tracking-[0.24em] text-cyan-300/80">AI Ops Console</p>
                  <div className="flex items-center gap-2">
                    <div className="group relative">
                      <Button
                        size="sm"
                        variant="secondary"
                        aria-label="Clear screen"
                        onClick={() => {
                          const ids = allInboxResponseMessages.map((message) => message.message_id);
                          setClearedInboxResponseIds((prev) => {
                            const next = { ...prev };
                            for (const id of ids) {
                              next[id] = true;
                            }
                            return next;
                          });
                          setExpandedInboxResponses({});
                          setVisibleInboxResponseCount(DEFAULT_INBOX_RESPONSE_COUNT);
                        }}
                      >
                        <Eraser className="h-4 w-4" />
                      </Button>
                      <div
                        className="pointer-events-none absolute bottom-full left-1/2 z-20 mb-2 -translate-x-1/2 whitespace-nowrap rounded-md bg-slate-800 px-2 py-1 text-[11px] text-slate-200 opacity-0 transition-opacity duration-150 group-hover:opacity-100 group-focus-within:opacity-100"
                        role="tooltip"
                      >
                        Clear screen
                      </div>
                    </div>
                    <Button size="sm" variant="secondary" onClick={() => sendCommand.mutate()} disabled={sendCommand.isPending}>
                      <Bot className="h-4 w-4" /> Send
                    </Button>
                  </div>
                </div>
                <input
                  className="mt-3 w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-sm text-slate-100"
                  value={command}
                  onChange={(event) => setCommand(event.target.value)}
                  placeholder="show top 5 risky findings this week"
                />
                <p className="mt-2 text-xs text-slate-400">
                  Responses only | Showing {visibleInboxResponseMessages.length} of {inboxResponseMessages.length}
                </p>
                <div className="mt-4 space-y-2">
                  {visibleInboxResponseMessages.map((message) => (
                    <div key={message.message_id} className="rounded-2xl border border-white/10 bg-white/[0.04] p-3 text-xs text-slate-200">
                      <div className="flex items-start justify-between gap-3">
                        <div>
                          <p className="font-semibold">{message.sender} [{titleCase(message.message_type)}]</p>
                          <p className="mt-1 text-slate-400">{message.content}</p>
                        </div>
                        {expandedInboxResponses[message.message_id] ? (
                          <Button
                            size="sm"
                            variant="secondary"
                            className="shrink-0"
                            onClick={() =>
                              setExpandedInboxResponses((prev) => ({
                                ...prev,
                                [message.message_id]: false,
                              }))
                            }
                            aria-label="Collapse response"
                          >
                            <ChevronUp className="h-4 w-4" />
                          </Button>
                        ) : (
                          <Button
                            size="sm"
                            variant="secondary"
                            className="shrink-0"
                            onClick={() => {
                              setExpandedInboxResponses((prev) => ({
                                ...prev,
                                [message.message_id]: true,
                              }));
                              setInboxPayloadViews((prev) =>
                                prev[message.message_id]
                                  ? prev
                                  : {
                                      ...prev,
                                      [message.message_id]: "readable",
                                    },
                              );
                            }}
                          >
                            View response
                          </Button>
                        )}
                      </div>
                      {expandedInboxResponses[message.message_id] ? (
                        <div className="mt-3">
                          <div className="rounded-xl border border-cyan-300/20 bg-slate-900/70 p-3">
                            <div className="mb-2">
                              <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-cyan-200">Response View</p>
                            </div>
                            <div className="mb-2 flex justify-end gap-1">
                              <Button
                                size="sm"
                                variant={(inboxPayloadViews[message.message_id] ?? "readable") === "readable" ? "primary" : "secondary"}
                                onClick={() =>
                                  setInboxPayloadViews((prev) => ({
                                    ...prev,
                                    [message.message_id]: "readable",
                                  }))
                                }
                              >
                                Readable
                              </Button>
                              <Button
                                size="sm"
                                variant={(inboxPayloadViews[message.message_id] ?? "readable") === "json" ? "primary" : "secondary"}
                                onClick={() =>
                                  setInboxPayloadViews((prev) => ({
                                    ...prev,
                                    [message.message_id]: "json",
                                  }))
                                }
                              >
                                JSON
                              </Button>
                            </div>
                            {(inboxPayloadViews[message.message_id] ?? "readable") === "json" ? (
                              <pre className="max-h-56 overflow-auto whitespace-pre-wrap break-words text-[11px] leading-5 text-slate-200">
                                {JSON.stringify(message.payload, null, 2)}
                              </pre>
                            ) : (
                              renderReadablePayload(message.payload)
                            )}
                          </div>
                        </div>
                      ) : null}
                    </div>
                  ))}
                  {hasOlderInboxResponses ? (
                    <div className="flex gap-2">
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() => setVisibleInboxResponseCount((prev) => prev + DEFAULT_INBOX_RESPONSE_COUNT)}
                      >
                        Show older
                      </Button>
                      {canHideOlderInboxResponses ? (
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={() => setVisibleInboxResponseCount(DEFAULT_INBOX_RESPONSE_COUNT)}
                        >
                          Hide
                        </Button>
                      ) : null}
                    </div>
                  ) : canHideOlderInboxResponses ? (
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={() => setVisibleInboxResponseCount(DEFAULT_INBOX_RESPONSE_COUNT)}
                    >
                      Hide
                    </Button>
                  ) : null}
                  {visibleInboxResponseMessages.length === 0 ? (
                    <div className="rounded-2xl border border-white/10 bg-white/[0.03] p-3 text-xs text-slate-400">
                      No responses on screen. Send a command or wait for new inbox responses.
                    </div>
                  ) : null}
                </div>
              </Card>
            </div>

            <div className="grid gap-6 xl:grid-cols-2">
              <Card>
                <div className="flex items-center justify-between gap-3">
                  <p className="text-xs font-semibold uppercase tracking-[0.24em] text-cyan-300/80">Integration Activity</p>
                  <div className="flex items-center gap-2">
                    <Button
                      size="sm"
                      variant={integrationActivityView === "current" ? "primary" : "secondary"}
                      onClick={() => setIntegrationActivityView("current")}
                    >
                      Current
                    </Button>
                    <Button
                      size="sm"
                      variant={integrationActivityView === "history" ? "primary" : "secondary"}
                      onClick={() => setIntegrationActivityView("history")}
                    >
                      History
                    </Button>
                    <Button size="sm" variant="secondary" onClick={() => dispatchIntegrations.mutate()} disabled={dispatchIntegrations.isPending}>
                      <Sparkles className="h-4 w-4" /> Send Updates
                    </Button>
                  </div>
                </div>
                <p className="mt-2 text-xs text-slate-400">
                  {integrationActivityView === "current"
                    ? `Showing latest state per finding+integration (${governanceIntegrations.data?.summary.total ?? 0} items).`
                    : `Showing full event history (${governanceIntegrations.data?.history_summary?.total ?? integrationHistoryEvents.length} items).`}
                </p>
                <div className="mt-4 space-y-2">
                  {recentIntegrationEvents.map((event) => (
                    <div key={event.integration_event_id} className="rounded-2xl border border-white/10 bg-white/[0.04] p-3 text-xs text-slate-200">
                      <p className="font-semibold">{event.integration}</p>
                      <p className="mt-1 text-slate-400">{event.event_type} | status: {event.status}</p>
                    </div>
                  ))}
                  {recentIntegrationEvents.length === 0 ? (
                    <div className="rounded-2xl border border-white/10 bg-white/[0.03] p-3 text-xs text-slate-400">
                      No integration events yet. Click Send Updates to queue the first batch.
                    </div>
                  ) : null}
                </div>
              </Card>

              <Card>
                <div className="flex items-center justify-between gap-3">
                  <p className="text-xs font-semibold uppercase tracking-[0.24em] text-cyan-300/80">Snapshots</p>
                  <div className="group relative">
                    <Button
                      size="sm"
                      variant="secondary"
                      aria-label="Save snapshot"
                      onClick={() => createSnapshot.mutate()}
                      disabled={createSnapshot.isPending}
                    >
                      <HardDriveDownload className="h-4 w-4" />
                    </Button>
                    <div
                      className="pointer-events-none absolute bottom-full left-1/2 z-20 mb-2 -translate-x-1/2 whitespace-nowrap rounded-md bg-slate-800 px-2 py-1 text-[11px] text-slate-200 opacity-0 transition-opacity duration-150 group-hover:opacity-100 group-focus-within:opacity-100"
                      role="tooltip"
                    >
                      Save snapshot
                    </div>
                  </div>
                </div>
                <div className="mt-4 space-y-2">
                  {recentSnapshots.map((snapshot) => (
                    <div key={snapshot.snapshot_id} className="flex items-center justify-between rounded-2xl border border-white/10 bg-white/[0.04] p-3 text-xs">
                      <div>
                        <p className="text-slate-200">{snapshot.display_name ?? snapshot.snapshot_name}</p>
                        {snapshot.summary ? <p className="mt-1 text-slate-400">{snapshot.summary}</p> : null}
                        {snapshot.latest_signal ? <p className="mt-1 text-slate-500">{snapshot.latest_signal}</p> : null}
                        <p className="mt-1 text-slate-500">{new Date(snapshot.created_at).toLocaleString()}</p>
                      </div>
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() => restoreSnapshot.mutate(snapshot.snapshot_id)}
                        disabled={restoreSnapshot.isPending}
                      >
                        Restore
                      </Button>
                    </div>
                  ))}
                </div>
              </Card>
            </div>

            <Card>
              <p className="text-xs font-semibold uppercase tracking-[0.24em] text-cyan-300/80">System Performance And Quality</p>
              <div className="mt-4 grid gap-3 md:grid-cols-3">
                <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-3">
                  <p className="text-xs text-slate-400">Trace records</p>
                  <p className="mt-1 text-lg font-semibold text-white">{governanceTraces.data?.summary.total_spans ?? 0}</p>
                </div>
                <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-3">
                  <p className="text-xs text-slate-400">Quality grade</p>
                  <p className="mt-1 text-lg font-semibold text-white">{governanceEvals.data?.summary.grade ?? "-"}</p>
                </div>
                <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-3">
                  <p className="text-xs text-slate-400">Precision score</p>
                  <p className="mt-1 text-lg font-semibold text-white">{governanceEvals.data?.metrics.precision_proxy ?? 0}</p>
                </div>
              </div>
            </Card>
          </div>
        ) : null}

        {findings.isError || roi.isError || audit.isError ? (
          <Card className="border-rose-300/20 bg-rose-950/20 text-rose-100">
            One or more API calls failed. Confirm the backend URL in NEXT_PUBLIC_API_BASE_URL and ensure FINOPS_CORS_ORIGINS allows this frontend domain.
          </Card>
        ) : null}
      </div>

      <ApprovalDialog
        record={selectedFinding}
        insight={findingInsight.data}
        insightLoading={findingInsight.isFetching}
        open={Boolean(selectedFinding)}
        onOpenChange={(value) => !value && setSelectedFinding(null)}
        busy={busy}
        onApprove={() => selectedFinding && approve.mutate(selectedFinding.finding.finding_id)}
        onReject={() => selectedFinding && reject.mutate(selectedFinding.finding.finding_id)}
      />
    </main>
  );
}
