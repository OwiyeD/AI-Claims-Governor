// Mirrors backend/models.py and the governance/audit JSON shapes returned by backend/main.py.

export type EkycStatus = "PASS" | "FAIL" | "REVIEW";
export type PolicyStatus = "ACTIVE" | "LAPSED" | "INACTIVE";
export type AmlStatus = "PASS" | "FAIL" | "REVIEW";
export type DedupStatus = "PASS" | "FAIL";
export type RiskLevel = "LOW" | "MEDIUM" | "HIGH";
export type GarageStatus = "CLEAR" | "FLAGGED";

export interface ClaimIntake {
  claim_id: string;
  claimant: { ekyc_status: EkycStatus; ekyc_confidence: number; otp_verified: boolean };
  policy: { status: PolicyStatus; premium_paid: boolean; coverage_limit: number };
  aml_screening: { status: AmlStatus; confidence: number };
  deduplication: { status: DedupStatus; similar_claims_count: number; confidence: number };
  fraud_model: { score: number; risk_level: RiskLevel; confidence: number };
  vendor_database: { garage_status: GarageStatus; garage_flag_reason: string | null };
  fairness_proxy?: { region_review_rate_delta: number };
  submitted_at?: string;
}

export interface EvidenceNode {
  id?: number;
  claim_id?: string;
  category: string;
  label: string;
  value_json?: string;
  value?: unknown;
  confidence: number;
  provenance: string;
  originating_system: string;
  timestamp: string;
}

export interface GovernanceComponents {
  evidence_quality: number;
  explainability: number;
  policy_compliance: number;
  confidence: number;
  bias_checks: number;
  audit_completeness: number;
}

export interface GovernanceAssessment {
  explainability: { status: "PASS" | "REVIEW"; score: number };
  confidence_threshold: { status: "PASS" | "FAIL"; actual: number; threshold: number };
  policy_compliance: { status: "PASS" | "FAIL"; score: number };
  bias_check: { status: "PASS" | "FAIL"; anomalies_detected: number };
  human_oversight: { status: "REQUIRED" | "NOT_REQUIRED"; reason: string };
}

export interface Recommendation {
  priority: "HIGH" | "MEDIUM" | "LOW";
  action: "APPROVE" | "DENY" | "INVESTIGATE" | "ESCALATE";
  confidence: number;
}

export interface RiskAssessment {
  fraud_model_score: number;
  fraud_model_risk_level: RiskLevel;
  aggregated_risk_level: RiskLevel;
  pattern_flags: string[];
}

export interface GovernanceResult {
  claim_id: string;
  governance_assessment: GovernanceAssessment;
  governance_score: { overall: number; components: GovernanceComponents };
  recommendation: Recommendation;
  risk_assessment: RiskAssessment;
  explanation: string;
  audit_trail: { evidence_sources: number; human_review_required: boolean };
}

export interface ProcessClaimResponse extends GovernanceResult {
  claim: ClaimIntake;
  evidence_nodes: EvidenceNode[];
  evidence_edges: { source: string; target: string; relation: string }[];
  decision_context: DecisionContext;
}

export interface DecisionContext {
  fraud_model_version: string;
  policy_ruleset_version: string;
  governance_formula_version: string;
  explanation_prompt_template: string;
  evidence_graph_hash: string;
  policy_rules_evaluated: { rule: string; passed: boolean }[];
  computed_at: string;
}

export interface ClaimBundle {
  claim: ClaimIntake;
  status: string;
  evidence_nodes: EvidenceNode[];
  governance: GovernanceResult | null;
  decision_context: DecisionContext | null;
  audit_trail: AuditEntry[];
}

export interface ClaimSummary {
  claim_id: string;
  status: string;
  created_at: string;
  governance_score: number | null;
  recommendation: Recommendation | null;
}

export interface AuditEntry {
  id?: number;
  claim_id: string;
  event_type: string;
  actor: string;
  detail: Record<string, unknown>;
  detail_json?: string;
  prev_hash: string | null;
  entry_hash: string;
  created_at: string;
}

export interface AuditVerification {
  entries_checked: number;
  chain_intact: boolean;
}

export interface DashboardClaim {
  claim_id: string;
  status: string;
  created_at: string;
  governance: GovernanceResult | null;
}

export interface DashboardMetrics {
  total_claims: number;
  average_governance_score: number | null;
  human_review_required_count: number;
  bias_check_fail_count: number;
  action_breakdown: Record<string, number>;
  claims: DashboardClaim[];
}
