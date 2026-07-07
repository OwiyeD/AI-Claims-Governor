import altair as alt
import pandas as pd
import streamlit as st

from api_client import get_dashboard_metrics

st.set_page_config(page_title="Governance Dashboard | ClaimGov AI", page_icon="📊", layout="wide")
st.title("📊 Governance Dashboard")
st.caption("Doc Section 20 — claim volumes, governance health, AI performance trend, and bias monitor.")

# Fixed status palette (state, not identity) -- consistent across the app.
STATUS_COLORS = {
    "APPROVE": "#0ca30c",     # good
    "INVESTIGATE": "#fab219", # warning
    "ESCALATE": "#ec835a",    # serious
    "DENY": "#d03b3b",        # critical
}
SEQUENTIAL_BLUE = "#2a78d6"

metrics = get_dashboard_metrics()

if metrics["total_claims"] == 0:
    st.info("No claims processed yet. Go to **Submit Claim** to run the pipeline on a few mock claims first.")
    st.stop()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Claims processed", metrics["total_claims"])
c2.metric("Avg. Governance Score", metrics["average_governance_score"])
c3.metric("Human review required", metrics["human_review_required_count"])
c4.metric("Bias check failures", metrics["bias_check_fail_count"])

st.divider()

col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Governance Score by claim")
    score_df = pd.DataFrame(
        [
            {"Claim": c["claim_id"], "Governance Score": c["governance"]["governance_score"]["overall"]}
            for c in metrics["claims"]
            if c["governance"]
        ]
    )
    chart = (
        alt.Chart(score_df)
        .mark_bar(color=SEQUENTIAL_BLUE, cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(
            x=alt.X("Claim:N", sort=None, title=None),
            y=alt.Y("Governance Score:Q", scale=alt.Scale(domain=[0, 100])),
            tooltip=["Claim", "Governance Score"],
        )
        .properties(height=320)
    )
    st.altair_chart(chart, use_container_width=True)

with col_right:
    st.subheader("Recommended action mix")
    action_df = pd.DataFrame(
        [{"Action": k, "Count": v} for k, v in metrics["action_breakdown"].items()]
    )
    chart = (
        alt.Chart(action_df)
        .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(
            x=alt.X("Action:N", sort=list(STATUS_COLORS.keys()), title=None),
            y=alt.Y("Count:Q"),
            color=alt.Color(
                "Action:N",
                scale=alt.Scale(domain=list(STATUS_COLORS.keys()), range=list(STATUS_COLORS.values())),
                legend=alt.Legend(title="Action"),
            ),
            tooltip=["Action", "Count"],
        )
        .properties(height=320)
    )
    st.altair_chart(chart, use_container_width=True)

st.divider()
st.subheader("Industry context: AI-averted fraud is declining (Old Mutual East Africa, doc Section 3)")
trend_df = pd.DataFrame(
    [
        {"Year": "2024", "Fraud averted (KSh millions)": 253.0},
        {"Year": "2025", "Fraud averted (KSh millions)": 193.6},
    ]
)
trend_chart = (
    alt.Chart(trend_df)
    .mark_bar(color=SEQUENTIAL_BLUE, cornerRadiusTopLeft=4, cornerRadiusTopRight=4, size=60)
    .encode(
        x=alt.X("Year:O", title=None),
        y=alt.Y("Fraud averted (KSh millions):Q"),
        tooltip=["Year", "Fraud averted (KSh millions)"],
    )
    .properties(height=260)
)
labels = trend_chart.mark_text(dy=-10, color="#0b0b0b").encode(text="Fraud averted (KSh millions):Q")
st.altair_chart(trend_chart + labels, use_container_width=True)
st.caption("KSh 253M averted in 2024 -> KSh 193.6M in 2025, even with 37 new fraud controls added -- the gap ClaimGov AI's Trust Lifecycle (Section 12) is built to close.")

st.divider()
st.subheader("All claims")
table_df = pd.DataFrame(
    [
        {
            "Claim ID": c["claim_id"],
            "Status": c["status"],
            "Governance Score": c["governance"]["governance_score"]["overall"] if c["governance"] else None,
            "Action": c["governance"]["recommendation"]["action"] if c["governance"] else None,
            "Human Review": c["governance"]["governance_assessment"]["human_oversight"]["status"] if c["governance"] else None,
            "Bias Check": c["governance"]["governance_assessment"]["bias_check"]["status"] if c["governance"] else None,
            "Processed At": c["created_at"],
        }
        for c in metrics["claims"]
    ]
)
st.dataframe(table_df, use_container_width=True, hide_index=True)
