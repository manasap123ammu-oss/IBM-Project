"""
pages/incident_reports.py
--------------------------
CyberShield Analytics — Incident Reports

Browse, filter, search and download the full incident dataset.
"""

import streamlit as st
import pandas as pd
from data_loader import load_data
from ui_helpers import inject_css, page_header, section_heading, sidebar_nav_header

inject_css()

# ── Data ──────────────────────────────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def _load():
    return load_data()

df_full, _qr = _load()

if _qr.load_error:
    st.error(f"⚠️  Failed to load data: {_qr.load_error}")
    st.stop()

all_districts = sorted(df_full["district"].unique())
all_attacks   = sorted(df_full["attack_type"].unique())
all_risk      = sorted(df_full["risk_level"].unique())
all_status    = sorted(df_full["resolution_status"].unique())

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    sidebar_nav_header("Incident Reports")
    st.divider()

    st.markdown("<p class='sec-label'>District</p>", unsafe_allow_html=True)
    sel_dist = st.multiselect("District", options=all_districts, default=all_districts,
                               label_visibility="collapsed", key="ir_dist")
    active_dist = sel_dist if sel_dist else all_districts

    st.markdown("<p class='sec-label'>Attack Type</p>", unsafe_allow_html=True)
    sel_atk = st.multiselect("Attack Type", options=all_attacks, default=all_attacks,
                              label_visibility="collapsed", key="ir_atk")
    active_atk = sel_atk if sel_atk else all_attacks

    st.markdown("<p class='sec-label'>Risk Level</p>", unsafe_allow_html=True)
    sel_risk = st.multiselect("Risk Level", options=all_risk, default=all_risk,
                               label_visibility="collapsed", key="ir_risk")
    active_risk = sel_risk if sel_risk else all_risk

    st.markdown("<p class='sec-label'>Resolution Status</p>", unsafe_allow_html=True)
    sel_res = st.multiselect("Resolution", options=all_status, default=all_status,
                              label_visibility="collapsed", key="ir_res")
    active_res = sel_res if sel_res else all_status

    st.markdown("<p class='sec-label'>Date Range</p>", unsafe_allow_html=True)
    date_min = df_full["report_date"].min().date()
    date_max = df_full["report_date"].max().date()
    sel_from = st.date_input("From", value=date_min, min_value=date_min,
                              max_value=date_max, key="ir_from")
    sel_to   = st.date_input("To",   value=date_max, min_value=date_min,
                              max_value=date_max, key="ir_to")

    st.divider()
    st.caption("Filters apply to table and download.")

# ── Filter ────────────────────────────────────────────────────────────────────
if sel_from > sel_to:
    sel_from, sel_to = sel_to, sel_from

df = df_full[
    df_full["district"].isin(active_dist)
    & df_full["attack_type"].isin(active_atk)
    & df_full["risk_level"].isin(active_risk)
    & df_full["resolution_status"].isin(active_res)
    & (df_full["report_date"].dt.date >= sel_from)
    & (df_full["report_date"].dt.date <= sel_to)
].copy()

# ── Page header ───────────────────────────────────────────────────────────────
page_header("Incident Reports", "Browse, filter, and download incident records")
st.divider()

# ── KPI cards ─────────────────────────────────────────────────────────────────
_n_match   = len(df)
_n_total   = len(df_full)
_loss_sum  = df["estimated_loss_inr"].sum()
_loss_str  = (
    f"₹{_loss_sum/1e5:.2f} L" if _loss_sum >= 1e5
    else f"₹{_loss_sum:,.0f}"
)
_n_high    = int((df["risk_level"] == "High").sum())
_n_res     = int((df["resolution_status"] == "Resolved").sum())
_res_pct   = f"{_n_res / _n_match * 100:.1f}% resolved" if _n_match else "—"

def _ir_card(icon, label, value, note, accent, bg="#0d1f35"):
    return (
        f"<div style='"
        f"background:{bg};"
        f"border:1px solid {accent};"
        f"border-left:5px solid {accent};"
        f"border-radius:12px;"
        f"padding:20px 22px;"
        f"height:100%;"
        f"box-sizing:border-box;"
        f"'>"
        f"<div style='font-size:1.5rem;line-height:1;margin-bottom:8px;'>{icon}</div>"
        f"<div style='"
        f"color:#94a3b8;"
        f"font-size:0.65rem;"
        f"letter-spacing:0.12em;"
        f"text-transform:uppercase;"
        f"font-weight:700;"
        f"margin-bottom:6px;"
        f"'>{label}</div>"
        f"<div style='"
        f"color:#f1f5f9;"
        f"font-size:1.9rem;"
        f"font-weight:900;"
        f"line-height:1.1;"
        f"margin-bottom:6px;"
        f"letter-spacing:-0.02em;"
        f"'>{value}</div>"
        f"<div style='"
        f"color:#64748b;"
        f"font-size:0.73rem;"
        f"line-height:1.4;"
        f"'>{note}</div>"
        f"</div>"
    )

k1, k2, k3, k4 = st.columns(4, gap="medium")
k1.markdown(_ir_card(
    "📋", "Matching Records",
    f"{_n_match:,}",
    f"of {_n_total:,} total records",
    "#3b82f6",
), unsafe_allow_html=True)
k2.markdown(_ir_card(
    "💰", "Total Loss (Est.)",
    _loss_str,
    "Combined estimated financial loss",
    "#f59e0b",
), unsafe_allow_html=True)
k3.markdown(_ir_card(
    "🔴", "High-Risk",
    f"{_n_high:,}",
    f"{_n_high/_n_match*100:.1f}% of matching records" if _n_match else "No data",
    "#ef4444", "#1a0a0a",
), unsafe_allow_html=True)
k4.markdown(_ir_card(
    "✅", "Resolved",
    f"{_n_res:,}",
    _res_pct,
    "#10b981",
), unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Records table ─────────────────────────────────────────────────────────────
section_heading("📋", "Cyber Incident Records", f"{len(df):,} records")

if len(df) == 0:
    st.info("No records match the current filters.", icon="🔍")
    st.stop()

DISPLAY_COLS = [
    "report_id", "report_date", "district", "area_type",
    "attack_type", "attack_method", "contact_channel",
    "estimated_loss_inr", "risk_level", "resolution_status",
    "verification_status", "repeat_report_flag", "source",
]
display_df = df[DISPLAY_COLS].sort_values("report_date", ascending=False).reset_index(drop=True)

st.dataframe(display_df, use_container_width=True, height=480)

# ── Download ──────────────────────────────────────────────────────────────────
csv_bytes = display_df.to_csv(index=False).encode("utf-8")
st.download_button(
    label="⬇  Download filtered records as CSV",
    data=csv_bytes,
    file_name="cybershield_filtered_incidents.csv",
    mime="text/csv",
)
st.caption(
    "⚠ This dataset is synthetic practice data. "
    "Do not use for official reporting or legal purposes."
)

# ── Summary cards ─────────────────────────────────────────────────────────────
section_heading("📊", "Quick Summary")
s1, s2, s3 = st.columns(3, gap="medium")

with s1:
    top_dist = df["district"].value_counts().head(5).reset_index()
    top_dist.columns = ["District", "Incidents"]
    st.markdown("<p class='sec-label'>Top 5 Districts</p>", unsafe_allow_html=True)
    st.dataframe(top_dist, use_container_width=True, hide_index=True)

with s2:
    top_atk = df["attack_type"].value_counts().reset_index()
    top_atk.columns = ["Attack Type", "Incidents"]
    st.markdown("<p class='sec-label'>By Attack Type</p>", unsafe_allow_html=True)
    st.dataframe(top_atk, use_container_width=True, hide_index=True)

with s3:
    res_summary = df["resolution_status"].value_counts().reset_index()
    res_summary.columns = ["Status", "Count"]
    res_summary["Pct"] = (res_summary["Count"] / len(df) * 100).round(1).astype(str) + "%"
    st.markdown("<p class='sec-label'>Resolution Breakdown</p>", unsafe_allow_html=True)
    st.dataframe(res_summary, use_container_width=True, hide_index=True)

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown(
    "<div style='text-align:center;margin-top:36px;padding-top:14px;"
    "border-top:1px solid #1e3a5f;color:#334155;font-size:0.7rem;'>"
    "CyberShield Analytics · Incident Reports · Synthetic Data · 2026"
    "</div>", unsafe_allow_html=True,
)
