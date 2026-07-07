"""Pydantic models mirroring the ClaimGov AI data contracts (doc Section 16)."""

from typing import Literal, Optional

from pydantic import BaseModel, Field


class ClaimantInfo(BaseModel):
    ekyc_status: Literal["PASS", "FAIL", "REVIEW"]
    ekyc_confidence: float
    otp_verified: bool


class PolicyInfo(BaseModel):
    status: Literal["ACTIVE", "LAPSED", "INACTIVE"]
    premium_paid: bool
    coverage_limit: float


class AmlScreening(BaseModel):
    status: Literal["PASS", "FAIL", "REVIEW"]
    confidence: float


class Deduplication(BaseModel):
    status: Literal["PASS", "FAIL"]
    similar_claims_count: int
    confidence: float


class FraudModel(BaseModel):
    score: int
    risk_level: Literal["LOW", "MEDIUM", "HIGH"]
    confidence: float


class VendorDatabase(BaseModel):
    garage_status: Literal["CLEAR", "FLAGGED"]
    garage_flag_reason: Optional[str] = None


class FairnessProxy(BaseModel):
    """Optional synthetic field used only to demo the bias-monitoring check.

    Not a real protected attribute pipeline -- a stand-in so the demo can show
    the Bias Checks component actually failing on a claim.
    """

    region_review_rate_delta: float = 0.0  # observed - expected review rate for this segment


class ClaimIntake(BaseModel):
    claim_id: str
    claimant: ClaimantInfo
    policy: PolicyInfo
    aml_screening: AmlScreening
    deduplication: Deduplication
    fraud_model: FraudModel
    vendor_database: VendorDatabase
    fairness_proxy: FairnessProxy = Field(default_factory=FairnessProxy)
    submitted_at: Optional[str] = None
