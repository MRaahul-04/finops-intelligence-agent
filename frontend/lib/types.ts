export type FindingStatus = "open" | "approved" | "rejected" | "remediated" | "ignored";
export type ActionType = "autonomous" | "soft_escalation" | "human_in_the_loop";

export type RoiMetrics = {
  findings_count: number;
  open_findings_count: number;
  estimated_monthly_savings: number;
  estimated_annual_savings: number;
  autonomous_candidates: number;
  soft_escalation_candidates: number;
  hitl_candidates: number;
  realized_monthly_savings: number;
  realization_note: string;
};

export type Finding = {
  finding_id: string;
  event_id: string;
  agent_name: string;
  finding_type: string;
  title: string;
  description: string;
  resource_id?: string | null;
  team?: string | null;
  project?: string | null;
  service?: string | null;
  environment?: string | null;
  estimated_monthly_waste: number;
  confidence: number;
  severity: "low" | "medium" | "high" | "critical";
  recommended_action: string;
  reversible: boolean;
  requires_approval: boolean;
  evidence: Record<string, unknown>;
  created_at: string;
  status: FindingStatus;
};

export type ActionDecision = {
  action_id: string;
  finding_id: string;
  action_type: ActionType;
  status: string;
  reason: string;
  next_step: string;
  remediation_command?: string | null;
  risk_notes: string[];
  created_at: string;
  metadata: Record<string, unknown>;
};

export type FindingRecord = {
  finding: Finding;
  impact_score: number;
  impact_rationale: string;
  action_decision: ActionDecision;
};

export type AuditEvent = {
  audit_id: string;
  event_type: string;
  actor: string;
  entity_type: string;
  entity_id: string;
  severity: "info" | "warning" | "high" | "critical";
  message: string;
  trace_id?: string | null;
  metadata: Record<string, unknown>;
  created_at: string;
};

export type AuditSummary = {
  total_events: number;
  approvals: number;
  rejections: number;
  remediations: number;
  decisions: number;
  simulator_runs: number;
  high_risk_events: number;
  last_activity_at?: string | null;
};

export type AuditTimelineResponse = {
  events: AuditEvent[];
  summary: AuditSummary;
};

export type ScenarioDefinition = {
  scenario_id: string;
  name: string;
  summary: string;
  business_unit: string;
  risk_level: "low" | "medium" | "high" | "critical";
  estimated_duration_seconds: number;
  narrative_steps: string[];
  events: Array<Record<string, unknown>>;
};

export type ScenarioRunResponse = {
  scenario_id: string;
  scenario_name: string;
  status: "completed";
  narrative_steps: string[];
  events_count: number;
  findings_count: number;
  seed?: number | null;
  roi: RoiMetrics;
};

export type FindingInsightResponse = {
  finding_id: string;
  summary: string;
  risk_level: "low" | "medium" | "high" | "critical";
  decision_status: string;
  flaw_signals: string[];
  recommended_next_actions: string[];
  memory_enabled: boolean;
  related_memory_count: number;
  related_memory: Array<Record<string, unknown>>;
  similar_findings: FindingRecord[];
  audit_events: AuditEvent[];
  record: FindingRecord;
  action?: ActionDecision | null;
};

export type InnovationFeasibilityResponse = {
  possible_without_auth_changes: boolean;
  notes: string;
  items: Record<string, string>;
};

export type MockIntegrationEvent = {
  integration_event_id: string;
  integration: string;
  event_type: string;
  status: string;
  finding_id?: string | null;
  payload: Record<string, unknown>;
  created_at: string;
};

export type MockIntegrationSummary = {
  total: number;
  by_integration: Record<string, number>;
  by_status: Record<string, number>;
};

export type MockIntegrationsResponse = {
  events: MockIntegrationEvent[]; // current state view (deduped)
  current_events?: MockIntegrationEvent[];
  history_events?: MockIntegrationEvent[];
  summary: MockIntegrationSummary;
  history_summary?: MockIntegrationSummary;
};

export type MockIntegrationDispatchResponse = {
  status: string;
  dispatched_count: number;
  skipped_count: number;
  total_considered: number;
  events: Array<{ integration_event_id: string; integration: string; payload: Record<string, unknown> }>;
  skipped: Array<{ integration: string; finding_id: string; reason: string; existing_integration_event_id?: string }>;
};

export type ExecutiveNarrativeResponse = {
  headline: string;
  summary: string;
  highlights: Array<{
    finding_id: string;
    title: string;
    impact_score: number;
    estimated_monthly_waste: number;
    action_type?: string;
  }>;
  next_actions: string[];
};

export type AutopilotResponse = {
  status: string;
  scenario_id: string;
  seed: number;
  events_processed: number;
  approved_findings: string[];
  rejected_findings: string[];
  snapshot_id: string;
  narrative: ExecutiveNarrativeResponse;
  roi: RoiMetrics;
};

export type PolicySandboxPreviewResponse = {
  changed_count: number;
  total: number;
  sandbox_settings: Record<string, unknown>;
  previews: Array<{
    finding_id: string;
    title: string;
    impact_score: number;
    team?: string | null;
    current_action_type?: string;
    sandbox_action_type?: string;
    changed: boolean;
    reason: string;
    policy_checks: Array<Record<string, unknown>>;
  }>;
};

export type SavingsConfidenceResponse = {
  estimated_monthly_base: number;
  best_case_monthly: number;
  worst_case_monthly: number;
  confidence_index: number;
  calibration_ratio: number;
  outcomes_tracked: number;
  calibration_by_finding_type: Record<string, { predicted: number; realized: number; count: number }>;
};

export type RootCauseClustersResponse = {
  clusters: Array<{
    cluster_id: string;
    label: string;
    findings_count: number;
    estimated_monthly_waste: number;
    avg_impact_score: number;
    finding_ids: string[];
  }>;
  total_clusters: number;
};

export type EvidencePackResponse = {
  finding_id: string;
  exported_at: string;
  record: FindingRecord;
  action?: ActionDecision | null;
  policy_checks: Array<Record<string, unknown>>;
  audit_events: AuditEvent[];
  related_memory: Array<Record<string, unknown>>;
  roi_outcome?: Record<string, unknown> | null;
};

export type MemoryOverviewResponse = {
  episodes: Array<Record<string, unknown>>;
  team_preferences: Array<{ team: string; updated_at: string; preference: Record<string, unknown> }>;
  summary: {
    episodes_count: number;
    team_preferences_count: number;
    action_success_rate: number;
  };
};

export type InboxMessagesResponse = {
  messages: Array<{
    message_id: string;
    channel: string;
    sender: string;
    message_type: string;
    content: string;
    payload: Record<string, unknown>;
    created_at: string;
  }>;
};

export type InboxCommandResponse = {
  status: string;
  command_message_id: string;
  response_message_id: string;
  response: Record<string, unknown>;
};

export type TraceObservabilityResponse = {
  spans: Array<Record<string, unknown>>;
  summary: {
    total_spans: number;
    by_component: Record<string, { count: number; avg_duration_ms: number; max_duration_ms: number }>;
  };
};

export type EvalQualityResponse = {
  summary: {
    grade: string;
    total_findings: number;
    approved_or_remediated: number;
    rejected: number;
  };
  metrics: {
    precision_proxy: number;
    false_positive_rate: number;
    action_success_rate: number;
    calibration_error: number;
  };
};

export type SnapshotsResponse = {
  snapshots: Array<{
    snapshot_id: string;
    snapshot_name: string;
    display_name?: string;
    activity_type?: string;
    activity_label?: string;
    summary?: string;
    latest_signal?: string;
    counts?: {
      findings: number;
      decisions: number;
      integration_updates: number;
      inbox_messages: number;
      trace_records: number;
    };
    created_at: string;
  }>;
};
