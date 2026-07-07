"""Orchestrates the six-agent pipeline for one claim (doc Section 7.2/7.3).

Runs synchronously and in-process for the demo, standing in for the doc's
event-driven EventBridge fan-out (Section 7.3) -- each stage still writes
its own hash-chained audit entry, so the audit trail reads the same as it
would under the real async architecture.
"""

from datetime import datetime, timezone

from backend import db
from backend.agents.evidence_agent import build_evidence_edges, build_evidence_nodes
from backend.agents.governance_agent import run_governance_agent
from backend.agents.human_review_agent import escalate_for_review
from backend.agents.intake_agent import process_intake
from backend.agents.policy_agent import run_policy_agent
from backend.audit import trail


def process_claim(raw_claim: dict) -> dict:
    claim = process_intake(raw_claim)
    claim_id = claim.claim_id
    now = datetime.now(timezone.utc).isoformat()

    with db.get_conn() as conn:
        db.reset_claim(conn, claim_id)  # idempotent re-submission for demo purposes
        db.insert_claim(conn, claim_id, claim.model_dump(), now)
        trail.record_event(conn, claim_id, event_type="CLAIM_SUBMITTED", actor="intake_agent", detail={"claim_id": claim_id})

        evidence_nodes = build_evidence_nodes(claim)
        for node in evidence_nodes:
            db.insert_evidence_node(conn, claim_id, node)
        edges = build_evidence_edges(claim)
        trail.record_event(
            conn, claim_id, event_type="EVIDENCE_COLLECTED", actor="evidence_agent",
            detail={"node_count": len(evidence_nodes), "edge_count": len(edges)},
        )

        policy_result = run_policy_agent(claim)
        trail.record_event(
            conn, claim_id, event_type="POLICY_EVALUATED", actor="policy_agent",
            detail={"compliance_pct": policy_result.compliance_pct, "hard_fail": policy_result.hard_fail, "rules": policy_result.rules},
        )

        gov_output = run_governance_agent(claim, policy_result, evidence_nodes)
        governance_result = gov_output["governance_result"]
        decision_context = gov_output["decision_context"]

        db.insert_decision(
            conn, claim_id,
            governance=governance_result,
            recommendation=governance_result["recommendation"],
            decision_context=decision_context,
            created_at=now,
        )
        trail.record_event(
            conn, claim_id, event_type="GOVERNANCE_DECISION", actor="governance_agent",
            detail={
                "governance_score": governance_result["governance_score"]["overall"],
                "recommendation": governance_result["recommendation"],
                "human_review_required": gov_output["human_review_required"],
            },
        )

        if gov_output["human_review_required"]:
            escalate_for_review(conn, claim_id, governance_result["governance_assessment"]["human_oversight"]["reason"])
        else:
            db.set_claim_status(conn, claim_id, "AUTO_APPROVED" if governance_result["recommendation"]["action"] == "APPROVE" else governance_result["recommendation"]["action"])

        return {
            "claim": claim.model_dump(),
            "evidence_nodes": evidence_nodes,
            "evidence_edges": edges,
            **governance_result,
            "decision_context": decision_context,
        }


def get_claim_bundle(claim_id: str) -> dict | None:
    with db.get_conn() as conn:
        rows = conn.execute("SELECT * FROM claims WHERE claim_id = ?", (claim_id,)).fetchone()
        if not rows:
            return None
        decision = db.get_decision(conn, claim_id)
        evidence_nodes = db.get_evidence_nodes(conn, claim_id)
        audit_entries = db.get_audit_trail(conn, claim_id)

        import json

        return {
            "claim": json.loads(rows["intake_json"]),
            "status": rows["status"],
            "evidence_nodes": evidence_nodes,
            "governance": json.loads(decision["governance_json"]) if decision else None,
            "decision_context": json.loads(decision["decision_context_json"]) if decision else None,
            "audit_trail": audit_entries,
        }
