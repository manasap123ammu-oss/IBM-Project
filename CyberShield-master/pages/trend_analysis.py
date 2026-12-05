"""
pages/trend_analysis.py
-----------------------
CyberShield Analytics — Trend Analysis
"""

import numpy as np
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from scipy import stats as _scipy_stats
from data_loader import load_data
from ui_helpers import inject_css, page_header, section_heading, sidebar_nav_header, PLOT_BASE, PALETTE

inject_css()

# ── Data ──────────────────────────────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def _load():
    return load_data()

df_full, _qr = _load()

if _qr.load_error:
    st.error(f"⚠️  Failed to load data: {_qr.load_error}")
    st.stop()

all_attacks   = sorted(df_full["attack_type"].unique())
all_districts = sorted(df_full["district"].unique())

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    sidebar_nav_header("Trend Analysis")
    st.divider()

    st.markdown("<p class='sec-label'>District</p>", unsafe_allow_html=True)
    sel_districts = st.multiselect(
        "District", options=all_districts, default=all_districts,
        label_visibility="collapsed", key="tr_district",
    )
    active_districts = sel_districts if sel_districts else all_districts

    st.markdown("<p class='sec-label'>Attack Type</p>", unsafe_allow_html=True)
    sel_attacks = st.multiselect(
        "Attack Type", options=all_attacks, default=all_attacks,
        label_visibility="collapsed", key="tr_attack",
    )
    active_attacks = sel_attacks if sel_attacks else all_attacks

    st.markdown("<p class='sec-label'>Date Range</p>", unsafe_allow_html=True)
    date_min = df_full["report_date"].min().date()
    date_max = df_full["report_date"].max().date()
    sel_from = st.date_input("From", value=date_min, min_value=date_min,
                              max_value=date_max, key="tr_from")
    sel_to   = st.date_input("To",   value=date_max, min_value=date_min,
                              max_value=date_max, key="tr_to")

    st.divider()
    st.caption("Trends update with filter changes.")

# ── Filter ────────────────────────────────────────────────────────────────────
if sel_from > sel_to:
    sel_from, sel_to = sel_to, sel_from

df = df_full[
    df_full["district"].isin(active_districts)
    & df_full["attack_type"].isin(active_attacks)
    & (df_full["report_date"].dt.date >= sel_from)
    & (df_full["report_date"].dt.date <= sel_to)
].copy()

# ── Page header ───────────────────────────────────────────────────────────────
page_header("Trend Analysis", "Monthly and yearly patterns in cyber incident activity")
st.divider()

if len(df) == 0:
    st.info("No records match the current filters.", icon="🔍")
    st.stop()

# ── Monthly aggregation ───────────────────────────────────────────────────────
monthly = (
    df.groupby("year_month")
    .agg(incidents=("report_id", "count"), loss=("estimated_loss_inr", "sum"),
         high_risk=("risk_level", lambda s: (s == "High").sum()))
    .reset_index()
    .sort_values("year_month")
)

# ── Section 1 — Monthly Incident Trend ───────────────────────────────────────
section_heading("📊", "Monthly Incident Trend", "Incidents vs. Financial Loss")
fig_monthly = go.Figure()
fig_monthly.add_trace(go.Bar(
    x=monthly["year_month"], y=monthly["incidents"],
    name="Incidents", marker_color="#3b82f6", opacity=0.85,
))
fig_monthly.add_trace(go.Scatter(
    x=monthly["year_month"], y=monthly["loss"],
    name="Est. Loss (₹)", yaxis="y2",
    mode="lines+markers", line=dict(color="#f59e0b", width=2.5),
    marker=dict(size=5),
))
fig_monthly.add_trace(go.Scatter(
    x=monthly["year_month"], y=monthly["high_risk"],
    name="High-Risk", yaxis="y1",
    mode="lines", line=dict(color="#ef4444", width=2, dash="dot"),
))
fig_monthly.update_layout(
    **PLOT_BASE, height=380,
    yaxis=dict(title="Incidents", gridcolor="#1e3a5f"),
    yaxis2=dict(title="Est. Loss (₹)", overlaying="y", side="right", showgrid=False),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    xaxis=dict(tickangle=-45, showgrid=False),
    hovermode="x unified",
)
st.plotly_chart(fig_monthly, use_container_width=True)

# ── Section 2 — Attack Type Trends Over Time ──────────────────────────────────
section_heading("⚔️", "Attack Type Trends Over Time")
atk_monthly = (
    df.groupby(["year_month", "attack_type"])
    .size()
    .reset_index(name="count")
    .sort_values("year_month")
)
fig_atk_trend = px.line(
    atk_monthly, x="year_month", y="count", color="attack_type",
    color_discrete_sequence=PALETTE,
    markers=True,
    labels={"year_month": "Month", "count": "Incidents", "attack_type": "Attack Type"},
)
fig_atk_trend.update_layout(
    **PLOT_BASE, height=320,
    xaxis=dict(tickangle=-45, showgrid=False),
    yaxis=dict(gridcolor="#1e3a5f"),
    legend=dict(orientation="h", yanchor="top", y=-0.25),
)
st.plotly_chart(fig_atk_trend, use_container_width=True)

# ── Section 3 — Resolution Rate Over Time ────────────────────────────────────
section_heading("✅", "Resolution Rate Over Time")
res_monthly = (
    df.groupby("year_month")
    .agg(
        resolved=("resolution_status", lambda s: (s == "Resolved").sum()),
        total=("resolution_status", "count"),
    )
    .reset_index()
)
res_monthly["rate"] = (res_monthly["resolved"] / res_monthly["total"] * 100).round(1)

fig_res = go.Figure()
fig_res.add_trace(go.Bar(
    x=res_monthly["year_month"], y=res_monthly["total"],
    name="Total", marker_color="#1e3a5f", opacity=0.6,
))
fig_res.add_trace(go.Bar(
    x=res_monthly["year_month"], y=res_monthly["resolved"],
    name="Resolved", marker_color="#10b981", opacity=0.9,
))
fig_res.add_trace(go.Scatter(
    x=res_monthly["year_month"], y=res_monthly["rate"],
    name="Resolution Rate %", yaxis="y2",
    mode="lines+markers", line=dict(color="#06b6d4", width=2),
    marker=dict(size=5),
))
fig_res.update_layout(
    **PLOT_BASE, height=320, barmode="overlay",
    yaxis=dict(title="Incidents", gridcolor="#1e3a5f"),
    yaxis2=dict(title="Resolution Rate %", overlaying="y", side="right",
                showgrid=False, range=[0, 110]),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    xaxis=dict(tickangle=-45, showgrid=False),
)
st.plotly_chart(fig_res, use_container_width=True)

# ── Section 4 — Statistical Insights ─────────────────────────────────────────
st.divider()
section_heading("📐", "Statistical Insights — Trend Patterns", "Monthly incident statistics and correlation analysis")

# ── Monthly incident statistics ───────────────────────────────────────────────
_inc = monthly["incidents"]
_loss_m = monthly["loss"]

def _tr_card(label, value, note, accent="#3b82f6"):
    return (
        f"<div style='background:#0d1f35;border:1px solid {accent};"
        f"border-left:4px solid {accent};border-radius:10px;"
        f"padding:16px 18px;height:100%;box-sizing:border-box;'>"
        f"<div style='color:#94a3b8;font-size:0.63rem;letter-spacing:0.1em;"
        f"text-transform:uppercase;font-weight:700;margin-bottom:4px;'>{label}</div>"
        f"<div style='color:#f1f5f9;font-size:1.5rem;font-weight:900;"
        f"line-height:1.1;margin-bottom:4px;'>{value}</div>"
        f"<div style='color:#64748b;font-size:0.71rem;'>{note}</div>"
        f"</div>"
    )

_tr1, _tr2, _tr3, _tr4, _tr5, _tr6 = st.columns(6, gap="small")
_tr1.markdown(_tr_card(
    "Mean Monthly Incidents",
    f"{_inc.mean():.1f}",
    "Average per calendar month",
    "#3b82f6",
), unsafe_allow_html=True)
_tr2.markdown(_tr_card(
    "Median Monthly Incidents",
    f"{_inc.median():.1f}",
    "50th percentile (robust to spikes)",
    "#6366f1",
), unsafe_allow_html=True)
_tr3.markdown(_tr_card(
    "Std Dev (Monthly)",
    f"{_inc.std():.1f}",
    "Month-to-month variability",
    "#f59e0b",
), unsafe_allow_html=True)
_peak_row = monthly.loc[_inc.idxmax()]
_tr4.markdown(_tr_card(
    "Peak Month",
    str(_peak_row["year_month"]),
    f"{int(_peak_row['incidents'])} incidents",
    "#ef4444",
), unsafe_allow_html=True)
_tr5.markdown(_tr_card(
    "Mean Monthly Loss",
    f"₹{_loss_m.mean():,.0f}",
    "Average financial loss per month",
    "#10b981",
), unsafe_allow_html=True)
_tr6.markdown(_tr_card(
    "Mode (Attack Type)",
    str(df["attack_type"].mode().iloc[0]) if not df.empty else "—",
    "Most frequent in filtered period",
    "#06b6d4",
), unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Pearson correlation: monthly incidents vs. loss ───────────────────────────
st.markdown("<p class='chart-label'>Pearson Correlation — Monthly Incidents vs. Financial Loss</p>", unsafe_allow_html=True)
st.caption(
    "Tests whether months with more incidents also tend to have higher financial losses. "
    "r close to +1 means strong positive relationship; p < 0.05 means it is statistically significant."
)

if len(monthly) >= 3:
    _r, _p = _scipy_stats.pearsonr(monthly["incidents"], monthly["loss"])
    _r_interp = (
        "Strong positive" if _r > 0.7 else
        "Moderate positive" if _r > 0.4 else
        "Weak positive" if _r > 0.1 else
        "Negligible / negative"
    )
    _corr_c1, _corr_c2, _corr_c3 = st.columns(3, gap="medium")
    _corr_c1.markdown(_tr_card(
        "Pearson r",
        f"{_r:.4f}",
        f"{_r_interp} correlation",
        "#3b82f6",
    ), unsafe_allow_html=True)
    _corr_c2.markdown(_tr_card(
        "p-value",
        f"{_p:.4f}",
        "< 0.05 = statistically significant",
        "#f59e0b" if _p < 0.05 else "#64748b",
    ), unsafe_allow_html=True)
    _corr_c3.markdown(_tr_card(
        "Conclusion",
        "✅ Significant" if _p < 0.05 else "⚠️ Not Significant",
        f"Incidents ↔ loss correlation at α=0.05",
        "#10b981" if _p < 0.05 else "#ef4444",
    ), unsafe_allow_html=True)
else:
    st.info("Not enough monthly data points for correlation analysis (need ≥ 3 months).", icon="ℹ️")

# ── Monthly incident distribution box-style stats ─────────────────────────────
st.markdown("<br>", unsafe_allow_html=True)
st.markdown("<p class='chart-label'>Monthly Incident Distribution</p>", unsafe_allow_html=True)
_fig_box = px.box(
    monthly,
    y="incidents",
    points="all",
    color_discrete_sequence=["#3b82f6"],
    labels={"incidents": "Incidents per Month"},
)
_fig_box.update_traces(
    marker=dict(color="#06b6d4", size=6),
    line=dict(color="#3b82f6"),
)
_fig_box.update_layout(
    **{k: v for k, v in PLOT_BASE.items() if k != "margin"},
    margin=dict(l=16, r=16, t=48, b=24),
    height=280,
    yaxis=dict(title="Incidents per Month", gridcolor="#1e3a5f"),
    xaxis=dict(visible=False),
)
st.plotly_chart(_fig_box, use_container_width=True)
st.caption(
    "Box plot shows the distribution of monthly incident counts. "
    "The box covers the interquartile range (IQR), the line is the median, "
    "and dots beyond the whiskers are potential outlier months."
)

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown(
    "<div style='text-align:center;margin-top:36px;padding-top:14px;"
    "border-top:1px solid #1e3a5f;color:#334155;font-size:0.7rem;'>"
    "CyberShield Analytics · Trend Analysis · Synthetic Karnataka Data · 2026"
    "</div>", unsafe_allow_html=True,
)
