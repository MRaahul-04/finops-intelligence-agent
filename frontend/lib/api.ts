import type {
  AuditTimelineResponse,
  AutopilotResponse,
  EvalQualityResponse,
  EvidencePackResponse,
  ExecutiveNarrativeResponse,
  FindingInsightResponse,
  FindingRecord,
  InboxCommandResponse,
  InboxMessagesResponse,
  InnovationFeasibilityResponse,
  MemoryOverviewResponse,
  MockIntegrationDispatchResponse,
  MockIntegrationsResponse,
  PolicySandboxPreviewResponse,
  RoiMetrics,
  RootCauseClustersResponse,
  SavingsConfidenceResponse,
  ScenarioDefinition,
  ScenarioRunResponse,
  SnapshotsResponse,
  TraceObservabilityResponse,
} from "@/lib/types";

const LOCAL_API_BASE_URL = "http://localhost:8000";
const PROXY_API_BASE_URL = "/finops-api";

function trimTrailingSlash(value: string): string {
  return value.replace(/\/+$/, "");
}

function resolveApiBaseUrl(): string {
  const configured = process.env.NEXT_PUBLIC_API_BASE_URL?.trim();
  if (typeof window !== "undefined") {
    if (!configured) {
      return PROXY_API_BASE_URL;
    }
    if (configured.startsWith("/")) {
      return trimTrailingSlash(configured);
    }
    // Browser calls use same-origin proxy to avoid cross-origin preflight issues.
    return PROXY_API_BASE_URL;
  }

  return configured ? trimTrailingSlash(configured) : LOCAL_API_BASE_URL;
}

export const API_BASE_URL = resolveApiBaseUrl();

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers ?? {});
  const method = (init?.method ?? "GET").toUpperCase();
  const hasBody = init?.body !== undefined && init?.body !== null;
  if (hasBody && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers,
    cache: "no-store",
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Request failed: ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export const finopsApi = {
  health: () => requestJson<{ status: string }>("/healthz"),
  readiness: () => requestJson<{ status: string }>("/readyz"),
  roi: () => requestJson<RoiMetrics>("/api/v1/metrics/roi"),
  findings: () => requestJson<FindingRecord[]>("/api/v1/findings?limit=200"),
  findingInsight: (findingId: string) => requestJson<FindingInsightResponse>(`/api/v1/findings/${findingId}/insight`),
  audit: () => requestJson<AuditTimelineResponse>("/api/v1/audit/events?limit=200"),
  scenarios: () => requestJson<ScenarioDefinition[]>("/api/v1/simulator/scenarios"),
  runScenario: (scenarioId: string, resetBeforeRun = true) =>
    requestJson<ScenarioRunResponse>("/api/v1/simulator/execute", {
      method: "POST",
      body: JSON.stringify({ scenario_id: scenarioId, reset_before_run: resetBeforeRun, actor: "agentic.operator@finops.ai" }),
    }),
  reset: () => requestJson<{ status: string; message: string }>("/api/v1/simulator/reset", { method: "POST" }),
  approve: (findingId: string) =>
    requestJson("/api/v1/findings/" + findingId + "/approve", {
      method: "POST",
      body: JSON.stringify({ approver: "finops.lead@example.com", comment: "Approved from Agentic Operations Console." }),
    }),
  reject: (findingId: string) =>
    requestJson<FindingRecord>("/api/v1/findings/" + findingId + "/reject", {
      method: "POST",
      body: JSON.stringify({ rejected_by: "engineering.owner@example.com", reason: "Rejected from Agentic Operations Console." }),
    }),
  innovationFeasibility: () => requestJson<InnovationFeasibilityResponse>("/api/v1/innovation/feasibility"),
  mockIntegrations: () => requestJson<MockIntegrationsResponse>("/api/v1/innovation/mock-integrations?limit=200"),
  dispatchMockIntegrations: (payload: { integrations: string[]; limit: number }) =>
    requestJson<MockIntegrationDispatchResponse>("/api/v1/innovation/mock-integrations/dispatch", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  runAutopilot: (payload?: Partial<{ scenario_id: string; reset_before_run: boolean; seed: number; approve_top: number; reject_next: number }>) =>
    requestJson<AutopilotResponse>("/api/v1/innovation/autopilot/run", {
      method: "POST",
      body: JSON.stringify({
        scenario_id: payload?.scenario_id ?? "full-enterprise-cost-war-room",
        reset_before_run: payload?.reset_before_run ?? true,
        seed: payload?.seed ?? 7,
        approve_top: payload?.approve_top ?? 1,
        reject_next: payload?.reject_next ?? 1,
      }),
    }),
  executiveNarrative: () => requestJson<ExecutiveNarrativeResponse>("/api/v1/innovation/executive-narrative"),
  policySandboxPreview: (payload: {
    action_auto_enabled: boolean;
    auto_remediate_max_monthly_waste: number;
    hitl_monthly_waste_threshold: number;
    force_hitl_teams: string[];
    limit: number;
  }) =>
    requestJson<PolicySandboxPreviewResponse>("/api/v1/innovation/policy-sandbox/preview", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  savingsConfidence: () => requestJson<SavingsConfidenceResponse>("/api/v1/innovation/savings-confidence"),
  rootCauseClusters: () => requestJson<RootCauseClustersResponse>("/api/v1/innovation/root-cause-clusters?limit=300"),
  evidencePack: (findingId: string) => requestJson<EvidencePackResponse>(`/api/v1/innovation/evidence-pack/${findingId}`),
  memoryOverview: () => requestJson<MemoryOverviewResponse>("/api/v1/innovation/memory/overview?limit=120"),
  saveMemoryPreference: (payload: { team: string; preference: Record<string, unknown> }) =>
    requestJson<{ status: string }>("/api/v1/innovation/memory/preferences", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  inboxMessages: () => requestJson<InboxMessagesResponse>("/api/v1/innovation/inbox/messages?limit=120"),
  sendInboxCommand: (command: string) =>
    requestJson<InboxCommandResponse>("/api/v1/innovation/inbox/command", {
      method: "POST",
      body: JSON.stringify({ command }),
    }),
  traceObservability: () => requestJson<TraceObservabilityResponse>("/api/v1/innovation/observability/traces?limit=500"),
  qualityEvals: () => requestJson<EvalQualityResponse>("/api/v1/innovation/evals/quality"),
  createSnapshot: (snapshotName?: string) =>
    requestJson<{ status: string; snapshot_id: string; snapshot_name: string }>("/api/v1/innovation/snapshots", {
      method: "POST",
      body: JSON.stringify(snapshotName ? { snapshot_name: snapshotName } : {}),
    }),
  snapshots: () => requestJson<SnapshotsResponse>("/api/v1/innovation/snapshots?limit=30"),
  restoreSnapshot: (snapshotId: string) =>
    requestJson<{ status: string; snapshot_id: string }>(`/api/v1/innovation/snapshots/${snapshotId}/restore`, {
      method: "POST",
    }),
};
