import pandas as pd
import streamlit as st

from api_client import get_audit, list_claims, verify_audit

st.set_page_config(page_title="Audit Trail | ClaimGov AI", page_icon="🧾", layout="wide")
st.title("🧾 Immutable Audit Trail")
st.caption("Doc Section 15/16.2 — every decision and override is hash-chained (SHA-256) so tampering is detectable.")

claims = list_claims()
claim_ids = ["(all claims)"] + [c["claim_id"] for c in claims]
selected = st.selectbox("Filter by claim", claim_ids)
claim_filter = None if selected == "(all claims)" else selected

verification = verify_audit(claim_filter)
if verification["chain_intact"]:
    st.success(f"Hash chain verified intact across {verification['entries_checked']} entries.")
else:
    st.error("Hash chain verification FAILED — the audit trail may have been tampered with.")

entries = get_audit(claim_filter)
if not entries:
    st.info("No audit entries yet. Process a claim on the **Submit Claim** page first.")
    st.stop()

df = pd.DataFrame(
    [
        {
            "Time": e["created_at"],
            "Claim": e["claim_id"],
            "Event": e["event_type"],
            "Actor": e["actor"],
            "Entry Hash": e["entry_hash"][:22] + "...",
            "Prev Hash": (e["prev_hash"][:22] + "...") if e["prev_hash"] else "(genesis)",
        }
        for e in entries
    ]
)
st.dataframe(df, use_container_width=True, hide_index=True)

st.divider()
st.subheader("Entry detail")
options = [f"#{i+1} — {e['event_type']} — {e['claim_id']} — {e['created_at']}" for i, e in enumerate(entries)]
idx = st.selectbox("Select an entry", range(len(entries)), format_func=lambda i: options[i], index=len(entries) - 1)
st.json(entries[idx])
