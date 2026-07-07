"""Risk Agent (doc Section 7.2): aggregates fraud-model and historical-pattern
signals into a risk assessment.
"""

from backend.models import ClaimIntake

_RISK_ORDER = {"LOW": 0, "MEDIUM": 1, "HIGH": 2}


def run_risk_agent(claim: ClaimIntake) -> dict:
    pattern_flags = []
    if claim.deduplication.status == "FAIL":
        pattern_flags.append(f"{claim.deduplication.similar_claims_count} similar historical claim(s)")
    if claim.vendor_database.garage_status == "FLAGGED":
        pattern_flags.append("vendor previously flagged for inflated estimates")

    escalated_level = claim.fraud_model.risk_level
    if pattern_flags and _RISK_ORDER[escalated_level] < _RISK_ORDER["HIGH"] and claim.deduplication.status == "FAIL":
        # Corroborating historical pattern signals bump the model's raw risk level up one notch.
        escalated_level = "HIGH" if escalated_level == "MEDIUM" else "MEDIUM"

    return {
        "fraud_model_score": claim.fraud_model.score,
        "fraud_model_risk_level": claim.fraud_model.risk_level,
        "aggregated_risk_level": escalated_level,
        "pattern_flags": pattern_flags,
    }
