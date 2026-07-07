"""Governance Agent (doc Section 7.2): applies confidence thresholds,
explainability, bias checks, and conflict resolution; computes the
Governance Score. Coordinates the upstream agents' outputs -- it does not
collect evidence, look up policy, or score risk itself (Section 7.2).
"""

import hashlib
import json
from datetime import datetime, timezone

from backend.agents.evidence_agent import fully_attributed_count
from backend.agents.risk_agent import run_risk_agent
from backend.governance.explain import PROMPT_TEMPLATE_ID, simulated_llm_explain
from backend.governance.scoring import (
    CONFIDENCE_THRESHOLD,
    PolicyResult,
    build_recommendation,
    compute_governance,
    requires_human_oversight,
)
from backend.models import ClaimIntake

FRAUD_MODEL_VERSION = "fraud-risk-model-v2-sim"
POLICY_RULESET_VERSION = "policy-rules-v1"
GOVERNANCE_FORMULA_VERSION = "gov-score-v1"


def _evidence_graph_hash(evidence_nodes: list[dict]) -> str:
    canonical = json.dumps(evidence_nodes, sort_keys=True, default=str)
    return "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def run_governance_agent(claim: ClaimIntake, policy_result: PolicyResult, evidence_nodes: list[dict]) -> dict:
    risk_assessment = run_risk_agent(claim)

    components = compute_governance(
        claim=claim,
        policy_result=policy_result,
        evidence_node_count=len(evidence_nodes),
        fully_attributed_count=fully_attributed_count(evidence_nodes),
    )

    human_review_required, review_reason = requires_human_oversight(claim, policy_result, components)
    recommendation = build_recommendation(claim, policy_result, components, human_review_required)
    explanation = simulated_llm_explain(claim, components, human_review_required, review_reason)

    governance_assessment = {
        "explainability": {"status": "PASS" if components.explainability >= 80 else "REVIEW", "score": components.explainability / 100},
        "confidence_threshold": {
            "status": "PASS" if (components.confidence / 100) >= CONFIDENCE_THRESHOLD else "FAIL",
            "actual": round(components.confidence / 100, 2),
            "threshold": CONFIDENCE_THRESHOLD,
        },
        "policy_compliance": {"status": "PASS" if policy_result.compliance_pct == 100 else "FAIL", "score": policy_result.compliance_pct / 100},
        "bias_check": {"status": "PASS" if components.bias_anomalies_detected == 0 else "FAIL", "anomalies_detected": components.bias_anomalies_detected},
        "human_oversight": {"status": "REQUIRED" if human_review_required else "NOT_REQUIRED", "reason": review_reason},
    }

    governance_result = {
        "claim_id": claim.claim_id,
        "governance_assessment": governance_assessment,
        "governance_score": {
            "overall": components.governance_score,
            "components": {
                "evidence_quality": components.evidence_quality,
                "explainability": components.explainability,
                "policy_compliance": components.policy_compliance,
                "confidence": components.confidence,
                "bias_checks": components.bias_checks,
                "audit_completeness": components.audit_completeness,
            },
        },
        "recommendation": recommendation,
        "risk_assessment": risk_assessment,
        "explanation": explanation,
        "audit_trail": {
            "evidence_sources": len(evidence_nodes),
            "human_review_required": human_review_required,
        },
    }

    decision_context = {
        "fraud_model_version": FRAUD_MODEL_VERSION,
        "policy_ruleset_version": POLICY_RULESET_VERSION,
        "governance_formula_version": GOVERNANCE_FORMULA_VERSION,
        "explanation_prompt_template": PROMPT_TEMPLATE_ID,
        "evidence_graph_hash": _evidence_graph_hash(evidence_nodes),
        "policy_rules_evaluated": policy_result.rules,
        "computed_at": datetime.now(timezone.utc).isoformat(),
    }

    return {
        "governance_result": governance_result,
        "decision_context": decision_context,
        "human_review_required": human_review_required,
    }
