import { NextRequest, NextResponse } from "next/server";

const DEFAULT_BACKEND_URL = "http://localhost:8000";

export const runtime = "nodejs";

type ActionPayload = Record<string, unknown>;

function trimTrailingSlash(value: string): string {
  return value.replace(/\/+$/, "");
}

function backendBaseUrl(): string {
  const configured =
    process.env.FINOPS_BACKEND_URL?.trim() ??
    process.env.NEXT_PUBLIC_API_BASE_URL?.trim() ??
    DEFAULT_BACKEND_URL;

  if (!configured.startsWith("http://") && !configured.startsWith("https://")) {
    return DEFAULT_BACKEND_URL;
  }

  return trimTrailingSlash(configured);
}

function parsePayload(request: NextRequest): ActionPayload {
  const raw = request.nextUrl.searchParams.get("payload");
  if (!raw) {
    return {};
  }

  try {
    const parsed = JSON.parse(raw);
    if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
      return parsed as ActionPayload;
    }
  } catch {
    return {};
  }

  return {};
}

function asString(value: unknown, fallback = ""): string {
  return typeof value === "string" && value.trim() ? value : fallback;
}

function asBoolean(value: unknown, fallback: boolean): boolean {
  return typeof value === "boolean" ? value : fallback;
}

function asNumber(value: unknown, fallback: number): number {
  return typeof value === "number" && Number.isFinite(value) ? value : fallback;
}

function asStringArray(value: unknown): string[] {
  if (!Array.isArray(value)) {
    return [];
  }
  return value.filter((item): item is string => typeof item === "string");
}

function actionToRequest(action: string, payload: ActionPayload): { path: string; method: "POST"; body: Record<string, unknown> } | null {
  switch (action) {
    case "run-scenario":
      return {
        path: "/api/v1/simulator/execute",
        method: "POST",
        body: {
          scenario_id: asString(payload.scenario_id, "full-enterprise-cost-war-room"),
          reset_before_run: asBoolean(payload.reset_before_run, true),
          actor: asString(payload.actor, "agentic.operator@finops.ai"),
          seed: payload.seed,
        },
      };
    case "reset-simulator":
      return { path: "/api/v1/simulator/reset", method: "POST", body: {} };
    case "approve-finding":
      return {
        path: `/api/v1/findings/${asString(payload.finding_id)}/approve`,
        method: "POST",
        body: {
          approver: "finops.lead@example.com",
          comment: "Approved from Agentic Operations Console.",
        },
      };
    case "reject-finding":
      return {
        path: `/api/v1/findings/${asString(payload.finding_id)}/reject`,
        method: "POST",
        body: {
          rejected_by: "engineering.owner@example.com",
          reason: "Rejected from Agentic Operations Console.",
        },
      };
    case "dispatch-mock-integrations":
      return {
        path: "/api/v1/innovation/mock-integrations/dispatch",
        method: "POST",
        body: {
          integrations: asStringArray(payload.integrations),
          limit: asNumber(payload.limit, 5),
        },
      };
    case "run-autopilot":
      return {
        path: "/api/v1/innovation/autopilot/run",
        method: "POST",
        body: {
          scenario_id: asString(payload.scenario_id, "full-enterprise-cost-war-room"),
          reset_before_run: asBoolean(payload.reset_before_run, true),
          seed: asNumber(payload.seed, 7),
          approve_top: asNumber(payload.approve_top, 1),
          reject_next: asNumber(payload.reject_next, 1),
        },
      };
    case "policy-sandbox-preview":
      return {
        path: "/api/v1/innovation/policy-sandbox/preview",
        method: "POST",
        body: {
          action_auto_enabled: asBoolean(payload.action_auto_enabled, false),
          auto_remediate_max_monthly_waste: asNumber(payload.auto_remediate_max_monthly_waste, 2500),
          hitl_monthly_waste_threshold: asNumber(payload.hitl_monthly_waste_threshold, 4500),
          force_hitl_teams: asStringArray(payload.force_hitl_teams),
          limit: asNumber(payload.limit, 120),
        },
      };
    case "save-memory-preference":
      return {
        path: "/api/v1/innovation/memory/preferences",
        method: "POST",
        body: {
          team: asString(payload.team),
          preference:
            payload.preference && typeof payload.preference === "object" && !Array.isArray(payload.preference)
              ? payload.preference
              : {},
        },
      };
    case "send-inbox-command":
      return {
        path: "/api/v1/innovation/inbox/command",
        method: "POST",
        body: {
          command: asString(payload.command),
        },
      };
    case "create-snapshot":
      return {
        path: "/api/v1/innovation/snapshots",
        method: "POST",
        body: asString(payload.snapshot_name) ? { snapshot_name: asString(payload.snapshot_name) } : {},
      };
    case "restore-snapshot":
      return {
        path: `/api/v1/innovation/snapshots/${asString(payload.snapshot_id)}/restore`,
        method: "POST",
        body: {},
      };
    default:
      return null;
  }
}

export async function GET(request: NextRequest, context: { params: Promise<{ action: string }> }) {
  const { action } = await context.params;
  const payload = parsePayload(request);
  const mapped = actionToRequest(action, payload);

  if (!mapped) {
    return NextResponse.json({ detail: `Unsupported action: ${action}` }, { status: 400 });
  }

  const response = await fetch(`${backendBaseUrl()}${mapped.path}`, {
    method: mapped.method,
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(mapped.body),
    cache: "no-store",
  });

  const text = await response.text();
  const contentType = response.headers.get("content-type") ?? "application/json";

  return new NextResponse(text, {
    status: response.status,
    headers: {
      "Content-Type": contentType,
    },
  });
}
