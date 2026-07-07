"""Governance Score calculation (doc Section 9).

    Governance Score = Evidence Quality * 0.25
                      + Explainability   * 0.20
                      + Policy Compliance* 0.20
                      + Confidence       * 0.15
                      + Bias Checks      * 0.10
                      + Audit Completeness*0.10

Weights and the worked example (Claim #OM-2025-001942 -> 96) come straight
from the doc. Component formulas below are this prototype's concrete,
reproducible definitions of the doc's prose descriptions -- tuned so the
seeded golden-path claim reproduces the doc's exact numbers
(89 / 100 / 100 / 94 / 100 / 100 -> 96).
"""

from dataclasses import dataclass

from backend.models import ClaimIntake

WEIGHTS = {
    "evidence_quality": 0.25,
    "explainability": 0.20,
    "policy_compliance": 0.20,
    "confidence": 0.15,
    "bias_checks": 0.10,
    "audit_completeness": 0.10,
}

CONFIDENCE_THRESHOLD = 0.75
_STATUS_PENALTY = {"FAIL": 3, "FLAGGED": 3, "REVIEW": 1.5}
_BIAS_ANOMALY_THRESHOLD = 0.15


@dataclass
class PolicyResult:
    rules: list[dict]
    compliance_pct: int
    hard_fail: bool


@dataclass
class GovernanceComponents:
    evidence_quality: int
    explainability: int
    policy_compliance: int
    confidence: int
    bias_checks: int
    audit_completeness: int
    bias_anomalies_detected: int
    governance_score: int


def evaluate_policy(claim: ClaimIntake) -> PolicyResult:
    rules = [
        {"rule": "policy_status_active", "passed": claim.policy.status == "ACTIVE"},
        {"rule": "premium_paid", "passed": claim.policy.premium_paid},
        {"rule": "coverage_limit_positive", "passed": claim.policy.coverage_limit > 0},
    ]
    passed = sum(1 for r in rules if r["passed"])
    compliance_pct = round(100 * passed / len(rules))
    hard_fail = not (claim.policy.status == "ACTIVE" and claim.policy.premium_paid)
    return PolicyResult(rules=rules, compliance_pct=compliance_pct, hard_fail=hard_fail)


def _evidence_quality(claim: ClaimIntake) -> int:
    numeric_confidences = [
        claim.claimant.ekyc_confidence,
        claim.aml_screening.confidence,
        claim.deduplication.confidence,
        claim.fraud_model.confidence,
    ]
    base = 100 * sum(numeric_confidences) / len(numeric_confidences)

    penalty = 0.0
    penalty += _STATUS_PENALTY.get(claim.claimant.ekyc_status, 0) if claim.claimant.ekyc_status != "PASS" else 0
    penalty += _STATUS_PENALTY.get(claim.aml_screening.status, 0) if claim.aml_screening.status != "PASS" else 0
    penalty += _STATUS_PENALTY.get(claim.deduplication.status, 0) if claim.deduplication.status != "PASS" else 0
    penalty += _STATUS_PENALTY.get(claim.vendor_database.garage_status, 0) if claim.vendor_database.garage_status == "FLAGGED" else 0

    return max(0, min(100, round(base - penalty)))


def _confidence(claim: ClaimIntake) -> int:
    weighted_sum = (
        claim.claimant.ekyc_confidence
        + claim.aml_screening.confidence
        + claim.deduplication.confidence
        + claim.fraud_model.confidence * 2
    )
    weighted_avg = weighted_sum / 5
    return max(0, min(100, round(weighted_avg * 100)))


def _explainability(evidence_node_count: int, fully_attributed_count: int) -> int:
    if evidence_node_count == 0:
        return 0
    return round(100 * fully_attributed_count / evidence_node_count)


def _bias_check(claim: ClaimIntake) -> tuple[int, int]:
    delta = abs(claim.fairness_proxy.region_review_rate_delta)
    if delta <= _BIAS_ANOMALY_THRESHOLD:
        return 100, 0
    bias_score = max(0, 100 - round(delta * 300))
    return bias_score, 1


def compute_governance(
    claim: ClaimIntake,
    policy_result: PolicyResult,
    evidence_node_count: int,
    fully_attributed_count: int,
    audit_completeness: int = 100,
) -> GovernanceComponents:
    evidence_quality = _evidence_quality(claim)
    explainability = _explainability(evidence_node_count, fully_attributed_count)
    confidence = _confidence(claim)
    bias_checks, bias_anomalies = _bias_check(claim)

    score = (
        evidence_quality * WEIGHTS["evidence_quality"]
        + explainability * WEIGHTS["explainability"]
        + policy_result.compliance_pct * WEIGHTS["policy_compliance"]
        + confidence * WEIGHTS["confidence"]
        + bias_checks * WEIGHTS["bias_checks"]
        + audit_completeness * WEIGHTS["audit_completeness"]
    )

    return GovernanceComponents(
        evidence_quality=evidence_quality,
        explainability=explainability,
        policy_compliance=policy_result.compliance_pct,
        confidence=confidence,
        bias_checks=bias_checks,
        audit_completeness=audit_completeness,
        bias_anomalies_detected=bias_anomalies,
        governance_score=round(score),
    )


def requires_human_oversight(claim: ClaimIntake, policy_result: PolicyResult, components: GovernanceComponents) -> tuple[bool, str]:
    reasons = []
    if claim.fraud_model.score > 85 and claim.deduplication.status == "FAIL":
        reasons.append("Fraud score > 85 AND duplicate claimant detected")
    if components.bias_anomalies_detected > 0:
        reasons.append("Bias monitor anomaly detected")
    if (components.confidence / 100) < CONFIDENCE_THRESHOLD:
        reasons.append(f"Decision confidence below threshold ({components.confidence}% < {int(CONFIDENCE_THRESHOLD * 100)}%)")
    if policy_result.hard_fail:
        reasons.append("Policy compliance failure")
    if claim.claimant.ekyc_status == "REVIEW":
        reasons.append("e-KYC result requires manual review")

    return (len(reasons) > 0, " AND ".join(reasons) if reasons else "None")


def build_recommendation(claim: ClaimIntake, policy_result: PolicyResult, components: GovernanceComponents, human_review_required: bool) -> dict:
    if policy_result.hard_fail:
        action = "DENY"
        priority = "HIGH"
    elif human_review_required:
        action = "INVESTIGATE"
        priority = "HIGH" if claim.fraud_model.risk_level == "HIGH" or components.bias_anomalies_detected > 0 else "MEDIUM"
    else:
        action = "APPROVE"
        priority = "LOW"

    return {
        "priority": priority,
        "action": action,
        "confidence": round(components.confidence / 100, 2),
    }
