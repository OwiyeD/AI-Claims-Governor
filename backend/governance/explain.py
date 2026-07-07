"""Simulated generative explanation (doc Section 17: 'Fraud Explanation -> Generative AI').

Template-based stand-in for a Bedrock/LLM call -- deliberately not a real
model call (per the user's choice to keep AI services fully simulated), but
kept behind this one function so swapping in a real Bedrock call later only
touches this file.
"""

from backend.governance.scoring import GovernanceComponents
from backend.models import ClaimIntake

PROMPT_TEMPLATE_ID = "governance-explain-v1"


def simulated_llm_explain(claim: ClaimIntake, components: GovernanceComponents, human_review_required: bool, review_reason: str) -> str:
    findings = []
    if claim.deduplication.status == "FAIL":
        findings.append(f"{claim.deduplication.similar_claims_count} similar prior claim(s) were detected by the deduplication engine")
    if claim.vendor_database.garage_status == "FLAGGED":
        findings.append(f"the vendor/garage on this claim is flagged ({claim.vendor_database.garage_flag_reason})")
    if claim.fraud_model.risk_level in ("MEDIUM", "HIGH"):
        findings.append(f"the fraud model scored this claim {claim.fraud_model.score}/100 ({claim.fraud_model.risk_level} risk)")
    if claim.claimant.ekyc_status != "PASS":
        findings.append(f"e-KYC identity verification came back {claim.claimant.ekyc_status}")
    if components.bias_anomalies_detected:
        findings.append("the fairness monitor flagged an anomalous review-rate pattern for this claim's segment")

    if not findings:
        findings_text = "all connected systems (e-KYC, AML, deduplication, fraud model, vendor database) returned clean results"
    else:
        findings_text = "; ".join(findings)

    verdict = (
        f"Human review is required because {review_reason.lower()}."
        if human_review_required
        else "No human review is required -- all governance thresholds were met."
    )

    return (
        f"Claim {claim.claim_id}: {findings_text}. "
        f"Governance Score {components.governance_score}/100 "
        f"(Evidence Quality {components.evidence_quality}, Explainability {components.explainability}, "
        f"Policy Compliance {components.policy_compliance}, Confidence {components.confidence}, "
        f"Bias Checks {components.bias_checks}, Audit Completeness {components.audit_completeness}). "
        f"{verdict}"
    )
