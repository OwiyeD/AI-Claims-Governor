"""Human Review Agent (doc Section 7.2): manages escalation, override capture,
manager approval, and audit logging. Also the primary control for Section
11.1 ("42% of Old Mutual's disclosed fraud losses originated internally --
ClaimGov AI governs human override behavior just as tightly as machine
output").
"""

from datetime import datetime, timezone

from backend import db
from backend.audit import trail

ALLOWED_ROLES = {"claims_officer", "senior_investigator", "manager"}
ALLOWED_ACTIONS = {"APPROVE", "DENY", "ESCALATE"}


class OverrideError(Exception):
    pass


def submit_override(
    conn,
    claim_id: str,
    reviewer_name: str,
    reviewer_role: str,
    action: str,
    justification: str,
    manager_approved: bool,
) -> dict:
    if reviewer_role not in ALLOWED_ROLES:
        raise OverrideError(f"Unknown reviewer role '{reviewer_role}'")
    if action not in ALLOWED_ACTIONS:
        raise OverrideError(f"Unknown override action '{action}'")
    if not justification or not justification.strip():
        raise OverrideError("Justification is required for every human override (Section 11.1)")

    decision = db.get_decision(conn, claim_id)
    if not decision:
        raise OverrideError(f"No governed decision found for claim {claim_id} -- run the pipeline first")

    import json

    governance = json.loads(decision["governance_json"])
    recommendation = governance["recommendation"]
    is_high_risk_override = recommendation["priority"] == "HIGH" and action == "APPROVE"

    # Segregation-of-duties gate (doc: "Inadequate segregation of duties" disclosed gap):
    # approving a HIGH-priority recommendation requires a second, more senior sign-off.
    if is_high_risk_override and reviewer_role == "claims_officer" and not manager_approved:
        raise OverrideError(
            "Overriding a HIGH-priority governed decision to APPROVE requires manager_approved=True "
            "or a 'manager'/'senior_investigator' reviewer role (segregation of duties)."
        )

    detail = {
        "reviewer_name": reviewer_name,
        "reviewer_role": reviewer_role,
        "action": action,
        "justification": justification,
        "manager_approved": manager_approved,
        "original_recommendation": recommendation,
    }

    entry = trail.record_event(conn, claim_id, event_type="HUMAN_OVERRIDE", actor=reviewer_name, detail=detail)
    db.set_claim_status(conn, claim_id, f"OVERRIDDEN_{action}")
    return entry


def escalate_for_review(conn, claim_id: str, reason: str) -> dict:
    detail = {"reason": reason}
    entry = trail.record_event(conn, claim_id, event_type="ESCALATED_FOR_REVIEW", actor="governance_agent", detail=detail)
    db.set_claim_status(conn, claim_id, "PENDING_HUMAN_REVIEW")
    return entry
