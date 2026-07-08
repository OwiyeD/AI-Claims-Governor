"""FastAPI orchestration engine for ClaimGov AI (doc Section 18.1: 'Backend:
Python + FastAPI (orchestration engine)').
"""

import json
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend import db
from backend.agents.human_review_agent import OverrideError, submit_override
from backend.audit import trail
from backend.mocks.sample_claims import get_sample_claim, list_sample_claim_ids
from backend.models import ClaimIntake
from backend.pipeline import get_claim_bundle, process_claim

app = FastAPI(title="ClaimGov AI", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup():
    db.init_db()


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/claims/samples")
def samples():
    return {"sample_claim_ids": list_sample_claim_ids()}


@app.post("/api/claims/process")
def process_raw_claim(claim: ClaimIntake):
    return process_claim(claim.model_dump())


@app.post("/api/claims/process-sample/{claim_id}")
def process_sample(claim_id: str):
    try:
        claim = get_sample_claim(claim_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return process_claim(claim.model_dump())


@app.get("/api/claims")
def list_claims():
    with db.get_conn() as conn:
        rows = db.list_claims(conn)
    out = []
    for r in rows:
        with db.get_conn() as conn:
            decision = db.get_decision(conn, r["claim_id"])
        gov = json.loads(decision["governance_json"]) if decision else None
        out.append(
            {
                "claim_id": r["claim_id"],
                "status": r["status"],
                "created_at": r["created_at"],
                "governance_score": gov["governance_score"]["overall"] if gov else None,
                "recommendation": gov["recommendation"] if gov else None,
            }
        )
    return out


@app.get("/api/claims/{claim_id}")
def get_claim(claim_id: str):
    bundle = get_claim_bundle(claim_id)
    if not bundle:
        raise HTTPException(status_code=404, detail=f"Claim {claim_id} not found")
    return bundle


class OverrideRequest(BaseModel):
    reviewer_name: str
    reviewer_role: str
    action: str
    justification: str
    manager_approved: bool = False


@app.post("/api/claims/{claim_id}/override")
def override_claim(claim_id: str, req: OverrideRequest):
    with db.get_conn() as conn:
        try:
            entry = submit_override(
                conn,
                claim_id,
                reviewer_name=req.reviewer_name,
                reviewer_role=req.reviewer_role,
                action=req.action,
                justification=req.justification,
                manager_approved=req.manager_approved,
            )
        except OverrideError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    return entry


@app.get("/api/audit")
def audit_trail(claim_id: Optional[str] = None):
    with db.get_conn() as conn:
        entries = db.get_audit_trail(conn, claim_id)
    return entries


@app.get("/api/audit/verify")
def audit_verify(claim_id: Optional[str] = None):
    with db.get_conn() as conn:
        entries = db.get_audit_trail(conn, claim_id)
    return {"entries_checked": len(entries), "chain_intact": trail.verify_chain(entries)}


@app.get("/api/dashboard/metrics")
def dashboard_metrics():
    with db.get_conn() as conn:
        claim_rows = db.list_claims(conn)
        claims = []
        for r in claim_rows:
            decision = db.get_decision(conn, r["claim_id"])
            gov = json.loads(decision["governance_json"]) if decision else None
            claims.append({"claim_id": r["claim_id"], "status": r["status"], "created_at": r["created_at"], "governance": gov})

    total = len(claims)
    scored = [c["governance"]["governance_score"]["overall"] for c in claims if c["governance"]]
    avg_score = round(sum(scored) / len(scored), 1) if scored else None
    human_review_count = sum(
        1 for c in claims if c["governance"] and c["governance"]["governance_assessment"]["human_oversight"]["status"] == "REQUIRED"
    )
    bias_fail_count = sum(
        1 for c in claims if c["governance"] and c["governance"]["governance_assessment"]["bias_check"]["status"] == "FAIL"
    )
    action_breakdown: dict[str, int] = {}
    for c in claims:
        if c["governance"]:
            action = c["governance"]["recommendation"]["action"]
            action_breakdown[action] = action_breakdown.get(action, 0) + 1

    return {
        "total_claims": total,
        "average_governance_score": avg_score,
        "human_review_required_count": human_review_count,
        "bias_check_fail_count": bias_fail_count,
        "action_breakdown": action_breakdown,
        "claims": claims,
    }
