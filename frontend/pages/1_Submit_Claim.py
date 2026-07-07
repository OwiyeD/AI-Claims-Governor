import json

import streamlit as st

from api_client import get_samples, process_raw, process_sample

st.set_page_config(page_title="Submit Claim | ClaimGov AI", page_icon="📥", layout="wide")
st.title("📥 Submit Claim")
st.caption("Intake Agent -> Evidence Agent -> Policy Agent -> Risk Agent -> Governance Agent (doc Section 7.2)")

tab_mock, tab_custom = st.tabs(["Use a mock claim", "Paste a custom payload"])

with tab_mock:
    samples = get_samples()
    descriptions = {
        "OM-2025-001942": "Golden-path example from the doc — dedup FAIL + vendor FLAGGED + fraud HIGH -> Governance Score 96, human review required.",
        "OM-2025-002011": "Clean claim — everything passes -> auto-approved.",
        "OM-2025-002105": "Borderline e-KYC confidence, medium fraud score -> review band.",
        "OM-2025-002233": "Lapsed policy -> deterministic policy engine hard-denies regardless of fraud score.",
        "OM-2025-002390": "Otherwise clean, but trips the bias monitor -> Bias Checks component fails, human review required for fairness.",
    }
    claim_id = st.selectbox("Mock claim", samples, format_func=lambda c: f"{c} — {descriptions.get(c, '')}")
    st.caption(descriptions.get(claim_id, ""))

    if st.button("Run pipeline on this claim", type="primary"):
        with st.spinner("Running Intake -> Evidence -> Policy -> Risk -> Governance agents..."):
            result = process_sample(claim_id)
        st.session_state["last_claim_id"] = claim_id
        st.session_state["last_result"] = result
        st.success(f"Claim {claim_id} processed. Governance Score: {result['governance_score']['overall']}")
        st.json(result, expanded=False)
        st.page_link("pages/2_Decision_Card.py", label="View the governed decision card ->", icon="📋")

with tab_custom:
    st.caption("Paste a JSON payload matching the claim intake contract (doc Section 16.1).")
    default_payload = {
        "claim_id": "OM-2025-CUSTOM",
        "claimant": {"ekyc_status": "PASS", "ekyc_confidence": 0.95, "otp_verified": True},
        "policy": {"status": "ACTIVE", "premium_paid": True, "coverage_limit": 1000000},
        "aml_screening": {"status": "PASS", "confidence": 0.97},
        "deduplication": {"status": "PASS", "similar_claims_count": 0, "confidence": 0.95},
        "fraud_model": {"score": 40, "risk_level": "MEDIUM", "confidence": 0.85},
        "vendor_database": {"garage_status": "CLEAR", "garage_flag_reason": None},
    }
    raw_text = st.text_area("Claim JSON", value=json.dumps(default_payload, indent=2), height=320)

    if st.button("Run pipeline on this payload"):
        try:
            payload = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            st.error(f"Invalid JSON: {exc}")
        else:
            with st.spinner("Running Intake -> Evidence -> Policy -> Risk -> Governance agents..."):
                result = process_raw(payload)
            st.session_state["last_claim_id"] = payload["claim_id"]
            st.session_state["last_result"] = result
            st.success(f"Claim {payload['claim_id']} processed. Governance Score: {result['governance_score']['overall']}")
            st.json(result, expanded=False)
            st.page_link("pages/2_Decision_Card.py", label="View the governed decision card ->", icon="📋")
