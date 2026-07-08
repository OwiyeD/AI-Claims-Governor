import type {
  AuditEntry,
  AuditVerification,
  ClaimBundle,
  ClaimIntake,
  ClaimSummary,
  DashboardMetrics,
  ProcessClaimResponse,
} from "./types";

// Defaults to "" (relative/same-origin) so a production build calls "/api/..."
// through whatever host served it (CloudFront routes /api/* to the backend --
// see infra/cloudformation.yaml). Local dev points this at the FastAPI dev
// server instead, which now serves the same /api/* paths.
const API_BASE = (import.meta.env.VITE_API_BASE as string | undefined) ?? "";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}/api${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ?? detail;
    } catch {
      // response wasn't JSON; fall back to statusText
    }
    throw new ApiError(res.status, detail);
  }
  return res.json() as Promise<T>;
}

export function getSamples(): Promise<{ sample_claim_ids: string[] }> {
  return request("/claims/samples");
}

export function processSample(claimId: string): Promise<ProcessClaimResponse> {
  return request(`/claims/process-sample/${encodeURIComponent(claimId)}`, { method: "POST" });
}

export function processRaw(payload: ClaimIntake): Promise<ProcessClaimResponse> {
  return request("/claims/process", { method: "POST", body: JSON.stringify(payload) });
}

export function listClaims(): Promise<ClaimSummary[]> {
  return request("/claims");
}

export function getClaim(claimId: string): Promise<ClaimBundle> {
  return request(`/claims/${encodeURIComponent(claimId)}`);
}

export interface OverrideRequest {
  reviewer_name: string;
  reviewer_role: string;
  action: string;
  justification: string;
  manager_approved: boolean;
}

export function submitOverride(claimId: string, req: OverrideRequest): Promise<AuditEntry> {
  return request(`/claims/${encodeURIComponent(claimId)}/override`, {
    method: "POST",
    body: JSON.stringify(req),
  });
}

export function getAudit(claimId?: string): Promise<AuditEntry[]> {
  const qs = claimId ? `?claim_id=${encodeURIComponent(claimId)}` : "";
  return request(`/audit${qs}`);
}

export function verifyAudit(claimId?: string): Promise<AuditVerification> {
  const qs = claimId ? `?claim_id=${encodeURIComponent(claimId)}` : "";
  return request(`/audit/verify${qs}`);
}

export function getDashboardMetrics(): Promise<DashboardMetrics> {
  return request("/dashboard/metrics");
}

export async function checkHealth(): Promise<boolean> {
  try {
    const res = await fetch(`${API_BASE}/api/health`, { signal: AbortSignal.timeout(2000) });
    return res.ok;
  } catch {
    return false;
  }
}
