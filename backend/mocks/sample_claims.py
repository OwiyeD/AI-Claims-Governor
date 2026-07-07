"""Canned claim intake payloads simulating an insurer's connected systems.

These stand in for live e-KYC / AML / deduplication / fraud-model / vendor-DB
calls (doc Section 16.1) -- the 3-day build "simulates the insurer's
ecosystem with mocked JSON payloads, not live integrations."
"""

from backend.models import ClaimIntake

# The doc's worked example (Section 8.1 Figure 4, Section 9, Section 16).
CLAIM_OM_2025_001942 = {
    "claim_id": "OM-2025-001942",
    "claimant": {"ekyc_status": "PASS", "ekyc_confidence": 0.97, "otp_verified": True},
    "policy": {"status": "ACTIVE", "premium_paid": True, "coverage_limit": 2500000},
    "aml_screening": {"status": "PASS", "confidence": 0.99},
    "deduplication": {"status": "FAIL", "similar_claims_count": 3, "confidence": 0.96},
    "fraud_model": {"score": 91, "risk_level": "HIGH", "confidence": 0.88},
    "vendor_database": {
        "garage_status": "FLAGGED",
        "garage_flag_reason": "Multiple inflated estimates in 2024",
    },
    "submitted_at": "2025-06-18T09:23:14+03:00",
}

# Clean, low-risk claim -- everything passes, should auto-approve with a high score.
CLAIM_OM_2025_002011 = {
    "claim_id": "OM-2025-002011",
    "claimant": {"ekyc_status": "PASS", "ekyc_confidence": 0.99, "otp_verified": True},
    "policy": {"status": "ACTIVE", "premium_paid": True, "coverage_limit": 800000},
    "aml_screening": {"status": "PASS", "confidence": 0.99},
    "deduplication": {"status": "PASS", "similar_claims_count": 0, "confidence": 0.98},
    "fraud_model": {"score": 12, "risk_level": "LOW", "confidence": 0.95},
    "vendor_database": {"garage_status": "CLEAR", "garage_flag_reason": None},
    "submitted_at": "2025-07-02T11:05:40+03:00",
}

# Medium-risk, borderline identity confidence -- should land in the review band.
CLAIM_OM_2025_002105 = {
    "claim_id": "OM-2025-002105",
    "claimant": {"ekyc_status": "REVIEW", "ekyc_confidence": 0.81, "otp_verified": True},
    "policy": {"status": "ACTIVE", "premium_paid": True, "coverage_limit": 1200000},
    "aml_screening": {"status": "PASS", "confidence": 0.93},
    "deduplication": {"status": "PASS", "similar_claims_count": 1, "confidence": 0.90},
    "fraud_model": {"score": 54, "risk_level": "MEDIUM", "confidence": 0.80},
    "vendor_database": {"garage_status": "CLEAR", "garage_flag_reason": None},
    "submitted_at": "2025-07-04T08:47:22+03:00",
}

# Lapsed policy -- deterministic policy engine should hard-deny regardless of fraud score.
CLAIM_OM_2025_002233 = {
    "claim_id": "OM-2025-002233",
    "claimant": {"ekyc_status": "PASS", "ekyc_confidence": 0.95, "otp_verified": True},
    "policy": {"status": "LAPSED", "premium_paid": False, "coverage_limit": 500000},
    "aml_screening": {"status": "PASS", "confidence": 0.97},
    "deduplication": {"status": "PASS", "similar_claims_count": 0, "confidence": 0.95},
    "fraud_model": {"score": 22, "risk_level": "LOW", "confidence": 0.90},
    "vendor_database": {"garage_status": "CLEAR", "garage_flag_reason": None},
    "submitted_at": "2025-07-05T14:12:09+03:00",
}

# Bias-monitor demo -- otherwise clean claim, but the fairness proxy signal trips
# the bias check so Governance Score visibly drops on that component alone.
CLAIM_OM_2025_002390 = {
    "claim_id": "OM-2025-002390",
    "claimant": {"ekyc_status": "PASS", "ekyc_confidence": 0.96, "otp_verified": True},
    "policy": {"status": "ACTIVE", "premium_paid": True, "coverage_limit": 950000},
    "aml_screening": {"status": "PASS", "confidence": 0.98},
    "deduplication": {"status": "PASS", "similar_claims_count": 0, "confidence": 0.97},
    "fraud_model": {"score": 30, "risk_level": "LOW", "confidence": 0.92},
    "vendor_database": {"garage_status": "CLEAR", "garage_flag_reason": None},
    "fairness_proxy": {"region_review_rate_delta": 0.22},
    "submitted_at": "2025-07-06T10:30:00+03:00",
}

SAMPLE_CLAIMS: dict[str, dict] = {
    "OM-2025-001942": CLAIM_OM_2025_001942,
    "OM-2025-002011": CLAIM_OM_2025_002011,
    "OM-2025-002105": CLAIM_OM_2025_002105,
    "OM-2025-002233": CLAIM_OM_2025_002233,
    "OM-2025-002390": CLAIM_OM_2025_002390,
}


def get_sample_claim(claim_id: str) -> ClaimIntake:
    if claim_id not in SAMPLE_CLAIMS:
        raise KeyError(f"No mock claim registered for {claim_id}")
    return ClaimIntake(**SAMPLE_CLAIMS[claim_id])


def list_sample_claim_ids() -> list[str]:
    return list(SAMPLE_CLAIMS.keys())
