"""Simulated connectors to an insurer's existing systems.

Doc Section 17 ("Which Components Use AI") keeps policy lookup, governance
rules, and audit logs deterministic; only OCR/summarization/explanation are
AI-flagged. These connector functions are pure/deterministic -- they just
normalize the mock intake payload into evidence-node shape. The one
simulated *generative* call (claim narrative / fraud explanation) lives in
backend/governance/explain.py, clearly separated from these.
"""

from datetime import datetime, timezone
from typing import Any

from backend.models import ClaimIntake


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _node(category: str, label: str, value: Any, confidence: float, provenance: str, timestamp: str) -> dict:
    return {
        "category": category,
        "label": label,
        "value": value,
        "confidence": confidence,
        "provenance": provenance,
        "originating_system": provenance,
        "timestamp": timestamp,
    }


def ekyc_connector(claim: ClaimIntake) -> dict:
    """Simulated e-KYC / OTP identity verification system."""
    ts = claim.submitted_at or _now()
    return _node(
        category="Customer Identity",
        label=f"e-KYC {claim.claimant.ekyc_status}, OTP {'verified' if claim.claimant.otp_verified else 'not verified'}",
        value={"ekyc_status": claim.claimant.ekyc_status, "otp_verified": claim.claimant.otp_verified},
        confidence=claim.claimant.ekyc_confidence,
        provenance="e-KYC Service",
        timestamp=ts,
    )


def policy_connector(claim: ClaimIntake) -> dict:
    """Simulated policy administration system."""
    ts = claim.submitted_at or _now()
    ok = claim.policy.status == "ACTIVE" and claim.policy.premium_paid
    return _node(
        category="Policy Compliance",
        label=f"Policy {claim.policy.status}, premium {'paid' if claim.policy.premium_paid else 'unpaid'}",
        value={"status": claim.policy.status, "premium_paid": claim.policy.premium_paid, "coverage_limit": claim.policy.coverage_limit},
        confidence=1.0 if ok else 0.99,
        provenance="Policy Administration System",
        timestamp=ts,
    )


def aml_connector(claim: ClaimIntake) -> dict:
    """Simulated AML screening system."""
    ts = claim.submitted_at or _now()
    return _node(
        category="AML Compliance",
        label=f"AML screening {claim.aml_screening.status}",
        value={"status": claim.aml_screening.status},
        confidence=claim.aml_screening.confidence,
        provenance="AML Screening Engine",
        timestamp=ts,
    )


def deduplication_connector(claim: ClaimIntake) -> dict:
    """Simulated deduplication engine."""
    ts = claim.submitted_at or _now()
    return _node(
        category="Vendor & Duplication Risk",
        label=f"Deduplication {claim.deduplication.status} ({claim.deduplication.similar_claims_count} similar claims)",
        value={"status": claim.deduplication.status, "similar_claims_count": claim.deduplication.similar_claims_count},
        confidence=claim.deduplication.confidence,
        provenance="Deduplication Engine",
        timestamp=ts,
    )


def vendor_connector(claim: ClaimIntake) -> dict:
    """Simulated vendor / garage database."""
    ts = claim.submitted_at or _now()
    flagged = claim.vendor_database.garage_status == "FLAGGED"
    return _node(
        category="Vendor & Duplication Risk",
        label=f"Vendor {claim.vendor_database.garage_status}" + (f": {claim.vendor_database.garage_flag_reason}" if flagged else ""),
        value={"garage_status": claim.vendor_database.garage_status, "garage_flag_reason": claim.vendor_database.garage_flag_reason},
        confidence=0.90 if flagged else 0.97,
        provenance="Vendor Database",
        timestamp=ts,
    )


def fraud_model_connector(claim: ClaimIntake) -> dict:
    """Simulated fraud-scoring ML model (Bedrock-hosted in the target architecture)."""
    ts = claim.submitted_at or _now()
    return _node(
        category="Fraud Risk Signal",
        label=f"Fraud model score {claim.fraud_model.score} ({claim.fraud_model.risk_level})",
        value={"score": claim.fraud_model.score, "risk_level": claim.fraud_model.risk_level},
        confidence=claim.fraud_model.confidence,
        provenance="Fraud Risk Model v2 (simulated)",
        timestamp=ts,
    )


def ocr_connector(claim: ClaimIntake) -> dict:
    """Simulated Textract/Bedrock document extraction (police abstract, repair estimate, medical report)."""
    ts = claim.submitted_at or _now()
    return _node(
        category="Fraud Risk Signal",
        label="Supporting documents extracted (police abstract, repair estimate, medical report)",
        value={"documents_extracted": 3, "extraction_method": "Amazon Textract (simulated)"},
        confidence=0.93,
        provenance="Document OCR (simulated)",
        timestamp=ts,
    )


ALL_CONNECTORS = [
    ekyc_connector,
    policy_connector,
    aml_connector,
    deduplication_connector,
    vendor_connector,
    fraud_model_connector,
    ocr_connector,
]
