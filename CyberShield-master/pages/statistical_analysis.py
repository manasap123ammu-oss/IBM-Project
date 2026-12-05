"""
pages/statistical_analysis.py
------------------------------
CyberShield Analytics — Statistical Analysis

Dedicated deep-dive into the dataset's statistical properties:
  • Mean, Median, Mode — descriptive stat cards + bar comparison chart
  • Standard Deviation — histogram of estimated_loss_inr with normal-curve overlay
  • Z-Score — per-incident outlier detection, top-N scatter
  • P-Value — one-way ANOVA across attack types + Kruskal-Wallis
  • Histograms, Box plots, Comparison charts
  • Plain-language insight callouts for every result

All statistics are computed dynamically from the loaded dataset.
No values are hard-coded.
"""

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from scipy import stats as _stats

from data_loader import load_data
from ui_helpers import (
    inject_css, page_header, section_heading,
    sidebar_nav_header, PLOT_BASE as _BASE, PALETTE,
)

inject_css()

# ── Load data ─────────────────────────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def _load():
    return load_data()

df_full, _qr = _load()

if _qr.load_error:
    st.error(f"⚠️  Failed to load data: {_qr.load_error}")
    st.stop()

# ── Sidebar filters ───────────────────────────────────────────────────────────
all_attacks   = sorted(df_full["attack_type"].unique())
all_districts = sorted(df_full["district"].unique())

with st.sidebar:
    sidebar_nav_header("Statistical Analysis")
    st.divider()

    st.markdown("<p class='sec-label'>Target Variable</p>", unsafe_allow_html=True)
    target_col = st.selectbox(
        "Variable",
        options=["estimated_loss_inr", "repeat_report_flag"],
        format_func=lambda x: "Estimated Loss (₹)" if x == "estimated_loss_inr" else "Repeat Report Flag",
        label_visibility="collapsed",
        key="sa_target",
    )

    st.markdown("<p class='sec-label'>Group Variable</p>", unsafe_allow_html=True)
    group_col = st.selectbox(
        "Group by",
        options=["attack_type", "district", "risk_level", "area_type"],
        format_func=lambda x: {
            "attack_type": "Attack Type",
            "district": "District",
            "risk_level": "Risk Level",
            "area_type": "Area Type",
        }.get(x, x),
        label_visibility="collapsed",
        key="sa_group",
    )

    st.markdown("<p class='sec-label'>Attack Type Filter</p>", unsafe_allow_html=True)
    sel_attacks = st.multiselect(
        "Attack Type", options=all_attacks, default=all_attacks,
        label_visibility="collapsed", key="sa_attack",
    )
    active_attacks = sel_attacks if sel_attacks else all_attacks

    st.markdown("<p class='sec-label'>District Filter</p>", unsafe_allow_html=True)
    sel_districts = st.multiselect(
        "District", options=all_districts, default=all_districts,
        label_visibility="collapsed", key="sa_district",
    )
    active_districts = sel_districts if sel_districts else all_districts

    st.divider()
    st.caption("All statistics update with filter changes.")

# ── Apply filters ─────────────────────────────────────────────────────────────
df = df_full[
    df_full["attack_type"].isin(active_attacks)
    & df_full["district"].isin(active_districts)
].copy()

# ── Page header ───────────────────────────────────────────────────────────────
page_header("Statistical Analysis", "Descriptive statistics, distributions, outliers & significance tests")
st.divider()

if len(df) == 0:
    st.info("No records match the current filters.", icon="🔍")
    st.stop()

# ── Shared card helper ────────────────────────────────────────────────────────
def _card(label, value, note, accent="#3b82f6", bg="#0d1f35"):
    return (
        f"<div style='background:{bg};border:1px solid {accent};"
        f"border-left:5px solid {accent};border-radius:12px;"
        f"padding:18px 20px;height:100%;box-sizing:border-box;'>"
        f"<div style='color:#94a3b8;font-size:0.63rem;letter-spacing:0.11em;"
        f"text-transform:uppercase;font-weight:700;margin-bottom:5px;'>{label}</div>"
        f"<div style='color:#f1f5f9;font-size:1.65rem;font-weight:900;"
        f"line-height:1.1;margin-bottom:5px;letter-spacing:-0.02em;'>{value}</div>"
        f"<div style='color:#64748b;font-size:0.72rem;line-height:1.4;'>{note}</div>"
        f"</div>"
    )

def _insight(text: str, icon: str = "💡") -> None:
    st.markdown(
        f"<div style='background:#0a1628;border:1px solid #1e3a5f;"
        f"border-left:3px solid #3b82f6;border-radius:6px;"
        f"padding:10px 14px;margin-top:4px;'>"
        f"<span style='color:#60a5fa;font-size:0.8rem;'>{icon} <em>{text}</em></span>"
        f"</div>",
        unsafe_allow_html=True,
    )

# ── Working series ────────────────────────────────────────────────────────────
series = df[target_col].dropna().values.astype(float)
target_label = "Estimated Loss (₹)" if target_col == "estimated_loss_inr" else "Repeat Report Flag"
n = len(series)

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 1 — Mean, Median, Mode
# ══════════════════════════════════════════════════════════════════════════════
section_heading("📊", "Mean, Median & Mode", f"Central tendency of {target_label}")

_mean   = float(np.mean(series))
_median = float(np.median(series))
_mode_r = _stats.mode(series, keepdims=True)
_mode   = float(_mode_r.mode[0])
_mode_c = int(_mode_r.count[0])
_skew   = float(_stats.skew(series))

c1, c2, c3, c4 = st.columns(4, gap="medium")
c1.markdown(_card(
    "Mean",
    f"₹{_mean:,.0f}" if target_col == "estimated_loss_inr" else f"{_mean:.4f}",
    "Sum ÷ count — sensitive to outliers",
    "#3b82f6",
), unsafe_allow_html=True)
c2.markdown(_card(
    "Median",
    f"₹{_median:,.0f}" if target_col == "estimated_loss_inr" else f"{_median:.4f}",
    "50th percentile — robust to extremes",
    "#6366f1",
), unsafe_allow_html=True)
c3.markdown(_card(
    "Mode",
    f"₹{_mode:,.0f}" if target_col == "estimated_loss_inr" else f"{_mode:.4f}",
    f"Appears {_mode_c:,}× — most common value",
    "#10b981",
), unsafe_allow_html=True)
c4.markdown(_card(
    "Skewness",
    f"{_skew:.4f}",
    "0 = symmetric · > 0 = right-skewed · < 0 = left-skewed",
    "#f59e0b",
), unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# Mean vs Median vs Mode bar chart
_mmm_df = pd.DataFrame({
    "Statistic": ["Mean", "Median", "Mode"],
    "Value":     [_mean, _median, _mode],
    "Colour":    ["#3b82f6", "#6366f1", "#10b981"],
})
_fig_mmm = go.Figure(go.Bar(
    x=_mmm_df["Statistic"],
    y=_mmm_df["Value"],
    marker_color=_mmm_df["Colour"].tolist(),
    text=[f"₹{v:,.0f}" if target_col == "estimated_loss_inr" else f"{v:.4f}"
          for v in _mmm_df["Value"]],
    textposition="outside",
    textfont=dict(color="#e2e8f0", size=12),
    hovertemplate="<b>%{x}</b><br>Value: %{y:,.2f}<extra></extra>",
))
_fig_mmm.update_layout(
    **{k: v for k, v in _BASE.items() if k != "margin"},
    margin=dict(l=16, r=16, t=48, b=24),
    height=280,
    yaxis=dict(title=target_label, gridcolor="#1e3a5f"),
    xaxis=dict(showgrid=False),
    showlegend=False,
)
st.plotly_chart(_fig_mmm, use_container_width=True)

if _mean > _median:
    _insight(
        f"Mean ({_mean:,.0f}) > Median ({_median:,.0f}) — the distribution is right-skewed, "
        "meaning a few very high-loss incidents are pulling the average up. "
        "Median is the better 'typical' value here.",
        "💡",
    )
else:
    _insight(
        f"Mean ({_mean:,.0f}) ≈ Median ({_median:,.0f}) — the distribution is fairly symmetric.",
        "✅",
    )


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 2 — Standard Deviation & Distribution
# ══════════════════════════════════════════════════════════════════════════════
st.divider()
section_heading("📏", "Standard Deviation & Distribution", f"Spread of {target_label}")

_std  = float(np.std(series, ddof=1))
_var  = float(np.var(series, ddof=1))
_cv   = (_std / _mean * 100) if _mean != 0 else 0
_q1, _q3 = float(np.percentile(series, 25)), float(np.percentile(series, 75))
_iqr  = _q3 - _q1

d1, d2, d3, d4 = st.columns(4, gap="medium")
d1.markdown(_card(
    "Std Deviation",
    f"₹{_std:,.0f}" if target_col == "estimated_loss_inr" else f"{_std:.4f}",
    "Avg distance from the mean",
    "#ef4444",
), unsafe_allow_html=True)
d2.markdown(_card(
    "Variance",
    f"₹{_var:,.0f}" if target_col == "estimated_loss_inr" else f"{_var:.4f}",
    "Std Dev²  — squared spread",
    "#f59e0b",
), unsafe_allow_html=True)
d3.markdown(_card(
    "IQR (Q3−Q1)",
    f"₹{_iqr:,.0f}" if target_col == "estimated_loss_inr" else f"{_iqr:.4f}",
    f"Q1=₹{_q1:,.0f} · Q3=₹{_q3:,.0f}" if target_col == "estimated_loss_inr"
    else f"Q1={_q1:.3f} · Q3={_q3:.3f}",
    "#06b6d4",
), unsafe_allow_html=True)
d4.markdown(_card(
    "Coeff. of Variation",
    f"{_cv:.1f}%",
    "Std Dev / Mean — relative spread",
    "#8b5cf6",
), unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# Histogram + normal-curve overlay
_h_col1, _h_col2 = st.columns([2, 1], gap="medium")

with _h_col1:
    st.markdown("<p class='chart-label'>Histogram with Normal Curve Overlay</p>", unsafe_allow_html=True)
    _counts, _bin_edges = np.histogram(series, bins=30)
    _bin_centres = (_bin_edges[:-1] + _bin_edges[1:]) / 2
    _bin_width   = _bin_edges[1] - _bin_edges[0]
    # Normal PDF scaled to histogram counts
    _x_norm = np.linspace(series.min(), series.max(), 300)
    _y_norm = _stats.norm.pdf(_x_norm, _mean, _std) * n * _bin_width

    _fig_hist = go.Figure()
    _fig_hist.add_trace(go.Bar(
        x=_bin_centres, y=_counts,
        marker_color="#3b82f6", opacity=0.75, name="Frequency",
        hovertemplate="Range: %{x:,.0f}<br>Count: %{y}<extra></extra>",
    ))
    _fig_hist.add_trace(go.Scatter(
        x=_x_norm, y=_y_norm,
        mode="lines", name="Normal Curve",
        line=dict(color="#f59e0b", width=2.5),
    ))
    _fig_hist.add_vline(x=_mean,   line_color="#3b82f6", line_dash="dash",
                        annotation_text=" Mean",   annotation_font_color="#3b82f6",  line_width=1.5)
    _fig_hist.add_vline(x=_median, line_color="#6366f1", line_dash="dot",
                        annotation_text=" Median", annotation_font_color="#6366f1", line_width=1.5)
    _fig_hist.update_layout(
        **{k: v for k, v in _BASE.items() if k != "margin"},
        margin=dict(l=16, r=16, t=48, b=24),
        height=320,
        xaxis=dict(title=target_label, showgrid=False),
        yaxis=dict(title="Count", gridcolor="#1e3a5f"),
        legend=dict(orientation="h", yanchor="top", y=-0.14),
    )
    st.plotly_chart(_fig_hist, use_container_width=True)

with _h_col2:
    st.markdown("<p class='chart-label'>Box Plot</p>", unsafe_allow_html=True)
    _fig_box = go.Figure(go.Box(
        y=series,
        boxpoints="outliers",
        marker=dict(color="#ef4444", size=4),
        line=dict(color="#3b82f6"),
        fillcolor="#112240",
        name=target_label,
        hovertemplate=f"{target_label}: %{{y:,.0f}}<extra></extra>",
    ))
    _fig_box.update_layout(
        **{k: v for k, v in _BASE.items() if k != "margin"},
        margin=dict(l=16, r=16, t=48, b=24),
        height=320,
        yaxis=dict(title=target_label, gridcolor="#1e3a5f"),
        xaxis=dict(visible=False),
        showlegend=False,
    )
    st.plotly_chart(_fig_box, use_container_width=True)

_insight(
    f"Std Dev = ₹{_std:,.0f}. Data within 1 SD of the mean covers ~68% of incidents (empirical rule). "
    f"CV = {_cv:.1f}% — {'high variability between incidents' if _cv > 50 else 'moderate variability'}. "
    f"The IQR (₹{_iqr:,.0f}) excludes extreme outliers and shows the middle 50% spread.",
)


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 3 — Z-Score Outlier Detection
# ══════════════════════════════════════════════════════════════════════════════
st.divider()
section_heading("🔍", "Z-Score — Outlier Detection", "Which incidents are statistically unusual?")

st.caption(
    "Z-score = (value − mean) / std dev. "
    "Values with |Z| > 2 are uncommon (~5% of a normal distribution). "
    "|Z| > 3 are rare outliers (~0.3%)."
)

# Guard: zscore requires std > 0; fall back to zeros if series is constant
_z_raw = _stats.zscore(series)
_z_raw = np.where(np.isnan(_z_raw), 0.0, _z_raw)   # replace NaN with 0

df_z = df.copy().reset_index(drop=True)
df_z["z_score"] = _z_raw
df_z["abs_z"]   = np.abs(_z_raw)
df_z["z_category"] = pd.cut(
    df_z["abs_z"],
    bins=[-np.inf, 1.0, 2.0, 3.0, np.inf],
    labels=["Normal (|Z|≤1)", "Moderate (1<|Z|≤2)", "High (2<|Z|≤3)", "Extreme (|Z|>3)"],
).astype(str)   # convert Categorical → str so column access is always reliable

_z1, _z2, _z3, _z4 = st.columns(4, gap="medium")
_n_norm    = int((df_z["abs_z"] <= 1.0).sum())
_n_mod     = int(((df_z["abs_z"] > 1.0) & (df_z["abs_z"] <= 2.0)).sum())
_n_high    = int(((df_z["abs_z"] > 2.0) & (df_z["abs_z"] <= 3.0)).sum())
_n_extreme = int((df_z["abs_z"] > 3.0).sum())

_z1.markdown(_card("Normal |Z| ≤ 1",   f"{_n_norm:,}",    f"{_n_norm/n*100:.1f}% of records",   "#10b981"), unsafe_allow_html=True)
_z2.markdown(_card("Moderate |Z| ≤ 2", f"{_n_mod:,}",     f"{_n_mod/n*100:.1f}% of records",    "#f59e0b"), unsafe_allow_html=True)
_z3.markdown(_card("High |Z| ≤ 3",     f"{_n_high:,}",    f"{_n_high/n*100:.1f}% of records",   "#ef4444"), unsafe_allow_html=True)
_z4.markdown(_card("Extreme |Z| > 3",  f"{_n_extreme:,}", f"{_n_extreme/n*100:.1f}% of records", "#6366f1", "#1a0a0a"), unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# Z-score scatter
_zc1, _zc2 = st.columns([3, 2], gap="medium")

with _zc1:
    st.markdown("<p class='chart-label'>Z-Score per Incident (sorted by value)</p>", unsafe_allow_html=True)
    _z_sorted = df_z.sort_values(target_col).reset_index(drop=True)
    _z_sorted["index"] = range(len(_z_sorted))
    _z_color_map = {
        "Normal (|Z|≤1)":   "#10b981",
        "Moderate (1<|Z|≤2)": "#f59e0b",
        "High (2<|Z|≤3)":   "#ef4444",
        "Extreme (|Z|>3)":  "#6366f1",
    }
    _fig_zscat = px.scatter(
        _z_sorted,
        x="index",
        y="z_score",
        color="z_category",
        color_discrete_map=_z_color_map,
        hover_data={
            "report_id": True,
            target_col: ":,.0f",
            "z_score": ":.3f",
            "z_category": True,
            "index": False,
        },
        labels={"index": "Incident Index (sorted)", "z_score": "Z-Score", "z_category": "Category"},
    )
    _fig_zscat.add_hline(y=2,  line_color="#f59e0b", line_dash="dot", line_width=1,
                         annotation_text=" Z=+2", annotation_font_color="#f59e0b")
    _fig_zscat.add_hline(y=-2, line_color="#f59e0b", line_dash="dot", line_width=1)
    _fig_zscat.add_hline(y=3,  line_color="#ef4444", line_dash="dash", line_width=1,
                         annotation_text=" Z=+3", annotation_font_color="#ef4444")
    _fig_zscat.add_hline(y=-3, line_color="#ef4444", line_dash="dash", line_width=1)
    _fig_zscat.update_layout(
        **{k: v for k, v in _BASE.items() if k != "margin"},
        margin=dict(l=16, r=16, t=48, b=24),
        height=320,
        yaxis=dict(title="Z-Score", gridcolor="#1e3a5f", zeroline=True, zerolinecolor="#334155"),
        xaxis=dict(title="Incident Index", showgrid=False),
        legend=dict(orientation="h", yanchor="top", y=-0.18),
    )
    st.plotly_chart(_fig_zscat, use_container_width=True)

with _zc2:
    st.markdown("<p class='chart-label'>Z-Score Category Distribution</p>", unsafe_allow_html=True)
    _zcat_counts = df_z["z_category"].value_counts()
    _zcat_df = pd.DataFrame({"category": _zcat_counts.index.tolist(),
                              "count": _zcat_counts.values.tolist()})
    _fig_zcat = px.pie(
        _zcat_df,
        names="category",
        values="count",
        hole=0.5,
        color="category",
        color_discrete_map=_z_color_map,
    )
    _fig_zcat.update_traces(textposition="outside", textinfo="percent+label", textfont_size=10)
    _fig_zcat.update_layout(
        **{k: v for k, v in _BASE.items() if k != "margin"},
        margin=dict(l=16, r=16, t=48, b=48),
        height=320,
        showlegend=False,
    )
    st.plotly_chart(_fig_zcat, use_container_width=True)

# Top outlier table  — sort BEFORE column selection so abs_z is still present
if _n_extreme + _n_high > 0:
    _display_cols = [c for c in
                     ["report_id", "district", "attack_type", target_col, "z_score", "z_category"]
                     if c in df_z.columns]
    _top_outliers = (
        df_z[df_z["abs_z"] > 2.0]
        .sort_values("abs_z", ascending=False)
        .head(15)
        [_display_cols]
        .reset_index(drop=True)
    )
    with st.expander(f"🚨 Top Outlier Incidents (|Z| > 2) — {len(df_z[df_z['abs_z']>2]):,} records", expanded=False):
        st.dataframe(_top_outliers, use_container_width=True, hide_index=True, height=min(420, (len(_top_outliers)+1)*36+10))

_insight(
    f"{_n_extreme} incident(s) have |Z| > 3 — these are statistical outliers with unusually high or low "
    f"{target_label} compared to the dataset average. "
    f"{_n_mod + _n_high} more fall in the 1–3 range (moderate to high deviation).",
    "🔍",
)


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 4 — P-Value: Group Comparison (ANOVA + Kruskal-Wallis)
# ══════════════════════════════════════════════════════════════════════════════
st.divider()
section_heading("📉", f"P-Value — Group Comparison by {group_col.replace('_', ' ').title()}",
                "One-way ANOVA & Kruskal-Wallis tests")

st.caption(
    f"Tests whether '{target_label}' differs significantly across groups of '{group_col}'. "
    "ANOVA assumes roughly normal groups; Kruskal-Wallis is the non-parametric alternative. "
    "p < 0.05 → statistically significant difference between groups."
)

# Build groups
_groups = {
    grp: gdf[target_col].dropna().values.astype(float)
    for grp, gdf in df.groupby(group_col)
    if len(gdf) >= 2
}

if len(_groups) >= 2:
    # One-way ANOVA
    _f_stat, _p_anova = _stats.f_oneway(*_groups.values())
    # Kruskal-Wallis
    _h_stat, _p_kw    = _stats.kruskal(*_groups.values())

    _sig_anova = _p_anova < 0.05
    _sig_kw    = _p_kw    < 0.05

    _p1, _p2, _p3, _p4 = st.columns(4, gap="medium")
    _p1.markdown(_card(
        "ANOVA F-Statistic", f"{_f_stat:.4f}",
        "Ratio of between-group to within-group variance",
        "#3b82f6",
    ), unsafe_allow_html=True)
    _p2.markdown(_card(
        "ANOVA p-value", f"{_p_anova:.4f}",
        "✅ Significant (< 0.05)" if _sig_anova else "⚠️ Not significant (≥ 0.05)",
        "#10b981" if _sig_anova else "#ef4444",
    ), unsafe_allow_html=True)
    _p3.markdown(_card(
        "Kruskal-Wallis H", f"{_h_stat:.4f}",
        "Non-parametric equivalent to ANOVA F",
        "#6366f1",
    ), unsafe_allow_html=True)
    _p4.markdown(_card(
        "K-W p-value", f"{_p_kw:.4f}",
        "✅ Significant (< 0.05)" if _sig_kw else "⚠️ Not significant (≥ 0.05)",
        "#10b981" if _sig_kw else "#ef4444",
    ), unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Group-level stats bar chart
    st.markdown(f"<p class='chart-label'>Mean {target_label} per {group_col.replace('_',' ').title()}</p>",
                unsafe_allow_html=True)

    _grp_df = (
        df.groupby(group_col)[target_col]
        .agg(mean="mean", median="median", std="std", count="count")
        .reset_index()
        .fillna(0)
        .sort_values("mean", ascending=True)
    )
    _grp_df.columns = [group_col, "Mean", "Median", "Std Dev", "Count"]

    _fig_grp = go.Figure()
    _fig_grp.add_trace(go.Bar(
        name="Mean",
        y=_grp_df[group_col].astype(str),
        x=_grp_df["Mean"],
        orientation="h",
        marker_color="#3b82f6",
        opacity=0.85,
        error_x=dict(
            type="data",
            array=_grp_df["Std Dev"].tolist(),
            color="#94a3b8",
            thickness=1.5,
            width=4,
        ),
        hovertemplate="<b>%{y}</b><br>Mean: %{x:,.0f}<br>±SD shown as error bars<extra></extra>",
    ))
    _fig_grp.add_trace(go.Scatter(
        name="Median",
        y=_grp_df[group_col].astype(str),
        x=_grp_df["Median"],
        mode="markers",
        marker=dict(symbol="diamond", size=10, color="#f59e0b"),
        hovertemplate="<b>%{y}</b><br>Median: %{x:,.0f}<extra></extra>",
    ))
    _fig_grp.update_layout(
        **{k: v for k, v in _BASE.items() if k != "margin"},
        margin=dict(l=16, r=16, t=48, b=24),
        height=max(280, len(_grp_df) * 38 + 60),
        yaxis=dict(showgrid=False),
        xaxis=dict(title=target_label, gridcolor="#1e3a5f"),
        legend=dict(orientation="h", yanchor="top", y=-0.14),
        barmode="overlay",
    )
    st.plotly_chart(_fig_grp, use_container_width=True)

    # Box plots per group
    st.markdown(f"<p class='chart-label'>Box Plot — {target_label} by {group_col.replace('_',' ').title()}</p>",
                unsafe_allow_html=True)
    _fig_gbox = px.box(
        df,
        x=group_col,
        y=target_col,
        color=group_col,
        points=False,
        color_discrete_sequence=PALETTE,
        labels={group_col: group_col.replace("_", " ").title(), target_col: target_label},
    )
    _fig_gbox.update_layout(
        **{k: v for k, v in _BASE.items() if k != "margin"},
        margin=dict(l=16, r=16, t=48, b=48),
        height=320,
        xaxis=dict(tickangle=-20, showgrid=False),
        yaxis=dict(gridcolor="#1e3a5f"),
        showlegend=False,
    )
    st.plotly_chart(_fig_gbox, use_container_width=True)

    _insight(
        f"ANOVA p={_p_anova:.4f} · Kruskal-Wallis p={_p_kw:.4f}. "
        + (
            f"Both tests agree: {target_label} differs significantly across {group_col} groups. "
            "At least one group has a meaningfully different distribution."
            if _sig_anova and _sig_kw else
            f"No statistically significant difference found (p ≥ 0.05). "
            f"{target_label} is roughly similar across {group_col} groups."
        ),
        "📉",
    )
else:
    st.info(f"Need at least 2 groups for statistical testing. Adjust filters.", icon="ℹ️")


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 5 — Full Descriptive Summary Table
# ══════════════════════════════════════════════════════════════════════════════
st.divider()
section_heading("📋", "Full Descriptive Statistics Summary", f"All key stats for {target_label}")

_q_pcts = [0, 5, 10, 25, 50, 75, 90, 95, 100]
_q_vals = np.percentile(series, _q_pcts)
_desc_df = pd.DataFrame({
    "Statistic": [
        "Count", "Mean", "Median", "Mode",
        "Std Dev", "Variance", "IQR",
        "Skewness", "Kurtosis",
        "Min (0th)", "P5", "P10", "Q1 (25th)", "Q2 (50th)",
        "Q3 (75th)", "P90", "P95", "Max (100th)",
        "Coeff. of Variation",
    ],
    "Value": [
        f"{n:,}",
        f"₹{_mean:,.2f}" if target_col == "estimated_loss_inr" else f"{_mean:.4f}",
        f"₹{_median:,.2f}" if target_col == "estimated_loss_inr" else f"{_median:.4f}",
        f"₹{_mode:,.2f}" if target_col == "estimated_loss_inr" else f"{_mode:.4f}",
        f"₹{_std:,.2f}" if target_col == "estimated_loss_inr" else f"{_std:.4f}",
        f"₹{_var:,.2f}" if target_col == "estimated_loss_inr" else f"{_var:.4f}",
        f"₹{_iqr:,.2f}" if target_col == "estimated_loss_inr" else f"{_iqr:.4f}",
        f"{_skew:.4f}",
        f"{float(_stats.kurtosis(series)):.4f}",
        *[f"₹{v:,.2f}" if target_col == "estimated_loss_inr" else f"{v:.4f}" for v in _q_vals],
        f"{_cv:.2f}%",
    ],
    "What it means": [
        "Total number of records analysed",
        "Average value across all incidents",
        "Middle value — not affected by outliers",
        f"Most common value (appears {_mode_c}×)",
        "Average deviation from the mean",
        "Squared std dev — penalises large deviations",
        "Span of the middle 50% of data",
        "Positive = right-tailed, negative = left-tailed",
        "Positive = heavy tails, negative = lighter than normal",
        "Lowest observed value",
        "5th percentile",
        "10th percentile",
        "25th percentile (Q1)",
        "50th percentile (median)",
        "75th percentile (Q3)",
        "90th percentile",
        "95th percentile",
        "Highest observed value",
        "Relative variability (Std Dev / Mean)",
    ],
})

st.dataframe(_desc_df, use_container_width=True, hide_index=True,
             height=min(700, (len(_desc_df) + 1) * 36 + 10))


# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown(
    "<div style='text-align:center;margin-top:36px;padding-top:14px;"
    "border-top:1px solid #1e3a5f;color:#334155;font-size:0.7rem;'>"
    "CyberShield Analytics · Statistical Analysis · Synthetic Karnataka Data · 2026"
    "</div>",
    unsafe_allow_html=True,
)
