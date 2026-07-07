import pandas as pd
import streamlit as st

from api_client import get_claim, list_claims

st.set_page_config(page_title="Decision Card | ClaimGov AI", page_icon="📋", layout="wide")
st.title("📋 Governed Decision Card")
st.caption("Doc Section 16.3 / Section 10 — the differentiator: a composite governance view instead of a bare fraud score.")

claims = list_claims()
if not claims:
    st.warning("No claims processed yet. Go to **Submit Claim** first.")
    st.stop()

claim_ids = [c["claim_id"] for c in claims]
default_idx = claim_ids.index(st.session_state["last_claim_id"]) if "last_claim_id" in st.session_state and st.session_state["last_claim_id"] in claim_ids else 0
claim_id = st.selectbox("Claim", claim_ids, index=default_idx)

bundle = get_claim(claim_id)
claim = bundle["claim"]
gov = bundle["governance"]

if not gov:
    st.warning("This claim has no governance decision yet.")
    st.stop()

assessment = gov["governance_assessment"]
score = gov["governance_score"]
recommendation = gov["recommendation"]

col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("What conventional tools show vs. what ClaimGov AI shows")
    comparison = pd.DataFrame(
        {
            "What Conventional Tools Show": [
                f"Fraud Score: {claim['fraud_model']['score']}%",
                "—", "—", "—", "—", "—",
            ],
            "What ClaimGov AI Shows": [
                f"Decision Confidence: {int(assessment['confidence_threshold']['actual'] * 100)}%",
                f"Evidence Quality: {score['components']['evidence_quality']}%",
                f"Policy Compliance: {assessment['policy_compliance']['status']}",
                f"Explainability: {score['components']['explainability']}%",
                f"Bias Check: {assessment['bias_check']['status']}",
                f"Human Review: {assessment['human_oversight']['status'].replace('_', ' ').title()}",
            ],
        }
    )
    st.table(comparison)
    st.metric("Governance Score", f"{score['overall']} / 100")

with col2:
    priority_color = {"HIGH": "🔴", "MEDIUM": "🟠", "LOW": "🟢"}.get(recommendation["priority"], "⚪")
    st.subheader("Recommendation")
    st.markdown(f"**Priority:** {priority_color} {recommendation['priority']}")
    st.markdown(f"**Action:** `{recommendation['action']}`")
    st.markdown(f"**Confidence:** {recommendation['confidence'] * 100:.0f}%")
    if assessment["human_oversight"]["status"] == "REQUIRED":
        st.error(f"⚠️ Human review required: {assessment['human_oversight']['reason']}")
        st.page_link("pages/3_Human_Review.py", label="Go to Human Review ->", icon="🧑‍⚖️")
    else:
        st.success("No human review required — governance thresholds met.")

st.divider()
st.subheader("Governance Scorecard breakdown")
weights = {"evidence_quality": 25, "explainability": 20, "policy_compliance": 20, "confidence": 15, "bias_checks": 10, "audit_completeness": 10}
labels = {
    "evidence_quality": "Evidence Quality",
    "explainability": "Explainability",
    "policy_compliance": "Policy Compliance",
    "confidence": "Confidence",
    "bias_checks": "Bias Checks",
    "audit_completeness": "Audit Completeness",
}
scorecard = pd.DataFrame(
    [
        {"Component": labels[k], "Weight": f"{weights[k]}%", "Score": v, "Weighted Contribution": round(v * weights[k] / 100, 2)}
        for k, v in score["components"].items()
    ]
)
st.dataframe(scorecard, use_container_width=True, hide_index=True)

st.divider()
st.subheader("Explanation (simulated generative AI, doc Section 17)")
st.info(gov["explanation"])

st.divider()
st.subheader("Evidence Graph")
nodes_df = pd.DataFrame(
    [
        {
            "Category": n["category"],
            "Signal": n["label"],
            "Confidence": n["confidence"],
            "Provenance": n["provenance"],
            "Timestamp": n["timestamp"],
        }
        for n in bundle["evidence_nodes"]
    ]
)
st.dataframe(nodes_df, use_container_width=True, hide_index=True)

with st.expander("Decision-context snapshot (doc Section 11.2 — AI decision reproducibility)"):
    st.json(bundle["decision_context"])
