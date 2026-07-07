import streamlit as st

from api_client import get_claim, list_claims, submit_override

st.set_page_config(page_title="Human Review | ClaimGov AI", page_icon="🧑‍⚖️", layout="wide")
st.title("🧑‍⚖️ Human Review & Override Governance")
st.caption("Doc Section 11.1 — 42% of Old Mutual's disclosed fraud losses originated internally. Every human override is intercepted, justified, and logged.")

claims = list_claims()
if not claims:
    st.warning("No claims processed yet. Go to **Submit Claim** first.")
    st.stop()

claim_ids = [c["claim_id"] for c in claims]
default_idx = claim_ids.index(st.session_state["last_claim_id"]) if "last_claim_id" in st.session_state and st.session_state["last_claim_id"] in claim_ids else 0
claim_id = st.selectbox("Claim", claim_ids, index=default_idx)

bundle = get_claim(claim_id)
gov = bundle["governance"]

if not gov:
    st.warning("This claim has no governance decision yet.")
    st.stop()

recommendation = gov["recommendation"]
oversight = gov["governance_assessment"]["human_oversight"]

st.subheader("Governed recommendation")
c1, c2, c3 = st.columns(3)
c1.metric("Priority", recommendation["priority"])
c2.metric("System recommendation", recommendation["action"])
c3.metric("Governance Score", gov["governance_score"]["overall"])

if oversight["status"] == "REQUIRED":
    st.error(f"Human review required: {oversight['reason']}")
else:
    st.success("System recommends auto-processing. A reviewer may still override with justification.")

st.divider()
st.subheader("Submit a decision")

with st.form("override_form"):
    col1, col2 = st.columns(2)
    with col1:
        reviewer_name = st.text_input("Reviewer name", value="J. Otieno")
        reviewer_role = st.selectbox("Reviewer role", ["claims_officer", "senior_investigator", "manager"])
    with col2:
        action = st.selectbox("Action", ["APPROVE", "DENY", "ESCALATE"])
        manager_approved = st.checkbox("Manager approval obtained (required to APPROVE a HIGH-priority claim as claims_officer)")
    justification = st.text_area("Justification (mandatory — Section 11.1)", placeholder="e.g. Reviewed police abstract and repair invoices in person; vendor flag confirmed resolved as of 2025-07-01.")

    submitted = st.form_submit_button("Submit override", type="primary")

if submitted:
    entry = submit_override(claim_id, reviewer_name, reviewer_role, action, justification, manager_approved)
    st.success(f"Override recorded and hash-chained into the audit trail: `{entry['entry_hash']}`")
    st.json(entry)
    st.page_link("pages/4_Audit_Trail.py", label="View the audit trail ->", icon="🧾")
