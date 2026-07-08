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
const ACTION_PROXY_BASE_URL = "/finops-action";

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

async function requestActionJson<T>(action: string, payload?: unknown): Promise<T> {
  const search = new URLSearchParams();
  if (payload !== undefined) {
    search.set("payload", JSON.stringify(payload));
  }

  const response = await fetch(`${ACTION_PROXY_BASE_URL}/${action}?${search.toString()}`, {
    method: "GET",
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
    requestActionJson<ScenarioRunResponse>("run-scenario", {
      scenario_id: scenarioId,
      reset_before_run: resetBeforeRun,
      actor: "agentic.operator@finops.ai",
    }),
  reset: () => requestActionJson<{ status: string; message: string }>("reset-simulator", {}),
  approve: (findingId: string) => requestActionJson("approve-finding", { finding_id: findingId }),
  reject: (findingId: string) => requestActionJson<FindingRecord>("reject-finding", { finding_id: findingId }),
  innovationFeasibility: () => requestJson<InnovationFeasibilityResponse>("/api/v1/innovation/feasibility"),
  mockIntegrations: () => requestJson<MockIntegrationsResponse>("/api/v1/innovation/mock-integrations?limit=200"),
  dispatchMockIntegrations: (payload: { integrations: string[]; limit: number }) =>
    requestActionJson<MockIntegrationDispatchResponse>("dispatch-mock-integrations", payload),
  runAutopilot: (payload?: Partial<{ scenario_id: string; reset_before_run: boolean; seed: number; approve_top: number; reject_next: number }>) =>
    requestActionJson<AutopilotResponse>("run-autopilot", {
      scenario_id: payload?.scenario_id ?? "full-enterprise-cost-war-room",
      reset_before_run: payload?.reset_before_run ?? true,
      seed: payload?.seed ?? 7,
      approve_top: payload?.approve_top ?? 1,
      reject_next: payload?.reject_next ?? 1,
    }),
  executiveNarrative: () => requestJson<ExecutiveNarrativeResponse>("/api/v1/innovation/executive-narrative"),
  policySandboxPreview: (payload: {
    action_auto_enabled: boolean;
    auto_remediate_max_monthly_waste: number;
    hitl_monthly_waste_threshold: number;
    force_hitl_teams: string[];
    limit: number;
  }) => requestActionJson<PolicySandboxPreviewResponse>("policy-sandbox-preview", payload),
  savingsConfidence: () => requestJson<SavingsConfidenceResponse>("/api/v1/innovation/savings-confidence"),
  rootCauseClusters: () => requestJson<RootCauseClustersResponse>("/api/v1/innovation/root-cause-clusters?limit=300"),
  evidencePack: (findingId: string) => requestJson<EvidencePackResponse>(`/api/v1/innovation/evidence-pack/${findingId}`),
  memoryOverview: () => requestJson<MemoryOverviewResponse>("/api/v1/innovation/memory/overview?limit=120"),
  saveMemoryPreference: (payload: { team: string; preference: Record<string, unknown> }) =>
    requestActionJson<{ status: string }>("save-memory-preference", payload),
  inboxMessages: () => requestJson<InboxMessagesResponse>("/api/v1/innovation/inbox/messages?limit=120"),
  sendInboxCommand: (command: string) => requestActionJson<InboxCommandResponse>("send-inbox-command", { command }),
  traceObservability: () => requestJson<TraceObservabilityResponse>("/api/v1/innovation/observability/traces?limit=500"),
  qualityEvals: () => requestJson<EvalQualityResponse>("/api/v1/innovation/evals/quality"),
  createSnapshot: (snapshotName?: string) =>
    requestActionJson<{ status: string; snapshot_id: string; snapshot_name: string }>(
      "create-snapshot",
      snapshotName ? { snapshot_name: snapshotName } : {},
    ),
  snapshots: () => requestJson<SnapshotsResponse>("/api/v1/innovation/snapshots?limit=30"),
  restoreSnapshot: (snapshotId: string) => requestActionJson<{ status: string; snapshot_id: string }>("restore-snapshot", { snapshot_id: snapshotId }),
};
