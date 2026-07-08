"use client";

import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bot, BrainCircuit, Boxes, ShieldCheck, Sparkles, Workflow } from "lucide-react";
import { toast } from "sonner";
import { finopsApi } from "@/lib/api";
import type { FindingRecord } from "@/lib/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { formatCurrency, titleCase } from "@/lib/utils";

type InnovationConsoleProps = {
  findings: FindingRecord[];
  selectedFindingId?: string;
  onRefreshCore: () => Promise<void>;
};

type ConsoleTab = "overview" | "actions" | "learning" | "operations";

const innovationQueryKeys = [
  "innovation-feasibility",
  "innovation-mock",
  "innovation-narrative",
  "innovation-confidence",
  "innovation-clusters",
  "innovation-memory",
  "innovation-inbox",
  "innovation-traces",
  "innovation-evals",
  "innovation-snapshots",
] as const;

export function InnovationConsole({ findings, selectedFindingId, onRefreshCore }: InnovationConsoleProps) {
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState<ConsoleTab>("overview");
  const [command, setCommand] = useState("show top 5 risky findings this week");
  const [teamName, setTeamName] = useState("Retail Delivery");
  const [forceHitl, setForceHitl] = useState(true);
  const [policyConfig, setPolicyConfig] = useState({
    action_auto_enabled: true,
    auto_remediate_max_monthly_waste: 2500,
    hitl_monthly_waste_threshold: 4500,
    force_hitl_teams: ["Retail Delivery"],
    limit: 120,
  });

  const feasibility = useQuery({ queryKey: ["innovation-feasibility"], queryFn: finopsApi.innovationFeasibility });
  const mockIntegrations = useQuery({ queryKey: ["innovation-mock"], queryFn: finopsApi.mockIntegrations });
  const narrative = useQuery({ queryKey: ["innovation-narrative"], queryFn: finopsApi.executiveNarrative });
  const confidence = useQuery({ queryKey: ["innovation-confidence"], queryFn: finopsApi.savingsConfidence });
  const clusters = useQuery({ queryKey: ["innovation-clusters"], queryFn: finopsApi.rootCauseClusters });
  const memory = useQuery({ queryKey: ["innovation-memory"], queryFn: finopsApi.memoryOverview });
  const inbox = useQuery({ queryKey: ["innovation-inbox"], queryFn: finopsApi.inboxMessages, refetchInterval: 20000 });
  const traces = useQuery({ queryKey: ["innovation-traces"], queryFn: finopsApi.traceObservability });
  const evals = useQuery({ queryKey: ["innovation-evals"], queryFn: finopsApi.qualityEvals });
  const snapshots = useQuery({ queryKey: ["innovation-snapshots"], queryFn: finopsApi.snapshots });
  const evidencePack = useQuery({
    queryKey: ["innovation-evidence", selectedFindingId],
    queryFn: () => finopsApi.evidencePack(selectedFindingId!),
    enabled: Boolean(selectedFindingId),
  });

  const refreshInnovation = async () => {
    await Promise.all(innovationQueryKeys.map((key) => queryClient.invalidateQueries({ queryKey: [key] })));
  };

  const runAutopilot = useMutation({
    mutationFn: () =>
      finopsApi.runAutopilot({
        scenario_id: "full-enterprise-cost-war-room",
        reset_before_run: true,
        seed: 7,
        approve_top: 1,
        reject_next: 1,
      }),
    onSuccess: async (data) => {
      toast.success("AI auto workflow finished", {
        description: `${data.events_processed} events processed. ${data.approved_findings.length} approved, ${data.rejected_findings.length} rejected.`,
      });
      await Promise.all([refreshInnovation(), onRefreshCore()]);
    },
    onError: (error: Error) => toast.error("Auto workflow failed", { description: error.message }),
  });

  const dispatchMock = useMutation({
    mutationFn: () => finopsApi.dispatchMockIntegrations({ integrations: ["slack", "jira", "aws_cost_explorer"], limit: 5 }),
    onSuccess: async (data) => {
      toast.success("Integration updates processed", {
        description: `${data.dispatched_count} created, ${data.skipped_count} skipped.`,
      });
      await refreshInnovation();
    },
    onError: (error: Error) => toast.error("Could not send updates", { description: error.message }),
  });

  const policyPreview = useMutation({
    mutationFn: () => finopsApi.policySandboxPreview(policyConfig),
    onError: (error: Error) => toast.error("Could not preview policy impact", { description: error.message }),
  });

  const sendCommand = useMutation({
    mutationFn: () => finopsApi.sendInboxCommand(command),
    onSuccess: async () => {
      toast.success("Message sent to AI Ops Console");
      await refreshInnovation();
    },
    onError: (error: Error) => toast.error("Message failed", { description: error.message }),
  });

  const savePreference = useMutation({
    mutationFn: () =>
      finopsApi.saveMemoryPreference({
        team: teamName,
        preference: {
          force_hitl: forceHitl,
          prefer_chatops_channel: "finops-war-room",
          routing_mode: forceHitl ? "manual_approval" : "balanced",
        },
      }),
    onSuccess: async () => {
      toast.success("Team rule saved");
      await refreshInnovation();
    },
    onError: (error: Error) => toast.error("Could not save team rule", { description: error.message }),
  });

  const createSnapshot = useMutation({
    mutationFn: () => finopsApi.createSnapshot(),
    onSuccess: async (data) => {
      toast.success("State snapshot saved", { description: data.snapshot_name });
      await refreshInnovation();
    },
    onError: (error: Error) => toast.error("Snapshot failed", { description: error.message }),
  });

  const restoreSnapshot = useMutation({
    mutationFn: (snapshotId: string) => finopsApi.restoreSnapshot(snapshotId),
    onSuccess: async () => {
      toast.success("State snapshot restored");
      await Promise.all([refreshInnovation(), onRefreshCore()]);
    },
    onError: (error: Error) => toast.error("Restore failed", { description: error.message }),
  });

  const clusterCards = useMemo(() => (clusters.data?.clusters ?? []).slice(0, 4), [clusters.data?.clusters]);
  const policyPreviewRows = (policyPreview.data?.previews ?? []).slice(0, 5);
  const evidenceJson = evidencePack.data ? JSON.stringify(evidencePack.data, null, 2) : null;
  const recentMessages = (inbox.data?.messages ?? []).slice(0, 6);
  const recentSnapshots = (snapshots.data?.snapshots ?? []).slice(0, 4);
  const recentIntegrationEvents = (mockIntegrations.data?.current_events ?? mockIntegrations.data?.events ?? []).slice(0, 6);

  return (
    <section className="space-y-4">
      <Card>
        <CardHeader eyebrow="ai workspace" title="Agentic AI workspace">
          <Badge tone={feasibility.data?.possible_without_auth_changes ? "emerald" : "rose"}>
            {feasibility.data?.possible_without_auth_changes ? "Configuration looks good" : "Configuration needs attention"}
          </Badge>
        </CardHeader>
        <p className="text-sm text-slate-300">
          Use this section to automate actions, test policy changes, review learning signals, and manage system operations in one place.
        </p>

        <div className="mt-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-3">
            <p className="text-xs text-slate-400">Findings in queue</p>
            <p className="mt-1 text-lg font-semibold text-white">{findings.length}</p>
          </div>
          <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-3">
            <p className="text-xs text-slate-400">Expected monthly savings</p>
            <p className="mt-1 text-lg font-semibold text-white">{formatCurrency(confidence.data?.estimated_monthly_base ?? 0)}</p>
          </div>
          <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-3">
            <p className="text-xs text-slate-400">Integration signals</p>
            <p className="mt-1 text-lg font-semibold text-white">{mockIntegrations.data?.summary.total ?? 0}</p>
          </div>
          <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-3">
            <p className="text-xs text-slate-400">Current quality grade</p>
            <p className="mt-1 text-lg font-semibold text-white">{evals.data?.summary.grade ?? "-"}</p>
          </div>
        </div>

        <div className="mt-4 flex flex-wrap gap-2">
          <Button size="sm" onClick={() => runAutopilot.mutate()} disabled={runAutopilot.isPending}>
            <Workflow className="h-4 w-4" /> Run AI Auto Workflow
          </Button>
          <Button size="sm" variant="secondary" onClick={() => dispatchMock.mutate()} disabled={dispatchMock.isPending}>
            <Sparkles className="h-4 w-4" /> Send Integration Updates
          </Button>
          <Button size="sm" variant="secondary" onClick={() => createSnapshot.mutate()} disabled={createSnapshot.isPending}>
            <Boxes className="h-4 w-4" /> Save Current State
          </Button>
        </div>
      </Card>

      <Card className="p-3">
        <div className="flex flex-wrap gap-2">
          <Button variant={activeTab === "overview" ? "primary" : "secondary"} size="sm" onClick={() => setActiveTab("overview")}>
            Overview
          </Button>
          <Button variant={activeTab === "actions" ? "primary" : "secondary"} size="sm" onClick={() => setActiveTab("actions")}>
            Actions
          </Button>
          <Button variant={activeTab === "learning" ? "primary" : "secondary"} size="sm" onClick={() => setActiveTab("learning")}>
            Learning
          </Button>
          <Button variant={activeTab === "operations" ? "primary" : "secondary"} size="sm" onClick={() => setActiveTab("operations")}>
            Operations
          </Button>
        </div>
      </Card>

      {activeTab === "overview" ? (
        <div className="grid gap-6 xl:grid-cols-2">
          <Card>
            <CardHeader eyebrow="summary" title="Simple business summary" />
            <p className="text-sm font-medium text-cyan-100">{narrative.data?.headline ?? "Loading summary..."}</p>
            <p className="mt-2 text-sm leading-6 text-slate-300">{narrative.data?.summary}</p>
            <div className="mt-4 space-y-2">
              {(narrative.data?.highlights ?? []).slice(0, 3).map((highlight) => (
                <div key={highlight.finding_id} className="rounded-2xl border border-white/10 bg-white/[0.04] p-3 text-sm text-slate-200">
                  {highlight.title} | Impact {highlight.impact_score} | {formatCurrency(highlight.estimated_monthly_waste)}
                </div>
              ))}
            </div>
          </Card>

          <Card>
            <CardHeader eyebrow="savings outlook" title="Best, expected, and cautious savings view">
              <Badge tone="cyan">{Math.round((confidence.data?.confidence_index ?? 0) * 100)}% confidence</Badge>
            </CardHeader>
            <div className="grid grid-cols-3 gap-3 text-sm">
              <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-3">
                <p className="text-slate-400">Cautious</p>
                <p className="mt-1 font-semibold text-white">{formatCurrency(confidence.data?.worst_case_monthly ?? 0)}</p>
              </div>
              <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-3">
                <p className="text-slate-400">Expected</p>
                <p className="mt-1 font-semibold text-white">{formatCurrency(confidence.data?.estimated_monthly_base ?? 0)}</p>
              </div>
              <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-3">
                <p className="text-slate-400">Best</p>
                <p className="mt-1 font-semibold text-white">{formatCurrency(confidence.data?.best_case_monthly ?? 0)}</p>
              </div>
            </div>
            <p className="mt-4 text-xs text-slate-400">
              Outcomes tracked: {confidence.data?.outcomes_tracked ?? 0} | Realization ratio: {confidence.data?.calibration_ratio ?? 0}
            </p>
          </Card>

          <Card className="xl:col-span-2">
            <CardHeader eyebrow="grouped findings" title="Where most savings are concentrated" />
            <div className="grid gap-3 md:grid-cols-2">
              {clusterCards.map((cluster) => (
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

      {activeTab === "actions" ? (
        <div className="grid gap-6 xl:grid-cols-2">
          <Card>
            <CardHeader eyebrow="policy test" title="See how rule changes would affect decisions">
              <Button size="sm" variant="secondary" onClick={() => policyPreview.mutate()} disabled={policyPreview.isPending}>
                <ShieldCheck className="h-4 w-4" /> Preview Decision Changes
              </Button>
            </CardHeader>

            <div className="grid gap-3 md:grid-cols-2">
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
                Max monthly savings for auto-fix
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
                Send to human review above this amount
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
                {policyPreview.data.changed_count} out of {policyPreview.data.total} findings would take a different next step.
              </p>
            ) : null}
            <div className="mt-3 space-y-2">
              {policyPreviewRows.map((preview) => (
                <div key={preview.finding_id} className="rounded-2xl border border-white/10 bg-white/[0.04] p-3 text-xs text-slate-200">
                  {preview.title} | {preview.current_action_type} {"->"} {preview.sandbox_action_type}
                </div>
              ))}
            </div>
          </Card>

          <Card>
            <CardHeader eyebrow="ai ops console" title="Ask for insights in plain language">
              <Bot className="h-5 w-5 text-violet-200" />
            </CardHeader>
            <div className="flex gap-2">
              <input
                className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-sm text-slate-100"
                value={command}
                onChange={(event) => setCommand(event.target.value)}
                placeholder="show top 5 risky findings this week"
              />
              <Button size="sm" onClick={() => sendCommand.mutate()} disabled={sendCommand.isPending}>
                Send
              </Button>
            </div>
            <div className="mt-4 space-y-2">
              {recentMessages.map((message) => (
                <div key={message.message_id} className="rounded-2xl border border-white/10 bg-white/[0.04] p-3 text-xs">
                  <p className="text-slate-200">
                    <span className="font-semibold">{message.sender}</span> [{titleCase(message.message_type)}]
                  </p>
                  <p className="mt-1 text-slate-400">{message.content}</p>
                </div>
              ))}
            </div>
          </Card>

          <Card className="xl:col-span-2">
            <CardHeader eyebrow="evidence export" title="Selected finding details for sharing and review" />
            <p className="text-xs text-slate-400">
              Current target: {selectedFindingId ?? "Select a finding in the table above to load full details."}
            </p>
            {evidenceJson ? (
              <pre className="mt-3 max-h-60 overflow-auto rounded-2xl bg-slate-900/70 p-3 text-xs leading-5 text-slate-300">{evidenceJson}</pre>
            ) : (
              <div className="mt-3 rounded-2xl border border-white/10 bg-white/[0.03] p-4 text-sm text-slate-400">
                No finding selected yet.
              </div>
            )}
          </Card>
        </div>
      ) : null}

      {activeTab === "learning" ? (
        <div className="grid gap-6 xl:grid-cols-2">
          <Card>
            <CardHeader eyebrow="memory" title="What the AI is learning over time">
              <BrainCircuit className="h-5 w-5 text-cyan-200" />
            </CardHeader>
            <p className="text-sm text-slate-300">
              Learning records: {memory.data?.summary.episodes_count ?? 0} | Team rules: {memory.data?.summary.team_preferences_count ?? 0} | Success rate:{" "}
              {Math.round((memory.data?.summary.action_success_rate ?? 0) * 100)}%
            </p>
            <div className="mt-3 grid gap-3 md:grid-cols-[1fr_auto_auto]">
              <input
                className="rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-sm text-slate-100"
                value={teamName}
                onChange={(event) => setTeamName(event.target.value)}
                placeholder="Team name"
              />
              <button
                className="rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-sm text-slate-200"
                onClick={() => setForceHitl((value) => !value)}
                type="button"
              >
                human review required: {forceHitl ? "yes" : "no"}
              </button>
              <Button size="sm" variant="secondary" onClick={() => savePreference.mutate()} disabled={savePreference.isPending}>
                Save Team Rule
              </Button>
            </div>
            <div className="mt-4 space-y-2">
              {(memory.data?.team_preferences ?? []).slice(0, 4).map((item) => (
                <div key={item.team} className="rounded-2xl border border-white/10 bg-white/[0.04] p-3 text-xs text-slate-200">
                  {item.team}: {JSON.stringify(item.preference)}
                </div>
              ))}
            </div>
          </Card>

          <Card>
            <CardHeader eyebrow="quality score" title="How trustworthy current results are">
              <Badge tone="violet">Grade {evals.data?.summary.grade ?? "-"}</Badge>
            </CardHeader>
            <div className="grid grid-cols-2 gap-2 text-xs text-slate-200">
              <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-3">Precision score: {evals.data?.metrics.precision_proxy ?? 0}</div>
              <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-3">False positive rate: {evals.data?.metrics.false_positive_rate ?? 0}</div>
              <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-3">Action success rate: {evals.data?.metrics.action_success_rate ?? 0}</div>
              <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-3">Calibration error: {evals.data?.metrics.calibration_error ?? 0}</div>
            </div>
            <p className="mt-4 text-xs text-slate-400">
              These scores update as more approvals, rejections, and outcomes are recorded.
            </p>
          </Card>
        </div>
      ) : null}

      {activeTab === "operations" ? (
        <div className="grid gap-6 xl:grid-cols-2">
          <Card>
            <CardHeader eyebrow="system traces" title="Where time is spent in the pipeline" />
            <p className="text-sm text-slate-300">Total trace records: {traces.data?.summary.total_spans ?? 0}</p>
            <div className="mt-3 grid gap-2">
              {Object.entries(traces.data?.summary.by_component ?? {}).map(([component, stats]) => (
                <div key={component} className="rounded-2xl border border-white/10 bg-white/[0.04] p-3 text-xs text-slate-200">
                  {component}: {stats.count} runs | average {stats.avg_duration_ms}ms | highest {stats.max_duration_ms}ms
                </div>
              ))}
            </div>
          </Card>

          <Card>
            <CardHeader eyebrow="state snapshots" title="Save and restore dashboard state quickly">
              <Badge tone="cyan">{recentSnapshots.length} recent</Badge>
            </CardHeader>
            <div className="space-y-2">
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

          <Card className="xl:col-span-2">
            <CardHeader eyebrow="integration activity" title="Recent outbound integration updates" />
            <div className="grid gap-2 md:grid-cols-2">
              {recentIntegrationEvents.map((event) => (
                <div key={event.integration_event_id} className="rounded-2xl border border-white/10 bg-white/[0.04] p-3 text-xs text-slate-200">
                  <p className="font-semibold">{event.integration}</p>
                  <p className="mt-1 text-slate-400">
                    {event.event_type} | status: {event.status}
                  </p>
                </div>
              ))}
            </div>
          </Card>
        </div>
      ) : null}
    </section>
  );
}
