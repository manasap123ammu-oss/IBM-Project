"""
pages/report_verification.py
-----------------------------
CyberShield Analytics — Incident Verification Status

Shows summary cards, a pie chart, a bar chart, and an editable table where
users can change each row's verification_status via a dropdown.  Charts
update automatically after any change.

Data source: default dataset (always visible) or an uploaded CSV.
Automated checks remain available via the sidebar upload.
"""

import io
import pandas as pd
import plotly.express as px
import streamlit as st

from data_loader import load_data
from report_verifier import verify, _dominant_status, VERIFIED, UNDER_REVIEW, SUSPICIOUS, REQUIRED_COLUMNS, VerificationResult
from ui_helpers import inject_css, page_header, section_heading, sidebar_nav_header, PLOT_BASE as _BASE, PALETTE

inject_css()

# ── Colour / icon maps ────────────────────────────────────────────────────────
_STATUS_COLOR = {
    VERIFIED:     "#10b981",
    UNDER_REVIEW: "#f59e0b",
    SUSPICIOUS:   "#ef4444",
    "Duplicate":  "#6366f1",
}
_STATUS_ICON = {VERIFIED: "✅", UNDER_REVIEW: "🔍", SUSPICIOUS: "⚠️"}
_ALL_STATUSES = [VERIFIED, UNDER_REVIEW, SUSPICIOUS, "Duplicate"]

# ── Default dataset ───────────────────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def _load_default():
    return load_data()

_df_default, _qr = _load_default()

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    sidebar_nav_header("Incident Verification")
    st.divider()

    st.markdown("<p class='sec-label'>Upload a different CSV</p>", unsafe_allow_html=True)
    uploaded_file = st.file_uploader(
        "Upload CSV",
        type=["csv"],
        label_visibility="collapsed",
        key="rv_upload",
        help="Optionally upload a CSV to replace the default dataset on this page.",
    )
    if uploaded_file is None:
        st.caption("Showing default dataset · 500 records")

    st.divider()
    st.markdown("<p class='sec-label'>Automated Checks</p>", unsafe_allow_html=True)
    run_missing  = st.checkbox("Missing Fields",              value=True, key="rv_missing")
    run_dupes    = st.checkbox("Duplicate Records",           value=True, key="rv_dupes")
    run_dates    = st.checkbox("Invalid Dates",               value=True, key="rv_dates")
    run_values   = st.checkbox("Inconsistent Values",         value=True, key="rv_values")
    run_patterns = st.checkbox("Unusual Submission Patterns", value=True, key="rv_patterns")

    st.divider()
    with st.expander("Required columns", expanded=False):
        for col in REQUIRED_COLUMNS:
            st.caption(f"• {col}")

# ── Resolve working dataframe ─────────────────────────────────────────────────
_src_label = "Default Dataset"
_src_rows  = 0
_ann_df    = None   # annotated df from verifier (set only when file uploaded)

if uploaded_file is not None:
    try:
        _raw = pd.read_csv(io.BytesIO(uploaded_file.read()), dtype=str).reset_index(drop=True)
        _missing_cols = [c for c in REQUIRED_COLUMNS if c not in _raw.columns]
        if _missing_cols:
            st.warning(f"⚠️ Missing columns in uploaded file: `{', '.join(_missing_cols)}`  \nUsing default dataset instead.")
            _work_df = _df_default.copy()
        else:
            # Clean the uploaded frame the same way data_loader does
            _raw["report_date"] = pd.to_datetime(_raw["report_date"], errors="coerce").fillna(pd.Timestamp.today().normalize())
            _raw["estimated_loss_inr"] = pd.to_numeric(_raw["estimated_loss_inr"], errors="coerce").fillna(0)
            _raw["repeat_report_flag"] = pd.to_numeric(_raw["repeat_report_flag"], errors="coerce").fillna(0).astype(int)
            for _c in ["area_type","attack_type","attack_method","contact_channel","risk_level","resolution_status","verification_status"]:
                if _c in _raw.columns:
                    _raw[_c] = _raw[_c].fillna("Unknown").str.strip()
            _raw["year_month"] = _raw["report_date"].dt.to_period("M").astype(str)
            _raw["year"]       = _raw["report_date"].dt.year.astype(int)
            _work_df  = _raw.copy()
            _src_label = uploaded_file.name

            # Run automated verification checks
            with st.spinner("Running verification checks…"):
                _result: VerificationResult = verify(_raw)

            _active_check_map = {
                "Missing Fields":               run_missing,
                "Duplicate Records":            run_dupes,
                "Invalid Dates":                run_dates,
                "Inconsistent Values":          run_values,
                "Unusual Submission Patterns":  run_patterns,
            }
            _result.findings = [f for f in _result.findings if _active_check_map.get(f.check_name, True)]

            # Recompute row statuses after filter
            _row_sev: dict[int, list[str]] = {i: [] for i in range(_result.total_rows)}
            for _f in _result.findings:
                _row_sev[_f.row_index].append(_f.severity)
            _row_statuses = [_dominant_status(v) for v in _row_sev.values()]

            # Build annotated df
            _ann_df = _work_df.copy()
            _ann_df["_verification_status"] = _row_statuses
            _ann_df["_issues"] = [
                "; ".join(_f.detail for _f in _result.findings if _f.row_index == i) or "—"
                for i in range(_result.total_rows)
            ]
            # Override verification_status column with automated results
            _work_df["verification_status"] = _row_statuses
    except Exception as _exc:
        st.error(f"⚠️ Could not parse uploaded file: {_exc}")
        _work_df = _df_default.copy()
else:
    _work_df = _df_default.copy()

_src_rows = len(_work_df)

# ── Session state: editable status ────────────────────────────────────────────
# Key: identifies the current data source so edits reset on new upload
_state_key = f"verif_edits_{_src_label}_{_src_rows}"
if _state_key not in st.session_state:
    st.session_state[_state_key] = _work_df["verification_status"].tolist()

# Apply any previously saved edits back onto the working df
_work_df = _work_df.copy()
_work_df["verification_status"] = st.session_state[_state_key]

# ── Page header ───────────────────────────────────────────────────────────────
page_header("Incident Verification Status", "Review and update verification status for each incident report")
st.divider()

# ── Disclaimer (compact) ──────────────────────────────────────────────────────
st.markdown(
    "<div class='disclaimer-box'>"
    "⚠️ <strong>Note:</strong> Automated status values are computed by rule-based checks. "
    "They are <strong>not</strong> proof of authenticity or misconduct. "
    "All changes made in the table below are session-only and do not modify the original dataset."
    "</div>",
    unsafe_allow_html=True,
)
st.markdown("<br>", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 1 — Summary cards
# ══════════════════════════════════════════════════════════════════════════════
section_heading("📋", "Verification Summary", f"Source: {_src_label}")

_total      = len(_work_df)
_n_verified = int((_work_df["verification_status"] == VERIFIED).sum())
_n_review   = int((_work_df["verification_status"] == UNDER_REVIEW).sum())
_n_susp     = int((_work_df["verification_status"] == SUSPICIOUS).sum())
_n_dup      = int((_work_df["verification_status"] == "Duplicate").sum())

def _pct(n): return f"{n/_total*100:.1f}% of total" if _total else "—"

def _card(icon, label, value, sub, accent, bg="#112240"):
    return (
        f"<div style='background:{bg};border:1px solid {accent};"
        f"border-top:3px solid {accent};border-radius:12px;"
        f"padding:18px 20px;text-align:left;height:100%;box-sizing:border-box;'>"
        f"<div style='font-size:1.5rem;margin-bottom:6px;line-height:1;'>{icon}</div>"
        f"<div style='color:#94a3b8;font-size:0.68rem;letter-spacing:0.1em;"
        f"text-transform:uppercase;font-weight:700;margin-bottom:4px;'>{label}</div>"
        f"<div style='color:#f1f5f9;font-size:2rem;font-weight:900;line-height:1.1;"
        f"margin-bottom:4px;'>{value}</div>"
        f"<div style='color:#64748b;font-size:0.76rem;'>{sub}</div>"
        f"</div>"
    )

_c1, _c2, _c3, _c4, _c5 = st.columns(5, gap="medium")
_c1.markdown(_card("📋", "Total Reports",  f"{_total:,}",    f"Source: {_src_label}", "#3b82f6"), unsafe_allow_html=True)
_c2.markdown(_card("✅", "Verified",       f"{_n_verified:,}", _pct(_n_verified),      "#10b981"), unsafe_allow_html=True)
_c3.markdown(_card("🔍", "Under Review",   f"{_n_review:,}",  _pct(_n_review),        "#f59e0b"), unsafe_allow_html=True)
_c4.markdown(_card("⚠️", "Suspicious",    f"{_n_susp:,}",    _pct(_n_susp),          "#ef4444", "#1a0a0a"), unsafe_allow_html=True)
_c5.markdown(_card("🗂️", "Duplicate",     f"{_n_dup:,}",     _pct(_n_dup),           "#6366f1"), unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 2 — Charts (react to edited table)
# ══════════════════════════════════════════════════════════════════════════════
section_heading("📊", "Status Distribution", "Updates after table edits")

_vc = _work_df["verification_status"].value_counts().reset_index()
_vc.columns = ["status", "count"]
_vc["pct"] = (_vc["count"] / _total * 100).round(1)
_vc["label"] = _vc["status"] + " (" + _vc["pct"].astype(str) + "%)"

st.markdown("<p class='chart-label'>Share by Verification Status</p>", unsafe_allow_html=True)
_fig_pie = px.pie(
    _vc,
    names="status",
    values="count",
    hole=0.55,
    color="status",
    color_discrete_map=_STATUS_COLOR,
    custom_data=["pct"],
)
_fig_pie.update_traces(
    textposition="outside",
    textinfo="percent+label",
    textfont_size=11,
    hovertemplate="<b>%{label}</b><br>Count: %{value:,}<br>Share: %{customdata[0]:.1f}%<extra></extra>",
)
_fig_pie.update_layout(
    **{k: v for k, v in _BASE.items() if k != "margin"},
    margin=dict(l=16, r=16, t=48, b=48),
    height=340,
    showlegend=True,
    legend=dict(orientation="h", yanchor="top", y=-0.08),
)
st.plotly_chart(_fig_pie, use_container_width=True)

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 3 — Editable verification table
# ══════════════════════════════════════════════════════════════════════════════
st.divider()
section_heading("✏️", "Edit Verification Status", "Use the dropdown in each row to change a report's status")

st.caption(
    "Changes apply to this session only and update the charts above instantly. "
    "The original dataset is never modified."
)

# Build display frame with only the most useful columns
_display_cols = [c for c in [
    "report_id", "report_date", "district", "attack_type",
    "risk_level", "resolution_status", "estimated_loss_inr",
] if c in _work_df.columns]

_edit_df = _work_df[_display_cols + ["verification_status"]].copy()
_edit_df = _edit_df.reset_index(drop=True)

# Format date for readability
if "report_date" in _edit_df.columns:
    _edit_df["report_date"] = pd.to_datetime(_edit_df["report_date"], errors="coerce").dt.strftime("%Y-%m-%d")

# Configure column definitions for data_editor
_col_config = {
    "verification_status": st.column_config.SelectboxColumn(
        "Verification Status",
        options=_ALL_STATUSES,
        required=True,
        help="Select the correct verification status for this report.",
        width="medium",
    ),
    "report_id":          st.column_config.TextColumn("Report ID",    width="small"),
    "report_date":        st.column_config.TextColumn("Date",         width="small"),
    "district":           st.column_config.TextColumn("District",     width="small"),
    "attack_type":        st.column_config.TextColumn("Attack Type",  width="medium"),
    "risk_level":         st.column_config.TextColumn("Risk Level",   width="small"),
    "resolution_status":  st.column_config.TextColumn("Resolution",   width="small"),
    "estimated_loss_inr": st.column_config.NumberColumn("Est. Loss (₹)", format="₹%,.0f", width="small"),
}

_edited = st.data_editor(
    _edit_df,
    column_config=_col_config,
    use_container_width=True,
    hide_index=True,
    num_rows="fixed",
    key="rv_editor",
    height=420,
)

# Persist edits back to session state
_new_statuses = _edited["verification_status"].tolist()
if _new_statuses != st.session_state[_state_key]:
    st.session_state[_state_key] = _new_statuses
    st.rerun()

# ── Download edited table ─────────────────────────────────────────────────────
_csv_out = _edited.to_csv(index=False).encode("utf-8")
st.download_button(
    label="⬇  Download updated table (CSV)",
    data=_csv_out,
    file_name="verification_status_updated.csv",
    mime="text/csv",
    help="Downloads the table with your status changes applied.",
)
st.caption("⚠ The downloaded file contains session edits only — not an official audit record.")

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 4 — Automated check details (only shown when a file was uploaded)
# ══════════════════════════════════════════════════════════════════════════════
if _ann_df is not None:
    st.divider()
    section_heading("🔎", "Automated Check Details", f"{uploaded_file.name}")

    _check_names = [
        "Missing Fields", "Duplicate Records", "Invalid Dates",
        "Inconsistent Values", "Unusual Submission Patterns",
    ]
    _active_map = {
        "Missing Fields":               run_missing,
        "Duplicate Records":            run_dupes,
        "Invalid Dates":                run_dates,
        "Inconsistent Values":          run_values,
        "Unusual Submission Patterns":  run_patterns,
    }
    _chk_summary = {}
    for _f in _result.findings:
        _chk_summary[_f.check_name] = _chk_summary.get(_f.check_name, 0) + 1

    for _cn in _check_names:
        if not _active_map.get(_cn, True):
            continue
        _cf = [_f for _f in _result.findings if _f.check_name == _cn]
        _ni = len(_cf)
        _ico = "✅" if _ni == 0 else ("⚠️" if any(_f.severity == SUSPICIOUS for _f in _cf) else "🔍")
        with st.expander(f"{_ico}  {_cn}  —  {_ni} issue(s)", expanded=False):
            if _ni == 0:
                st.success("No issues detected.", icon="✅")
            else:
                _fdf = pd.DataFrame([
                    {"Row #": _f.row_index + 1, "Report ID": _f.report_id, "Severity": _f.severity, "Detail": _f.detail}
                    for _f in _cf
                ])
                def _style_sev(val):
                    return f"color:{_STATUS_COLOR.get(val, '#cbd5e1')};font-weight:600;"
                st.dataframe(_fdf.style.map(_style_sev, subset=["Severity"]), use_container_width=True, hide_index=True, height=min(380, _ni * 36 + 40))

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown(
    "<div style='text-align:center;margin-top:36px;padding-top:14px;"
    "border-top:1px solid #1e3a5f;color:#334155;font-size:0.7rem;'>"
    "CyberShield Analytics · Session edits only · Original data unmodified · 2026"
    "</div>",
    unsafe_allow_html=True,
)
