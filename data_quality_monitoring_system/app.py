from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from dq_core.checks import run_quality_checks
from dq_core.reports import build_alerts, build_recommendations
from dq_core.rules import DEFAULT_RULES


BASE_DIR = Path(__file__).parent
SAMPLE_DATA = BASE_DIR / "sample_data" / "sales_orders_sample.csv"

st.set_page_config(
    page_title="Data Quality Monitoring System",
    page_icon=":bar_chart:",
    layout="wide",
)

st.markdown(
    """
    <style>
    .main .block-container { padding-top: 1.5rem; }
    .metric-card {
        border: 1px solid #e5e7eb;
        border-radius: 8px;
        padding: 14px;
        background: #ffffff;
    }
    .status-Healthy { color: #15803d; font-weight: 700; }
    .status-Warning { color: #b45309; font-weight: 700; }
    .status-Critical { color: #b91c1c; font-weight: 700; }
    </style>
    """,
    unsafe_allow_html=True,
)


def load_data(uploaded_file) -> pd.DataFrame:
    if uploaded_file is not None:
        return pd.read_csv(uploaded_file)
    return pd.read_csv(SAMPLE_DATA)


def score_gauge(score: float, status: str) -> go.Figure:
    color = {"Healthy": "#16a34a", "Warning": "#f59e0b", "Critical": "#dc2626"}.get(status, "#2563eb")
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=score,
            number={"suffix": "%"},
            gauge={
                "axis": {"range": [0, 100]},
                "bar": {"color": color},
                "steps": [
                    {"range": [0, 80], "color": "#fee2e2"},
                    {"range": [80, 95], "color": "#fef3c7"},
                    {"range": [95, 100], "color": "#dcfce7"},
                ],
            },
        )
    )
    fig.update_layout(height=260, margin=dict(l=20, r=20, t=30, b=10))
    return fig


st.title("Data Quality Monitoring System")
st.caption("Automated checks, alerts, health reporting, and governance recommendations")

with st.sidebar:
    st.header("Dataset")
    uploaded = st.file_uploader("Upload CSV file", type=["csv"])
    st.caption("No file? The app uses a sample sales order dataset with injected quality issues.")
    st.header("Quality Thresholds")
    st.write("Healthy: 95-100")
    st.write("Warning: 80-94.99")
    st.write("Critical: below 80")

df = load_data(uploaded)
results, summary = run_quality_checks(df, DEFAULT_RULES)
alerts = build_alerts(results)
recommendations = build_recommendations(results)

top_left, top_mid, top_right, top_last = st.columns(4)
top_left.metric("Overall Health Score", f"{summary['overall_score']}%")
top_mid.metric("Rows Monitored", f"{summary['row_count']:,}")
top_right.metric("Critical Alerts", summary["critical_alerts"])
top_last.metric("Warning Alerts", summary["warning_alerts"])

st.markdown(f"Current status: <span class='status-{summary['status']}'>{summary['status']}</span>", unsafe_allow_html=True)

gauge_col, bar_col = st.columns([1, 1.5])
with gauge_col:
    st.subheader("Health Gauge")
    st.plotly_chart(score_gauge(summary["overall_score"], summary["status"]), use_container_width=True)

with bar_col:
    st.subheader("Quality Dimensions")
    dimension_scores = results.groupby("dimension", as_index=False)["score"].mean()
    fig = px.bar(
        dimension_scores,
        x="dimension",
        y="score",
        color="score",
        range_y=[0, 100],
        color_continuous_scale=["#dc2626", "#f59e0b", "#16a34a"],
        labels={"dimension": "Dimension", "score": "Score"},
    )
    fig.update_layout(height=300, margin=dict(l=20, r=20, t=20, b=20))
    st.plotly_chart(fig, use_container_width=True)

tab_checks, tab_alerts, tab_data, tab_governance = st.tabs(
    ["Automated Checks", "Alerts", "Data Preview", "Governance"]
)

with tab_checks:
    st.subheader("Rule Execution Results")
    st.dataframe(results, use_container_width=True, hide_index=True)
    csv_report = results.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download Data Health Report",
        data=csv_report,
        file_name="data_health_report.csv",
        mime="text/csv",
    )

with tab_alerts:
    st.subheader("Alert Feed")
    if alerts.empty:
        st.success("No active data quality alerts.")
    else:
        st.dataframe(alerts, use_container_width=True, hide_index=True)

    st.subheader("Recommended Actions")
    for item in recommendations:
        st.write(f"- {item}")

with tab_data:
    st.subheader("Dataset Preview")
    st.dataframe(df.head(100), use_container_width=True)
    st.subheader("Column Profile")
    profile = pd.DataFrame(
        {
            "column": df.columns,
            "data_type": [str(df[column].dtype) for column in df.columns],
            "missing_values": [int(df[column].isna().sum()) for column in df.columns],
            "unique_values": [int(df[column].nunique(dropna=True)) for column in df.columns],
        }
    )
    st.dataframe(profile, use_container_width=True, hide_index=True)

with tab_governance:
    st.subheader("Governance Framework Summary")
    st.write(
        "The system follows a governance model based on clear ownership, measurable quality standards, "
        "severity-based escalation, and continuous monitoring."
    )
    st.markdown(
        """
        | Area | Recommendation |
        |---|---|
        | Ownership | Assign one Data Owner and one Data Steward per critical dataset. |
        | Standards | Use approved rules for completeness, uniqueness, validity, consistency, timeliness, and accuracy. |
        | Alerts | Resolve High severity issues within the same business day. |
        | Review | Review trend reports weekly and update rules when business logic changes. |
        | Documentation | Maintain a data dictionary and root-cause log for repeated issues. |
        """
    )
    st.info("The full governance document is included as GOVERNANCE_FRAMEWORK.md in the project folder.")
