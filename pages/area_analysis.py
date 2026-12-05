"""
pages/area_analysis.py
----------------------
CyberShield Analytics — Area Analysis
"""

import numpy as np
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from scipy import stats as _scipy_stats
from data_loader import load_data
from ui_helpers import inject_css, page_header, section_heading, sidebar_nav_header, PLOT_BASE as _BASE, PALETTE as _PAL

inject_css()

# ── Data ──────────────────────────────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def _load():
    return load_data()

df_full, _qr = _load()

if _qr.load_error:
    st.error(f"⚠️  Failed to load data: {_qr.load_error}")
    st.stop()

all_districts  = sorted(df_full["district"].unique())
all_attacks    = sorted(df_full["attack_type"].unique())

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    sidebar_nav_header("Area-wise Analysis")
    st.divider()

    # ── District selector ─────────────────────────────────────────────────────
    st.markdown("<p class='sec-label'>Select District</p>", unsafe_allow_html=True)
    sel_district = st.selectbox(
        "District",
        options=["All Karnataka"] + all_districts,
        index=0,
        label_visibility="collapsed",
        key="aa_district",
    )

    # ── Attack type filter ────────────────────────────────────────────────────
    st.markdown("<p class='sec-label'>Attack Type</p>", unsafe_allow_html=True)
    sel_attacks = st.multiselect(
        "Attack Type",
        options=all_attacks,
        default=all_attacks,
        label_visibility="collapsed",
        key="aa_attack",
    )
    active_attacks = sel_attacks if sel_attacks else all_attacks

    # ── Area type filter ──────────────────────────────────────────────────────
    st.markdown("<p class='sec-label'>Area Type</p>", unsafe_allow_html=True)
    all_area_types = sorted(df_full["area_type"].unique())
    sel_areas = st.multiselect(
        "Area Type",
        options=all_area_types,
        default=all_area_types,
        label_visibility="collapsed",
        key="aa_area",
    )
    active_areas = sel_areas if sel_areas else all_area_types

    st.divider()
    st.markdown(
        "<p style='color:#1e3a5f;font-size:0.68rem;'>Source: Synthetic Karnataka data · 500 records</p>",
        unsafe_allow_html=True,
    )

# ── Filter to attack + area type (but keep all districts visible in charts) ──
df_filtered = df_full[
    df_full["attack_type"].isin(active_attacks)
    & df_full["area_type"].isin(active_areas)
].copy()

# Subset for the drill-down (selected district only)
if sel_district == "All Karnataka":
    df_district = df_filtered.copy()
else:
    df_district = df_filtered[df_filtered["district"] == sel_district].copy()

# ── Page header ───────────────────────────────────────────────────────────────
scope_label = sel_district if sel_district != "All Karnataka" else "All Karnataka"
page_header("Area-wise Analysis", f"District-wise cyberattack patterns · scope: {scope_label}")
st.divider()

if len(df_filtered) == 0:
    st.info("No records match the current filters.", icon="🔍")
    st.stop()

n_all  = len(df_filtered)
n_dist = len(df_district)

# ═══════════════════════════════════════════════════════════════════════════════
# SECTION 1 — Interactive bar chart: attack counts by district
# ═══════════════════════════════════════════════════════════════════════════════
section_heading("📊", "District-wise Incident Analysis", "Attack counts per district")

bar_df = (
    df_filtered.groupby(["district", "attack_type"])
    .size()
    .reset_index(name="count")
    .sort_values(["district", "count"], ascending=[True, False])
)

# Highlight the selected district in the bar chart
if sel_district != "All Karnataka":
    # Put selected district last so it appears at the top of a horizontal chart
    dist_order = [d for d in sorted(bar_df["district"].unique()) if d != sel_district] + [sel_district]
else:
    dist_order = sorted(bar_df["district"].unique())

chart_mode = st.radio(
    "Bar orientation",
    options=["Grouped by District", "Stacked by Attack Type"],
    horizontal=True,
    label_visibility="collapsed",
    key="aa_bar_mode",
)
barmode = "group" if chart_mode == "Grouped by District" else "stack"

fig_bar = px.bar(
    bar_df,
    x="district",
    y="count",
    color="attack_type",
    barmode=barmode,
    category_orders={"district": dist_order, "attack_type": all_attacks},
    color_discrete_sequence=_PAL,
    labels={"district": "District", "count": "Incidents", "attack_type": "Attack Type"},
    hover_data={"count": True},
)

# Highlight selected district bar outlines
if sel_district != "All Karnataka":
    fig_bar.add_shape(
        type="rect",
        xref="x", yref="paper",
        x0=dist_order.index(sel_district) - 0.45,
        x1=dist_order.index(sel_district) + 0.45,
        y0=0, y1=1,
        line=dict(color="#3b82f6", width=2, dash="dot"),
        fillcolor="rgba(59,130,246,0.04)",
    )

fig_bar.update_layout(
    **_BASE,
    height=380,
    xaxis=dict(tickangle=-30, showgrid=False, categoryorder="array", categoryarray=dist_order),
    yaxis=dict(gridcolor="#1e3a5f"),
    legend=dict(orientation="h", yanchor="top", y=-0.22, title_text=""),
    bargap=0.18,
)
st.plotly_chart(fig_bar, use_container_width=True)


# ═══════════════════════════════════════════════════════════════════════════════
# SECTION 2 — Pie Chart: District-wise Distribution of Cyber Attacks
# ═══════════════════════════════════════════════════════════════════════════════
st.divider()
section_heading("🥧", "District-wise Distribution of Cyber Attacks", "Total incidents per district")

# Aggregate: total incidents per district from the filtered dataset
dist_pie_df = (
    df_filtered.groupby("district")
    .size()
    .reset_index(name="incidents")
    .sort_values("incidents", ascending=False)
)

# Colour palette matching the dark-blue dashboard theme
_PIE_COLORS = [
    "#3b82f6", "#06b6d4", "#10b981", "#f59e0b",
    "#6366f1", "#ef4444", "#8b5cf6", "#0ea5e9",
    "#14b8a6", "#f97316",
]

fig_dist_pie = go.Figure(
    go.Pie(
        labels=dist_pie_df["district"].tolist(),
        values=dist_pie_df["incidents"].tolist(),
        hole=0,                          # solid pie (not donut)
        marker=dict(
            colors=_PIE_COLORS[: len(dist_pie_df)],
            line=dict(color="#0d1b2a", width=2),
        ),
        textinfo="label+percent",
        textposition="outside",
        textfont=dict(size=12, color="#e2e8f0"),
        hovertemplate=(
            "<b>%{label}</b><br>"
            "Total Incidents: <b>%{value:,}</b><br>"
            "Share: <b>%{percent}</b>"
            "<extra></extra>"
        ),
        # Highlight the selected district slice with a pull-out effect
        pull=[
            0.08 if row["district"] == sel_district else 0
            for _, row in dist_pie_df.iterrows()
        ],
    )
)

fig_dist_pie.update_layout(
    **{k: v for k, v in _BASE.items() if k != "margin"},
    title=dict(
        text="District-wise Distribution of Cyber Attacks",
        font=dict(color="#e2e8f0", size=15, family="sans-serif"),
        x=0.5,
        xanchor="center",
    ),
    height=480,
    showlegend=True,
    legend=dict(
        orientation="v",
        yanchor="middle",
        y=0.5,
        xanchor="left",
        x=1.02,
        font=dict(color="#94a3b8", size=12),
        bgcolor="rgba(17,34,64,0.8)",
        bordercolor="#1e3a5f",
        borderwidth=1,
    ),
    margin=dict(l=20, r=180, t=60, b=20),
)

st.plotly_chart(fig_dist_pie, use_container_width=True)

# Caption explaining the chart
_total_shown = int(dist_pie_df["incidents"].sum())
st.caption(
    f"Showing **{len(dist_pie_df)}** districts · "
    f"**{_total_shown:,}** total incidents in the current filter selection. "
    + (f" Selected district **{sel_district}** is highlighted (pulled out)."
       if sel_district != "All Karnataka" else "")
)


# ═══════════════════════════════════════════════════════════════════════════════
# SECTION 3 — Statistical Insights: District-level
# ═══════════════════════════════════════════════════════════════════════════════
st.divider()
section_heading("📐", "Statistical Insights — District-level", "Loss & incident distributions across districts")

# ── Per-district aggregation ──────────────────────────────────────────────────
_dist_stats = (
    df_filtered.groupby("district")
    .agg(
        incidents=("report_id", "count"),
        total_loss=("estimated_loss_inr", "sum"),
        mean_loss=("estimated_loss_inr", "mean"),
        median_loss=("estimated_loss_inr", "median"),
        std_loss=("estimated_loss_inr", "std"),
        high_risk=("risk_level", lambda s: (s == "High").sum()),
    )
    .reset_index()
    .fillna(0)
)

# ── Z-scores for incidents (flags districts significantly above average) ──────
if len(_dist_stats) > 1:
    _inc_arr = _dist_stats["incidents"].values.astype(float)
    _dist_stats["incident_zscore"] = _scipy_stats.zscore(_inc_arr).round(2)
else:
    _dist_stats["incident_zscore"] = 0.0

# ── Summary stat cards ────────────────────────────────────────────────────────
_loss_all = df_filtered["estimated_loss_inr"]
_inc_per_dist = _dist_stats["incidents"]

def _si_card(label, value, note, accent="#3b82f6"):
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

_sc1, _sc2, _sc3, _sc4, _sc5, _sc6 = st.columns(6, gap="small")
_sc1.markdown(_si_card(
    "Mean Loss / Incident",
    f"₹{_loss_all.mean():,.0f}",
    "Average across all filtered records",
    "#3b82f6",
), unsafe_allow_html=True)
_sc2.markdown(_si_card(
    "Median Loss",
    f"₹{_loss_all.median():,.0f}",
    "Middle value — less skew-sensitive",
    "#6366f1",
), unsafe_allow_html=True)
_sc3.markdown(_si_card(
    "Std Dev (Loss)",
    f"₹{_loss_all.std():,.0f}",
    "Spread around the mean",
    "#f59e0b",
), unsafe_allow_html=True)
_sc4.markdown(_si_card(
    "Mean Incidents / Dist.",
    f"{_inc_per_dist.mean():.1f}",
    "Average incidents per district",
    "#10b981",
), unsafe_allow_html=True)
_sc5.markdown(_si_card(
    "Max Incidents (Dist.)",
    f"{int(_inc_per_dist.max()):,}",
    f"Most active: {_dist_stats.loc[_dist_stats['incidents'].idxmax(), 'district']}",
    "#ef4444",
), unsafe_allow_html=True)
_sc6.markdown(_si_card(
    "Mode (Attack Type)",
    str(df_filtered["attack_type"].mode().iloc[0]) if not df_filtered.empty else "—",
    "Most frequent attack type",
    "#06b6d4",
), unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Z-score table: districts ranked by incidents ──────────────────────────────
st.markdown("<p class='chart-label'>District Rankings — Incidents, Loss & Z-Score</p>", unsafe_allow_html=True)
st.caption(
    "Z-score measures how many standard deviations a district's incident count is "
    "above (+) or below (−) the district average. |Z| > 1.5 suggests an outlier district."
)

_disp_stats = _dist_stats[["district", "incidents", "incident_zscore",
                            "total_loss", "mean_loss", "median_loss",
                            "std_loss", "high_risk"]].copy()
_disp_stats = _disp_stats.sort_values("incidents", ascending=False).reset_index(drop=True)
_disp_stats.columns = [
    "District", "Incidents", "Z-Score (Incidents)",
    "Total Loss (₹)", "Mean Loss (₹)", "Median Loss (₹)",
    "Std Dev Loss (₹)", "High-Risk Count",
]
for col in ["Total Loss (₹)", "Mean Loss (₹)", "Median Loss (₹)", "Std Dev Loss (₹)"]:
    _disp_stats[col] = _disp_stats[col].apply(lambda v: f"₹{v:,.0f}")

def _zscore_color(val):
    try:
        z = float(val)
    except (ValueError, TypeError):
        return ""
    if z > 1.5:
        return "color:#ef4444;font-weight:700;"
    if z < -1.5:
        return "color:#10b981;font-weight:600;"
    return "color:#94a3b8;"

st.dataframe(
    _disp_stats.style.map(_zscore_color, subset=["Z-Score (Incidents)"]),
    use_container_width=True,
    hide_index=True,
    height=min(400, (len(_disp_stats) + 1) * 36 + 10),
)

# ── Insight callout ───────────────────────────────────────────────────────────
_outlier_dists = _dist_stats[_dist_stats["incident_zscore"].abs() > 1.5]["district"].tolist()
if _outlier_dists:
    st.markdown(
        f"<div class='disclaimer-box'>"
        f"🔍 <strong>Outlier Districts (|Z| &gt; 1.5):</strong> "
        f"{', '.join(_outlier_dists)} — these districts have incident counts "
        f"significantly different from the state average. Consider targeted investigation."
        f"</div>",
        unsafe_allow_html=True,
    )
else:
    st.info("No district has an unusually high or low incident count (all |Z| ≤ 1.5).", icon="✅")


# ═══════════════════════════════════════════════════════════════════════════════
# SECTION 4 — District drill-down (only shown when a specific district is chosen)
# ═══════════════════════════════════════════════════════════════════════════════
if sel_district != "All Karnataka":
    st.divider()
    st.markdown(
        f"<p class='sec-label'>Drill-down · {sel_district}</p>",
        unsafe_allow_html=True,
    )

    if n_dist == 0:
        st.info(f"No records for {sel_district} with the current filters.", icon="🔍")
    else:
        d1, d2 = st.columns(2, gap="medium")

        # ── Attack breakdown for the district ────────────────────────────────
        with d1:
            st.markdown(
                "<p style='color:#94a3b8;font-size:0.8rem;margin-bottom:4px;'>"
                "Attack Category Breakdown</p>",
                unsafe_allow_html=True,
            )
            atk_dist = df_district["attack_type"].value_counts().reset_index()
            atk_dist.columns = ["attack_type", "count"]
            fig_atk = px.bar(
                atk_dist.sort_values("count"),
                x="count",
                y="attack_type",
                orientation="h",
                color="count",
                color_continuous_scale=["#1e3a5f", "#3b82f6", "#06b6d4"],
                labels={"attack_type": "", "count": "Incidents"},
            )
            fig_atk.update_layout(
                **_BASE,
                height=300,
                coloraxis_showscale=False,
                yaxis=dict(showgrid=False),
                xaxis=dict(gridcolor="#1e3a5f"),
            )
            st.plotly_chart(fig_atk, use_container_width=True)

        # ── Area-type split ───────────────────────────────────────────────────
        with d2:
            st.markdown(
                "<p style='color:#94a3b8;font-size:0.8rem;margin-bottom:4px;'>"
                "Urban / Semi-Urban / Rural Split</p>",
                unsafe_allow_html=True,
            )
            area_dist = df_district["area_type"].value_counts().reset_index()
            area_dist.columns = ["area_type", "count"]
            fig_area = px.pie(
                area_dist,
                names="area_type",
                values="count",
                hole=0.55,
                color_discrete_sequence=["#3b82f6", "#f59e0b", "#10b981"],
            )
            fig_area.update_traces(textposition="outside", textinfo="percent+label")
            fig_area.update_layout(**_BASE, height=300, showlegend=False)
            st.plotly_chart(fig_area, use_container_width=True)

        d3, d4 = st.columns(2, gap="medium")

        # ── Top attack methods ────────────────────────────────────────────────
        with d3:
            st.markdown(
                "<p style='color:#94a3b8;font-size:0.8rem;margin-bottom:4px;'>"
                "Top Attack Methods</p>",
                unsafe_allow_html=True,
            )
            method_df = df_district["attack_method"].value_counts().head(8).reset_index()
            method_df.columns = ["method", "count"]
            fig_method = px.bar(
                method_df.sort_values("count"),
                x="count",
                y="method",
                orientation="h",
                color="count",
                color_continuous_scale=["#1e3a5f", "#6366f1", "#8b5cf6"],
                labels={"method": "", "count": "Incidents"},
            )
            fig_method.update_layout(
                **_BASE,
                height=300,
                coloraxis_showscale=False,
                yaxis=dict(showgrid=False),
                xaxis=dict(gridcolor="#1e3a5f"),
            )
            st.plotly_chart(fig_method, use_container_width=True)

        # ── Verification status for the district ─────────────────────────────
        with d4:
            st.markdown(
                "<p style='color:#94a3b8;font-size:0.8rem;margin-bottom:4px;'>"
                "Verification Status</p>",
                unsafe_allow_html=True,
            )
            STATUS_COLORS = {
                "Verified":     "#10b981",
                "Under Review": "#f59e0b",
                "Suspicious":   "#ef4444",
                "Duplicate":    "#6366f1",
            }
            verif_dist = df_district["verification_status"].value_counts().reset_index()
            verif_dist.columns = ["status", "count"]
            fig_verif = px.pie(
                verif_dist,
                names="status",
                values="count",
                hole=0.58,
                color="status",
                color_discrete_map=STATUS_COLORS,
            )
            fig_verif.update_traces(textposition="outside", textinfo="percent+label")
            fig_verif.update_layout(**_BASE, height=300, showlegend=False)
            st.plotly_chart(fig_verif, use_container_width=True)

        # ── Monthly trend for the district ────────────────────────────────────
        st.markdown(
            "<p style='color:#94a3b8;font-size:0.8rem;margin-bottom:4px;'>"
            "Monthly Incident Trend</p>",
            unsafe_allow_html=True,
        )
        monthly_dist = (
            df_district.groupby("year_month")
            .agg(incidents=("report_id", "count"), loss=("estimated_loss_inr", "sum"))
            .reset_index()
            .sort_values("year_month")
        )
        fig_monthly = go.Figure()
        fig_monthly.add_trace(
            go.Bar(
                x=monthly_dist["year_month"],
                y=monthly_dist["incidents"],
                name="Incidents",
                marker_color="#3b82f6",
                opacity=0.85,
            )
        )
        fig_monthly.add_trace(
            go.Scatter(
                x=monthly_dist["year_month"],
                y=monthly_dist["loss"],
                name="Est. Loss (₹)",
                yaxis="y2",
                mode="lines+markers",
                line=dict(color="#f59e0b", width=2),
                marker=dict(size=5),
            )
        )
        fig_monthly.update_layout(
            **_BASE,
            height=280,
            yaxis=dict(title="Incidents", gridcolor="#1e3a5f"),
            yaxis2=dict(title="Est. Loss (₹)", overlaying="y", side="right", showgrid=False),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            xaxis=dict(tickangle=-45, showgrid=False),
        )
        st.plotly_chart(fig_monthly, use_container_width=True)

        # ── Raw records for the district ──────────────────────────────────────
        with st.expander(f"📋  Records for {sel_district}  ({n_dist:,} rows)", expanded=False):
            display_cols = [
                "report_id", "report_date", "area_type",
                "attack_type", "attack_method", "contact_channel",
                "estimated_loss_inr", "risk_level", "resolution_status",
                "verification_status",
            ]
            st.dataframe(
                df_district[display_cols]
                .sort_values("report_date", ascending=False)
                .reset_index(drop=True),
                use_container_width=True,
                height=320,
            )

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown(
    "<div style='text-align:center;margin-top:36px;padding-top:14px;"
    "border-top:1px solid #1e3a5f;color:#334155;font-size:0.7rem;'>"
    "CyberShield Analytics · Synthetic Karnataka Data · 2026"
    "</div>",
    unsafe_allow_html=True,
)
