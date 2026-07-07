import streamlit as st

from api_client import check_health

st.set_page_config(page_title="ClaimGov AI", page_icon="🛡️", layout="wide")

st.title("🛡️ ClaimGov AI")
st.caption("An Enterprise AI Governance Agent for Insurance Claims Decisioning — Byte Force, Hackathon Track 03 / 01")

if check_health():
    st.success("Backend connected (FastAPI orchestration engine is running).")
else:
    st.error("Backend not reachable at the configured API base. Start it with: `uvicorn backend.main:app --reload`")

st.markdown(
    """
### The problem
Old Mutual East Africa's 2025 results show **KSh 106.4 million** in confirmed fraud losses — **42% from internal staff** —
even after deploying e-KYC, AML screening, deduplication, and 37 fraud controls. Fraud averted by AI fell from
**KSh 253M (2024) to KSh 193.6M (2025)**. When fraud models, e-KYC, AML, and deduplication all run as separate
systems, no one gets a single, explainable, auditable decision — even when every individual system is doing its job.

### What ClaimGov AI does
It doesn't replace an insurer's existing fraud/e-KYC/AML/deduplication systems — it sits on top of them, fuses their
outputs into one **evidence graph**, and turns that into a single **governed, explainable, auditable decision**:
a Governance Score, a policy-compliance check, a bias check, an immutable audit trail, and — where warranted — a
mandatory human-review gate.

### Walk through the demo
Use the sidebar pages, in order:
1. **Submit Claim** — pick a mock claim (or paste a custom payload) and run it through the six-agent pipeline.
2. **Decision Card** — the governed decision: Decision Confidence vs. bare Fraud Score, full Governance Scorecard.
3. **Human Review** — approve, deny, or escalate with a mandatory justification (segregation-of-duties enforced).
4. **Audit Trail** — the immutable, hash-chained record of every agent action and human override.
5. **Governance Dashboard** — portfolio-level view: volumes, average Governance Score, bias monitor, action mix.
"""
)

st.info("All AI services (e-KYC, AML, fraud scoring, OCR, LLM explanations) are fully simulated for this prototype — no live AWS calls, no external data.")
