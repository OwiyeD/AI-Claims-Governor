"""Regression test: the doc's worked example (Section 9/16) must reproduce
exactly -- Governance Score 96, human oversight REQUIRED, action INVESTIGATE.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from backend import db
from backend.mocks.sample_claims import get_sample_claim
from backend.pipeline import process_claim


@pytest.fixture(autouse=True)
def _fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test_claimgov.db")
    db.init_db(reset=True)
    yield


def test_golden_path_claim_reproduces_doc_numbers():
    claim = get_sample_claim("OM-2025-001942")
    result = process_claim(claim.model_dump())

    components = result["governance_score"]["components"]
    assert components["evidence_quality"] == 89
    assert components["explainability"] == 100
    assert components["policy_compliance"] == 100
    assert components["confidence"] == 94
    assert components["bias_checks"] == 100
    assert components["audit_completeness"] == 100

    assert result["governance_score"]["overall"] == 96

    assessment = result["governance_assessment"]
    assert assessment["human_oversight"]["status"] == "REQUIRED"
    assert assessment["policy_compliance"]["status"] == "PASS"
    assert assessment["bias_check"]["status"] == "PASS"
    assert assessment["confidence_threshold"]["actual"] == 0.94

    assert result["recommendation"]["action"] == "INVESTIGATE"
    assert result["recommendation"]["priority"] == "HIGH"
    assert result["recommendation"]["confidence"] == 0.94


def test_clean_claim_auto_approves():
    claim = get_sample_claim("OM-2025-002011")
    result = process_claim(claim.model_dump())

    assert result["governance_assessment"]["human_oversight"]["status"] == "NOT_REQUIRED"
    assert result["recommendation"]["action"] == "APPROVE"


def test_lapsed_policy_hard_denies():
    claim = get_sample_claim("OM-2025-002233")
    result = process_claim(claim.model_dump())

    assert result["recommendation"]["action"] == "DENY"
    assert result["governance_assessment"]["policy_compliance"]["status"] == "FAIL"


def test_bias_anomaly_flagged():
    claim = get_sample_claim("OM-2025-002390")
    result = process_claim(claim.model_dump())

    assert result["governance_assessment"]["bias_check"]["status"] == "FAIL"
    assert result["governance_assessment"]["bias_check"]["anomalies_detected"] == 1
    assert result["governance_assessment"]["human_oversight"]["status"] == "REQUIRED"


def test_audit_trail_hash_chain_is_valid():
    claim = get_sample_claim("OM-2025-001942")
    process_claim(claim.model_dump())

    from backend.audit import trail

    with db.get_conn() as conn:
        entries = db.get_audit_trail(conn)

    assert len(entries) >= 4  # submitted, evidence, policy, governance (+ maybe escalation)
    assert trail.verify_chain(entries)
