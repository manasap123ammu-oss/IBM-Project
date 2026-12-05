"""
pages/attack_analysis.py
------------------------
CyberShield Analytics — Attack Analysis
"""

import numpy as np
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from scipy import stats as _scipy_stats
from data_loader import load_data
from ui_helpers import inject_css, page_header, section_heading, sidebar_nav_header, PLOT_BASE, PALETTE

# ── Styles ────────────────────────────────────────────────────────────────────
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
    sidebar_nav_header("Attack Analysis")
    st.divider()

    st.markdown("<p class='sec-label'>Attack Type</p>", unsafe_allow_html=True)
    sel_attacks = st.multiselect(
        "Attack Type", options=all_attacks, default=all_attacks,
        label_visibility="collapsed", key="atk_attack",
    )
    active_attacks = sel_attacks if sel_attacks else all_attacks

    st.markdown("<p class='sec-label'>District</p>", unsafe_allow_html=True)
    sel_districts = st.multiselect(
        "District", options=all_districts, default=all_districts,
        label_visibility="collapsed", key="atk_district",
    )
    active_districts = sel_districts if sel_districts else all_districts

    st.markdown("<p class='sec-label'>Risk Level</p>", unsafe_allow_html=True)
    sel_risk = st.multiselect(
        "Risk Level", options=["High", "Medium", "Low"],
        default=["High", "Medium", "Low"],
        label_visibility="collapsed", key="atk_risk",
    )
    active_risk = sel_risk if sel_risk else ["High", "Medium", "Low"]

    st.divider()
    st.caption("All charts update with filter changes.")

# ── Filter ────────────────────────────────────────────────────────────────────
df = df_full[
    df_full["attack_type"].isin(active_attacks)
    & df_full["district"].isin(active_districts)
    & df_full["risk_level"].isin(active_risk)
].copy()

# ── Page header ───────────────────────────────────────────────────────────────
page_header("Attack Analysis", "Deep-dive into attack types, methods and financial impact")
st.divider()

if len(df) == 0:
    st.info("No records match the current filters.", icon="🔍")
    st.stop()

total = len(df)

# ── KPI strip ─────────────────────────────────────────────────────────────────
atk_counts = df["attack_type"].value_counts()

# ── Section 1 — Attack Type Distribution ─────────────────────────────────────
section_heading("⚔️", "Attack Type Distribution", f"{total:,} incidents")
col1, col2 = st.columns([1, 2], gap="medium")

with col1:
    atk_df = atk_counts.reset_index()
    atk_df.columns = ["attack_type", "count"]
    fig_pie = px.pie(
        atk_df, names="attack_type", values="count", hole=0.52,
        color_discrete_sequence=PALETTE,
    )
    fig_pie.update_traces(textposition="outside", textinfo="percent+label", textfont_size=11)
    fig_pie.update_layout(**PLOT_BASE, height=340, showlegend=False)
    st.plotly_chart(fig_pie, use_container_width=True)

with col2:
    # Attack type × risk level
    pivot = df.groupby(["attack_type", "risk_level"]).size().reset_index(name="count")
    fig_risk = px.bar(
        pivot, x="attack_type", y="count", color="risk_level",
        barmode="stack",
        category_orders={"risk_level": ["High", "Medium", "Low"]},
        color_discrete_map={"High": "#ef4444", "Medium": "#f59e0b", "Low": "#10b981"},
        labels={"attack_type": "Attack Type", "count": "Incidents", "risk_level": "Risk"},
    )
    fig_risk.update_layout(
        **PLOT_BASE, height=340,
        xaxis=dict(tickangle=-20, showgrid=False),
        yaxis=dict(gridcolor="#1e3a5f"),
        legend=dict(orientation="h", y=-0.25),
    )
    st.plotly_chart(fig_risk, use_container_width=True)

# ── Section 2 — Attack Methods & Contact Channels ────────────────────────────
section_heading("🔧", "Attack Methods & Contact Channels")
col3, col4 = st.columns(2, gap="medium")

with col3:
    method_df = df["attack_method"].value_counts().head(10).reset_index()
    method_df.columns = ["method", "count"]
    fig_method = px.bar(
        method_df.sort_values("count"),
        x="count", y="method", orientation="h",
        color="count",
        color_continuous_scale=["#1e3a5f", "#3b82f6", "#06b6d4"],
        labels={"method": "", "count": "Incidents"},
        title="Top Attack Methods",
    )
    fig_method.update_layout(
        **PLOT_BASE, height=320, coloraxis_showscale=False,
        yaxis=dict(showgrid=False), xaxis=dict(gridcolor="#1e3a5f"),
    )
    st.plotly_chart(fig_method, use_container_width=True)

with col4:
    ch_df = df["contact_channel"].value_counts().reset_index()
    ch_df.columns = ["channel", "count"]
    fig_ch = px.bar(
        ch_df.sort_values("count"),
        x="count", y="channel", orientation="h",
        color="count",
        color_continuous_scale=["#1e3a5f", "#6366f1", "#8b5cf6"],
        labels={"channel": "", "count": "Incidents"},
        title="Contact Channels Used",
    )
    fig_ch.update_layout(
        **PLOT_BASE, height=320, coloraxis_showscale=False,
        yaxis=dict(showgrid=False), xaxis=dict(gridcolor="#1e3a5f"),
    )
    st.plotly_chart(fig_ch, use_container_width=True)

# ── Section 3 — Financial Loss by Attack Type ─────────────────────────────────
section_heading("💰", "Financial Loss Analysis by Attack Type")
loss_df = (
    df.groupby("attack_type")
    .agg(total_loss=("estimated_loss_inr", "sum"), incidents=("report_id", "count"))
    .reset_index()
    .sort_values("total_loss", ascending=True)
)
loss_df["avg_loss"] = (loss_df["total_loss"] / loss_df["incidents"]).round(0)

fig_loss = px.bar(
    loss_df, x="total_loss", y="attack_type", orientation="h",
    color="incidents",
    color_continuous_scale=["#1e3a5f", "#f59e0b", "#ef4444"],
    hover_data={"avg_loss": ":,.0f", "incidents": True},
    labels={"attack_type": "", "total_loss": "Total Est. Loss (₹)",
            "incidents": "Incidents", "avg_loss": "Avg Loss/Incident (₹)"},
    text=loss_df["total_loss"].apply(
        lambda v: f"₹{v/1e5:.1f}L" if v >= 1e5 else f"₹{v:,.0f}"
    ),
)
fig_loss.update_traces(textposition="outside")
fig_loss.update_layout(
    **PLOT_BASE, height=340,
    coloraxis_colorbar=dict(title="Incidents"),
    xaxis=dict(gridcolor="#1e3a5f", tickformat=",.0f"),
    yaxis=dict(showgrid=False),
)
st.plotly_chart(fig_loss, use_container_width=True)

# ── Section 4 — Statistical Insights ─────────────────────────────────────────
st.divider()
section_heading("📐", "Statistical Insights — Attack & Loss Analysis", "Mean, median, std dev, and chi-square test")

# ── Loss stats per attack type ────────────────────────────────────────────────
_atk_loss_stats = (
    df.groupby("attack_type")["estimated_loss_inr"]
    .agg(["mean", "median", "std", "count"])
    .reset_index()
    .rename(columns={"mean": "Mean Loss", "median": "Median Loss",
                     "std": "Std Dev", "count": "Incidents"})
    .fillna(0)
    .sort_values("Mean Loss", ascending=False)
    .reset_index(drop=True)
)

# ── Summary stat cards ────────────────────────────────────────────────────────
_loss_s = df["estimated_loss_inr"]

def _atk_card(label, value, note, accent="#3b82f6"):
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

_as1, _as2, _as3, _as4, _as5 = st.columns(5, gap="small")
_as1.markdown(_atk_card(
    "Mean Loss / Incident",
    f"₹{_loss_s.mean():,.0f}",
    "Overall average across all attacks",
    "#3b82f6",
), unsafe_allow_html=True)
_as2.markdown(_atk_card(
    "Median Loss",
    f"₹{_loss_s.median():,.0f}",
    "50th percentile — robust to outliers",
    "#6366f1",
), unsafe_allow_html=True)
_as3.markdown(_atk_card(
    "Std Dev (Loss)",
    f"₹{_loss_s.std():,.0f}",
    "Variability in financial impact",
    "#f59e0b",
), unsafe_allow_html=True)
_top_atk = df["attack_type"].mode().iloc[0] if not df.empty else "—"
_as4.markdown(_atk_card(
    "Mode (Attack Type)",
    _top_atk,
    "Most frequently reported attack",
    "#ef4444",
), unsafe_allow_html=True)
_as5.markdown(_atk_card(
    "Highest Avg Loss",
    str(_atk_loss_stats.iloc[0]["attack_type"]) if not _atk_loss_stats.empty else "—",
    f"₹{_atk_loss_stats.iloc[0]['Mean Loss']:,.0f} avg" if not _atk_loss_stats.empty else "",
    "#10b981",
), unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Per-attack-type loss stats table ─────────────────────────────────────────
st.markdown("<p class='chart-label'>Loss Statistics by Attack Type</p>", unsafe_allow_html=True)
_atk_disp = _atk_loss_stats.copy()
for col in ["Mean Loss", "Median Loss", "Std Dev"]:
    _atk_disp[col] = _atk_disp[col].apply(lambda v: f"₹{v:,.0f}")
st.dataframe(_atk_disp, use_container_width=True, hide_index=True, height=min(340, (len(_atk_disp) + 1) * 36 + 10))

# ── Chi-square: attack type vs risk level (independence test) ─────────────────
st.markdown("<br>", unsafe_allow_html=True)
st.markdown("<p class='chart-label'>Chi-Square Test — Attack Type vs. Risk Level</p>", unsafe_allow_html=True)
st.caption(
    "Tests whether attack type and risk level are statistically independent. "
    "A low p-value (< 0.05) means the association is unlikely to be due to chance."
)

_contingency = pd.crosstab(df["attack_type"], df["risk_level"])
if _contingency.shape[0] >= 2 and _contingency.shape[1] >= 2:
    _chi2, _pval, _dof, _expected = _scipy_stats.chi2_contingency(_contingency)
    _sig = "✅ Statistically significant" if _pval < 0.05 else "⚠️ Not statistically significant"
    _chi_c1, _chi_c2, _chi_c3, _chi_c4 = st.columns(4, gap="small")
    _chi_c1.markdown(_atk_card("Chi² Statistic", f"{_chi2:.2f}", "Observed vs. expected deviation", "#6366f1"), unsafe_allow_html=True)
    _chi_c2.markdown(_atk_card("p-value", f"{_pval:.4f}", "< 0.05 = reject independence", "#f59e0b"), unsafe_allow_html=True)
    _chi_c3.markdown(_atk_card("Degrees of Freedom", str(_dof), "Attack types × risk levels − 1", "#3b82f6"), unsafe_allow_html=True)
    _chi_c4.markdown(_atk_card("Result", _sig, "Association between attack & risk", "#10b981" if _pval < 0.05 else "#ef4444"), unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
    with st.expander("📊 Contingency Table (Attack Type × Risk Level)", expanded=False):
        st.dataframe(_contingency, use_container_width=True)
else:
    st.info("Not enough data categories for chi-square test.", icon="ℹ️")

st.divider()

# ── Section 5 — Evidence & Verification ──────────────────────────────────────
section_heading("📄", "Evidence Type & Verification Status")
col5, col6 = st.columns(2, gap="medium")

with col5:
    ev_df = df["evidence_type"].value_counts().reset_index()
    ev_df.columns = ["evidence", "count"]
    fig_ev = px.pie(
        ev_df, names="evidence", values="count", hole=0.55,
        color_discrete_sequence=PALETTE,
    )
    fig_ev.update_traces(textposition="outside", textinfo="percent+label")
    fig_ev.update_layout(**PLOT_BASE, height=280, showlegend=False, title="Evidence Types")
    st.plotly_chart(fig_ev, use_container_width=True)

with col6:
    STATUS_COLORS = {
        "Verified": "#10b981", "Under Review": "#f59e0b",
        "Suspicious": "#ef4444", "Duplicate": "#6366f1",
    }
    vs_df = df["verification_status"].value_counts().reset_index()
    vs_df.columns = ["status", "count"]
    fig_vs = px.pie(
        vs_df, names="status", values="count", hole=0.55,
        color="status", color_discrete_map=STATUS_COLORS,
    )
    fig_vs.update_traces(textposition="outside", textinfo="percent+label")
    fig_vs.update_layout(**PLOT_BASE, height=280, showlegend=False, title="Verification Status")
    st.plotly_chart(fig_vs, use_container_width=True)

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown(
    "<div style='text-align:center;margin-top:36px;padding-top:14px;"
    "border-top:1px solid #1e3a5f;color:#334155;font-size:0.7rem;'>"
    "CyberShield Analytics · Attack Analysis · Synthetic Karnataka Data · 2026"
    "</div>", unsafe_allow_html=True,
)
