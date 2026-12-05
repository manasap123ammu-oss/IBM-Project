"""
pages/overview.py
-----------------
CyberShield Analytics — Overview Dashboard

KPI cards:  Total Incidents · Verified · Pending (Under Review) · Suspicious
Charts:     Attack-type distribution  ·  District-wise incident bar
            Incidents over time (monthly)  ·  Risk × Resolution stacked bar
Filters:    District  ·  Attack Type  ·  Date range  (sidebar)
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from data_loader import load_data
from ui_helpers import inject_css, page_header, section_heading, sidebar_nav_header, PLOT_BASE, PALETTE as _PALETTE

inject_css()


# ── Data ──────────────────────────────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def _load() -> tuple:
    return load_data()


df_full, _qr = _load()

if _qr.load_error:
    st.error(f"⚠️  Failed to load data: {_qr.load_error}")
    st.stop()

# ── Sidebar — Filters ─────────────────────────────────────────────────────────
with st.sidebar:
    sidebar_nav_header("Dashboard Overview")
    st.divider()

    # ── CSV Upload ────────────────────────────────────────────────────────────
    st.markdown(
        "<div class='upload-panel'>"
        "<p class='upload-panel-title'>📂 Upload Dataset (.CSV)</p>"
        "</div>",
        unsafe_allow_html=True,
    )
    uploaded_file = st.file_uploader(
        "Upload CSV",
        type=["csv"],
        label_visibility="collapsed",
        key="ov_upload",
        help="Upload a cyber-incident CSV. Must contain required columns. "
             "Original dataset remains default when no file is uploaded.",
    )

    if uploaded_file is not None:
        try:
            import io as _io
            _raw = pd.read_csv(_io.BytesIO(uploaded_file.read()), dtype=str)
            # Validate required columns
            _required = [
                "report_id", "report_date", "district", "area_type",
                "attack_type", "attack_method", "contact_channel",
                "estimated_loss_inr", "risk_level", "resolution_status",
                "verification_status",
            ]
            _missing_cols = [c for c in _required if c not in _raw.columns]
            if _missing_cols:
                st.error(
                    f"⚠️ Invalid CSV — missing columns:  \n`{', '.join(_missing_cols)}`"
                )
                st.caption("Using default dataset instead.")
                # fall through to default df_full
            else:
                # Clean the uploaded data the same way data_loader does
                _raw["report_date"] = pd.to_datetime(
                    _raw["report_date"], errors="coerce"
                ).fillna(pd.Timestamp.today().normalize())
                _raw["estimated_loss_inr"] = (
                    pd.to_numeric(_raw["estimated_loss_inr"], errors="coerce").fillna(0)
                )
                _raw["repeat_report_flag"] = (
                    pd.to_numeric(_raw["repeat_report_flag"], errors="coerce")
                    .fillna(0).astype(int)
                )
                for _col in ["area_type","attack_type","attack_method","contact_channel",
                             "risk_level","resolution_status","verification_status"]:
                    if _col in _raw.columns:
                        _raw[_col] = _raw[_col].fillna("Unknown").str.strip()
                _raw["year_month"] = _raw["report_date"].dt.to_period("M").astype(str)
                _raw["year"]       = _raw["report_date"].dt.year.astype(int)
                df_full = _raw.copy()

                st.success(
                    f"✅ **{uploaded_file.name}** loaded  \n"
                    f"{len(df_full):,} rows · {len(df_full.columns)} columns"
                )
                with st.expander("Preview (first 5 rows)", expanded=False):
                    st.dataframe(df_full.head(5), use_container_width=True, hide_index=True)

                # ── Uploaded Report Overview (shown in main area) ─────────────
                st.session_state["_uploaded_report"] = {
                    "name":    uploaded_file.name,
                    "df":      df_full.copy(),
                }
        except Exception as _exc:
            st.error(f"⚠️ Could not parse file: {_exc}")
            st.caption("Using default dataset instead.")
    else:
        st.caption("Using default dataset · 500 synthetic records")

    st.divider()

    # ── District filter ───────────────────────────────────────────────────────
    st.markdown("<p class='sec-label'>District</p>", unsafe_allow_html=True)
    all_districts = sorted(df_full["district"].unique())
    sel_districts = st.multiselect(
        "District",
        options=all_districts,
        default=all_districts,
        label_visibility="collapsed",
        key="ov_district",
    )

    # ── Attack type filter ────────────────────────────────────────────────────
    st.markdown("<p class='sec-label'>Attack Type</p>", unsafe_allow_html=True)
    all_attacks = sorted(df_full["attack_type"].unique())
    sel_attacks = st.multiselect(
        "Attack Type",
        options=all_attacks,
        default=all_attacks,
        label_visibility="collapsed",
        key="ov_attack",
    )

    # ── Date range filter ─────────────────────────────────────────────────────
    st.markdown("<p class='sec-label'>Date Range</p>", unsafe_allow_html=True)
    date_min = df_full["report_date"].min().date()
    date_max = df_full["report_date"].max().date()
    sel_date_from = st.date_input(
        "From",
        value=date_min,
        min_value=date_min,
        max_value=date_max,
        key="ov_date_from",
    )
    sel_date_to = st.date_input(
        "To",
        value=date_max,
        min_value=date_min,
        max_value=date_max,
        key="ov_date_to",
    )

    st.divider()

    # ── Data quality summary ──────────────────────────────────────────────────
    st.markdown("<p class='sec-label'>📋 Dataset</p>", unsafe_allow_html=True)
    dq1, dq2 = st.columns(2)
    dq1.metric("Records", f"{_qr.total_records:,}")
    dq2.metric("Columns", f"{_qr.total_columns}")

    if _qr.total_missing_before > 0:
        with st.expander(f"Missing: {_qr.total_missing_before}", expanded=False):
            _s = _qr.missing_before[_qr.missing_before > 0]
            mv = pd.DataFrame({"column": _s.index.tolist(), "missing": _s.values.tolist()})
            st.dataframe(mv, use_container_width=True, hide_index=True)
    else:
        st.caption("✅ No missing values")

    st.markdown(
        "<p style='color:#1e3a5f;font-size:0.68rem;margin-top:6px;'>Original CSV unmodified</p>",
        unsafe_allow_html=True,
    )


# ── Apply filters ─────────────────────────────────────────────────────────────
# Guard: if user clears a multiselect completely, fall back to all values
active_districts = sel_districts if sel_districts else all_districts
active_attacks   = sel_attacks   if sel_attacks   else all_attacks

# Ensure date ordering is sane
if sel_date_from > sel_date_to:
    sel_date_from, sel_date_to = sel_date_to, sel_date_from

df = df_full[
    df_full["district"].isin(active_districts)
    & df_full["attack_type"].isin(active_attacks)
    & (df_full["report_date"].dt.date >= sel_date_from)
    & (df_full["report_date"].dt.date <= sel_date_to)
].copy()


# ── Page header ───────────────────────────────────────────────────────────────
page_header("Dashboard Overview", "Karnataka · Cyber Incident Intelligence · filtered snapshot")
st.divider()


# ── Helper: empty-state guard ─────────────────────────────────────────────────
def _no_data():
    st.info("No records match the current filters. Adjust the sidebar to show data.", icon="🔍")


# ── Dashboard Statistics (4 prominent KPI cards) ─────────────────────────────
total_incidents  = len(df)
total_loss       = df["estimated_loss_inr"].sum()
high_risk        = int((df["risk_level"] == "High").sum())
resolved_n       = int((df["resolution_status"] == "Resolved").sum())
resolution_rate  = resolved_n / total_incidents * 100 if total_incidents else 0

# Keep verification counts for downstream use
verified   = int((df["verification_status"] == "Verified").sum())
pending    = int((df["verification_status"] == "Under Review").sum())
suspicious = int((df["verification_status"] == "Suspicious").sum())
duplicate  = int((df["verification_status"] == "Duplicate").sum())

def _pct(n): return f"{n/len(df_full)*100:.1f}% of all" if len(df_full) else "—"

def _fmt_loss(v: float) -> str:
    if v >= 1e7: return f"₹{v/1e7:.2f} Cr"
    if v >= 1e5: return f"₹{v/1e5:.2f} L"
    return f"₹{v:,.0f}"

def _stat_card(icon, label, value, sub, accent, bg="#112240"):
    return f"""
<div style="background:{bg};border:1px solid {accent};border-top:3px solid {accent};
border-radius:12px;padding:20px 22px;text-align:left;height:100%;box-sizing:border-box;">
  <div style="font-size:1.6rem;margin-bottom:8px;line-height:1;">{icon}</div>
  <div style="color:#94a3b8;font-size:0.7rem;letter-spacing:0.1em;
text-transform:uppercase;font-weight:700;margin-bottom:6px;">{label}</div>
  <div style="color:#f1f5f9;font-size:2.1rem;font-weight:900;line-height:1.1;
margin-bottom:6px;letter-spacing:-0.01em;">{value}</div>
  <div style="color:#64748b;font-size:0.76rem;line-height:1.5;">{sub}</div>
</div>"""

k1, k2, k3, k4 = st.columns(4, gap="medium")
k1.markdown(_stat_card(
    "📋", "Total Incidents", f"{total_incidents:,}",
    f"{_pct(total_incidents)} records &nbsp;·&nbsp; "
    f"{len(active_districts)} district(s)",
    "#3b82f6",
), unsafe_allow_html=True)

k2.markdown(_stat_card(
    "💰", "Est. Financial Loss", _fmt_loss(total_loss),
    f"Combined across {total_incidents:,} incidents",
    "#f59e0b",
), unsafe_allow_html=True)

k3.markdown(_stat_card(
    "🔴", "High-Risk Cases", f"{high_risk:,}",
    f"{high_risk/total_incidents*100:.1f}% of filtered incidents"
    if total_incidents else "No data",
    "#ef4444",
    "#1a0a0a",
), unsafe_allow_html=True)

k4.markdown(_stat_card(
    "✅", "Resolution Rate", f"{resolution_rate:.1f}%",
    f"{resolved_n:,} resolved of {total_incidents:,} reports",
    "#10b981",
), unsafe_allow_html=True)

# Secondary info row
info_col, _, badge_col = st.columns([3, 1, 1])
info_col.caption(
    f"📅 {sel_date_from.strftime('%d %b %Y')} → {sel_date_to.strftime('%d %b %Y')}  ·  "
    f"Districts: **{len(active_districts)}**  ·  Attack types: **{len(active_attacks)}**"
)
badge_col.markdown(
    f"<div style='background:#1e293b;border:1px solid #334155;border-radius:8px;"
    f"padding:6px 10px;text-align:center;font-size:0.78rem;color:#94a3b8;'>"
    f"🗂️ Duplicate&nbsp;&nbsp;<b style='color:#e2e8f0;'>{duplicate:,}</b></div>",
    unsafe_allow_html=True,
)

st.markdown("<br>", unsafe_allow_html=True)

if total_incidents == 0:
    _no_data()
    st.stop()


# ══════════════════════════════════════════════════════════════════════════════
# KEY HIGHLIGHTS — 8 insight cards, fully filter-reactive
# ══════════════════════════════════════════════════════════════════════════════
section_heading("🔑", "Key Incident Highlights", "Updates with filter changes")

# ── Calculations (all from filtered df) ──────────────────────────────────────

# 1. Total incidents
_total = total_incidents  # already computed above

# 2. Most affected district
_dist_counts   = df["district"].value_counts()
_top_district  = _dist_counts.index[0] if not _dist_counts.empty else "—"
_top_dist_n    = int(_dist_counts.iloc[0]) if not _dist_counts.empty else 0

# 3. Most common attack type
_atk_counts    = df["attack_type"].value_counts()
_top_attack    = _atk_counts.index[0] if not _atk_counts.empty else "—"
_top_attack_n  = int(_atk_counts.iloc[0]) if not _atk_counts.empty else 0

# 4. Total financial loss
_total_loss    = df["estimated_loss_inr"].sum()

# 5. High-risk incidents
_high_risk     = int((df["risk_level"] == "High").sum())
_high_risk_pct = _high_risk / _total * 100 if _total else 0

# 6. Most affected month
_month_counts  = df["year_month"].value_counts()
_top_month     = _month_counts.index[0] if not _month_counts.empty else "—"
_top_month_n   = int(_month_counts.iloc[0]) if not _month_counts.empty else 0

# 7. Resolved incidents
_resolved      = int((df["resolution_status"] == "Resolved").sum())
_resolved_pct  = _resolved / _total * 100 if _total else 0

# 8. Pending incidents (In Progress + Reported — not yet closed)
_pending_inc   = int(df["resolution_status"].isin(["In Progress", "Reported"]).sum())
_pending_pct   = _pending_inc / _total * 100 if _total else 0

# ── Helper: format large numbers ──────────────────────────────────────────────
def _fmt_inr(val: float) -> str:
    """Format INR value as ₹X.XX Cr / ₹X.XX L / ₹X,XXX."""
    if val >= 1e7:
        return f"₹{val/1e7:.2f} Cr"
    if val >= 1e5:
        return f"₹{val/1e5:.2f} L"
    return f"₹{val:,.0f}"

# ── Render the 8 cards ────────────────────────────────────────────────────────
def _highlight_card(icon: str, title: str, value: str, desc: str,
                    accent: str = "#3b82f6") -> str:
    return (
        f"<div style='background:#112240;border:1px solid #1e3a5f;"
        f"border-left:4px solid {accent};border-radius:10px;"
        f"padding:16px 18px;height:100%;box-sizing:border-box;'>"
        f"<div style='font-size:1.5rem;margin-bottom:4px;'>{icon}</div>"
        f"<div style='color:#94a3b8;font-size:0.68rem;letter-spacing:0.08em;"
        f"text-transform:uppercase;margin-bottom:6px;'>{title}</div>"
        f"<div style='color:#e2e8f0;font-size:1.45rem;font-weight:700;"
        f"line-height:1.2;margin-bottom:6px;'>{value}</div>"
        f"<div style='color:#475569;font-size:0.74rem;line-height:1.5;'>{desc}</div>"
        f"</div>"
    )

# Row A — 4 cards
hA1, hA2, hA3, hA4 = st.columns(4, gap="small")
hA1.markdown(
    _highlight_card(
        "📋", "Total Cyber Incidents",
        f"{_total:,}",
        f"Filtered from {len(df_full):,} total records · "
        f"{_total/len(df_full)*100:.1f}% of full dataset",
        "#3b82f6",
    ), unsafe_allow_html=True,
)
hA2.markdown(
    _highlight_card(
        "📍", "Most Affected District",
        _top_district,
        f"{_top_dist_n:,} incidents · highest in current selection",
        "#6366f1",
    ), unsafe_allow_html=True,
)
hA3.markdown(
    _highlight_card(
        "⚔️", "Most Common Attack",
        _top_attack,
        f"{_top_attack_n:,} cases · "
        f"{_top_attack_n/_total*100:.1f}% of filtered incidents" if _total else "No data",
        "#ef4444",
    ), unsafe_allow_html=True,
)
hA4.markdown(
    _highlight_card(
        "💰", "Total Financial Loss",
        _fmt_inr(_total_loss),
        f"Combined estimated loss across {_total:,} incidents",
        "#f59e0b",
    ), unsafe_allow_html=True,
)

st.markdown("<div style='margin-top:10px;'></div>", unsafe_allow_html=True)

# Row B — 4 cards
hB1, hB2, hB3, hB4 = st.columns(4, gap="small")
hB1.markdown(
    _highlight_card(
        "🔴", "High-Risk Incidents",
        f"{_high_risk:,}",
        f"{_high_risk_pct:.1f}% of filtered incidents classified High Risk",
        "#ef4444",
    ), unsafe_allow_html=True,
)
hB2.markdown(
    _highlight_card(
        "📅", "Most Affected Month",
        _top_month,
        f"{_top_month_n:,} incidents reported in this month",
        "#06b6d4",
    ), unsafe_allow_html=True,
)
hB3.markdown(
    _highlight_card(
        "✅", "Resolved Incidents",
        f"{_resolved:,}",
        f"{_resolved_pct:.1f}% resolution rate on filtered incidents",
        "#10b981",
    ), unsafe_allow_html=True,
)
hB4.markdown(
    _highlight_card(
        "🕐", "Pending Incidents",
        f"{_pending_inc:,}",
        f"{_pending_pct:.1f}% still In Progress or Reported",
        "#f59e0b",
    ), unsafe_allow_html=True,
)

st.markdown("<br>", unsafe_allow_html=True)
st.divider()

# ── Row 1 — Attack type (donut) + District-wise bar ───────────────────────────
section_heading("📊", "Cyber Incident Statistics")
row1_l, row1_r = st.columns([2, 3], gap="medium")

with row1_l:
    st.markdown("<p class='chart-label'>Attack Type Distribution</p>", unsafe_allow_html=True)
    atk = df["attack_type"].value_counts().reset_index()
    atk.columns = ["attack_type", "count"]
    fig_donut = px.pie(
        atk,
        names="attack_type",
        values="count",
        hole=0.52,
        color_discrete_sequence=_PALETTE,
    )
    fig_donut.update_traces(
        textposition="outside",
        textinfo="percent+label",
        textfont_size=11,
    )
    fig_donut.update_layout(
        **PLOT_BASE,
        height=360,
        showlegend=False,
    )
    st.plotly_chart(fig_donut, use_container_width=True)

with row1_r:
    st.markdown("<p class='chart-label'>Incidents by District (top 15)</p>", unsafe_allow_html=True)
    dist_df = (
        df.groupby("district")
        .agg(
            incidents=("report_id", "count"),
            loss=("estimated_loss_inr", "sum"),
            high_risk=("risk_level", lambda s: (s == "High").sum()),
        )
        .reset_index()
        .sort_values("incidents", ascending=True)
        .tail(15)
    )
    fig_dist = px.bar(
        dist_df,
        x="incidents",
        y="district",
        orientation="h",
        color="loss",
        color_continuous_scale=["#1e3a5f", "#3b82f6", "#06b6d4"],
        hover_data={"high_risk": True, "loss": ":,.0f"},
        labels={
            "incidents": "Incidents",
            "district": "",
            "loss": "Est. Loss (₹)",
            "high_risk": "High-Risk",
        },
    )
    fig_dist.update_layout(
        **PLOT_BASE,
        height=360,
        coloraxis_colorbar=dict(title="Loss (₹)", tickformat=",.0f"),
        xaxis=dict(showgrid=True, gridcolor="#1e3a5f"),
        yaxis=dict(showgrid=False),
    )
    st.plotly_chart(fig_dist, use_container_width=True)


# ── Row 2 — Monthly trend + Risk × Resolution ─────────────────────────────────
section_heading("📈", "Monthly Incident Trends & Risk Level Assessment")
row2_l, row2_r = st.columns([3, 2], gap="medium")

with row2_l:
    st.markdown("<p class='chart-label'>Monthly Incident Trend</p>", unsafe_allow_html=True)
    monthly = (
        df.groupby("year_month")
        .agg(incidents=("report_id", "count"), loss=("estimated_loss_inr", "sum"))
        .reset_index()
        .sort_values("year_month")
    )
    fig_trend = go.Figure()
    fig_trend.add_trace(
        go.Bar(
            x=monthly["year_month"],
            y=monthly["incidents"],
            name="Incidents",
            marker_color="#3b82f6",
            opacity=0.85,
        )
    )
    fig_trend.add_trace(
        go.Scatter(
            x=monthly["year_month"],
            y=monthly["loss"],
            name="Est. Loss (₹)",
            yaxis="y2",
            mode="lines+markers",
            line=dict(color="#f59e0b", width=2),
            marker=dict(size=4),
        )
    )
    fig_trend.update_layout(
        **PLOT_BASE,
        height=320,
        yaxis=dict(title="Incidents", gridcolor="#1e3a5f", showgrid=True),
        yaxis2=dict(
            title="Est. Loss (₹)",
            overlaying="y",
            side="right",
            showgrid=False,
        ),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        xaxis=dict(tickangle=-45, showgrid=False),
    )
    st.plotly_chart(fig_trend, use_container_width=True)

with row2_r:
    st.markdown("<p class='chart-label'>Risk Level × Resolution Status</p>", unsafe_allow_html=True)
    pivot = (
        df.groupby(["risk_level", "resolution_status"])
        .size()
        .reset_index(name="count")
    )
    fig_stack = px.bar(
        pivot,
        x="risk_level",
        y="count",
        color="resolution_status",
        barmode="stack",
        category_orders={"risk_level": ["High", "Medium", "Low"]},
        color_discrete_sequence=_PALETTE,
        labels={
            "count": "Incidents",
            "risk_level": "Risk Level",
            "resolution_status": "Status",
        },
    )
    fig_stack.update_layout(
        **PLOT_BASE,
        height=320,
        legend=dict(orientation="h", yanchor="top", y=-0.18),
        xaxis=dict(showgrid=False),
        yaxis=dict(gridcolor="#1e3a5f"),
    )
    st.plotly_chart(fig_stack, use_container_width=True)


# ── Row 3 — Verification status breakdown ────────────────────────────────────
section_heading("🔍", "Incident Verification Status")
row3_l, row3_r = st.columns([1, 2], gap="medium")

with row3_l:
    # Donut showing Verified / Under Review / Suspicious / Duplicate
    verif_df = df["verification_status"].value_counts().reset_index()
    verif_df.columns = ["status", "count"]
    STATUS_COLORS = {
        "Verified":     "#10b981",
        "Under Review": "#f59e0b",
        "Suspicious":   "#ef4444",
        "Duplicate":    "#6366f1",
    }
    fig_verif = px.pie(
        verif_df,
        names="status",
        values="count",
        hole=0.6,
        color="status",
        color_discrete_map=STATUS_COLORS,
    )
    fig_verif.update_traces(textposition="outside", textinfo="percent+label")
    fig_verif.update_layout(**PLOT_BASE, height=280, showlegend=False)
    st.plotly_chart(fig_verif, use_container_width=True)

with row3_r:
    # Stacked bar: verification status per attack type
    vxa = (
        df.groupby(["attack_type", "verification_status"])
        .size()
        .reset_index(name="count")
    )
    fig_vxa = px.bar(
        vxa,
        x="attack_type",
        y="count",
        color="verification_status",
        barmode="stack",
        color_discrete_map=STATUS_COLORS,
        labels={
            "attack_type": "Attack Type",
            "count": "Incidents",
            "verification_status": "Status",
        },
    )
    fig_vxa.update_layout(
        **PLOT_BASE,
        height=280,
        xaxis=dict(tickangle=-30, showgrid=False),
        yaxis=dict(gridcolor="#1e3a5f"),
        legend=dict(orientation="h", yanchor="top", y=-0.3),
    )
    st.plotly_chart(fig_vxa, use_container_width=True)


# ── Raw records (collapsed) ───────────────────────────────────────────────────
st.divider()
with st.expander(f"📋  Incident Records  ({total_incidents:,} rows)", expanded=False):
    display_cols = [
        "report_id", "report_date", "district", "area_type",
        "attack_type", "attack_method", "contact_channel",
        "estimated_loss_inr", "risk_level", "resolution_status",
        "verification_status", "repeat_report_flag",
    ]
    st.dataframe(
        df[display_cols]
        .sort_values("report_date", ascending=False)
        .reset_index(drop=True),
        use_container_width=True,
        height=380,
    )

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown(
    "<div style='text-align:center;margin-top:36px;padding-top:14px;"
    "border-top:1px solid #1e3a5f;color:#334155;font-size:0.7rem;'>"
    "CyberShield Analytics · Synthetic Karnataka Data · 2026"
    "</div>",
    unsafe_allow_html=True,
)


# ══════════════════════════════════════════════════════════════════════════════
# UPLOADED CSV REPORT — rendered only when a file has been uploaded
# ══════════════════════════════════════════════════════════════════════════════
_report = st.session_state.get("_uploaded_report")
if _report:
    _rdf  = _report["df"]
    _name = _report["name"]

    st.markdown("<br>", unsafe_allow_html=True)
    st.divider()

    section_heading(
        "📂", "Uploaded Report Analysis",
        f"{_name}",
    )

    # ── Disclaimer ────────────────────────────────────────────────────────────
    st.markdown(
        "<div class='disclaimer-box'>"
        "⚠️ <strong>Note:</strong> The overview below is generated from the uploaded file. "
        "Automated checks are not proof of data authenticity. "
        "Verify the source independently before acting on these findings."
        "</div>",
        unsafe_allow_html=True,
    )
    st.markdown("<br>", unsafe_allow_html=True)

    # ── Summary KPI cards ─────────────────────────────────────────────────────
    _r_total      = len(_rdf)
    _r_cols       = len(_rdf.columns)
    _r_loss       = float(_rdf["estimated_loss_inr"].sum()) if "estimated_loss_inr" in _rdf.columns else 0.0
    _r_high       = int((_rdf["risk_level"] == "High").sum())     if "risk_level"   in _rdf.columns else 0
    _r_med        = int((_rdf["risk_level"] == "Medium").sum())   if "risk_level"   in _rdf.columns else 0
    _r_low        = int((_rdf["risk_level"] == "Low").sum())      if "risk_level"   in _rdf.columns else 0
    _r_resolved   = int((_rdf["resolution_status"] == "Resolved").sum()) if "resolution_status" in _rdf.columns else 0
    _r_res_rate   = _r_resolved / _r_total * 100 if _r_total else 0.0

    _rk1, _rk2, _rk3, _rk4 = st.columns(4, gap="medium")
    _rk1.markdown(
        _stat_card("📋", "Total Incidents", f"{_r_total:,}", f"{_r_cols} columns in file", "#3b82f6"),
        unsafe_allow_html=True,
    )
    _rk2.markdown(
        _stat_card("💰", "Est. Financial Loss", _fmt_inr(_r_loss), f"Across {_r_total:,} records", "#f59e0b"),
        unsafe_allow_html=True,
    )
    _rk3.markdown(
        _stat_card("🔴", "High-Risk Cases", f"{_r_high:,}",
                   f"Medium: {_r_med:,} · Low: {_r_low:,}", "#ef4444", "#1a0a0a"),
        unsafe_allow_html=True,
    )
    _rk4.markdown(
        _stat_card("✅", "Resolution Rate", f"{_r_res_rate:.1f}%",
                   f"{_r_resolved:,} resolved of {_r_total:,}", "#10b981"),
        unsafe_allow_html=True,
    )

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Chart 1 + Chart 2 (Verification Status · Risk Level) ─────────────────
    section_heading("🔍", "Verification & Risk Distribution")
    _rc1, _rc2 = st.columns(2, gap="medium")

    _STATUS_COLORS = {
        "Verified":     "#10b981",
        "Under Review": "#f59e0b",
        "Suspicious":   "#ef4444",
        "Duplicate":    "#6366f1",
    }
    _RISK_COLORS = {"High": "#ef4444", "Medium": "#f59e0b", "Low": "#10b981"}

    with _rc1:
        st.markdown("<p class='chart-label'>Verification Status</p>", unsafe_allow_html=True)
        if "verification_status" in _rdf.columns:
            _vs = _rdf["verification_status"].value_counts().reset_index()
            _vs.columns = ["status", "count"]
            _fig_vs = px.pie(
                _vs,
                names="status",
                values="count",
                hole=0.55,
                color="status",
                color_discrete_map=_STATUS_COLORS,
            )
            _fig_vs.update_traces(
                textposition="outside",
                textinfo="percent+label",
                textfont_size=11,
            )
            _fig_vs.update_layout(
                **{k: v for k, v in PLOT_BASE.items() if k != "margin"},
                margin=dict(l=16, r=16, t=48, b=48),
                height=320,
                showlegend=True,
                legend=dict(orientation="h", yanchor="top", y=-0.08),
            )
            st.plotly_chart(_fig_vs, use_container_width=True)
        else:
            st.caption("Column `verification_status` not found in uploaded file.")

    with _rc2:
        st.markdown("<p class='chart-label'>Risk Level Breakdown</p>", unsafe_allow_html=True)
        if "risk_level" in _rdf.columns:
            _rl = _rdf["risk_level"].value_counts().reset_index()
            _rl.columns = ["level", "count"]
            _fig_rl = px.pie(
                _rl,
                names="level",
                values="count",
                hole=0.55,
                color="level",
                color_discrete_map=_RISK_COLORS,
            )
            _fig_rl.update_traces(
                textposition="outside",
                textinfo="percent+label",
                textfont_size=11,
            )
            _fig_rl.update_layout(
                **{k: v for k, v in PLOT_BASE.items() if k != "margin"},
                margin=dict(l=16, r=16, t=48, b=48),
                height=320,
                showlegend=True,
                legend=dict(orientation="h", yanchor="top", y=-0.08),
            )
            st.plotly_chart(_fig_rl, use_container_width=True)
        else:
            st.caption("Column `risk_level` not found in uploaded file.")

    # ── Chart 3 + Chart 4 (District bar · Attack Type pie) ───────────────────
    section_heading("📊", "Incidents by District & Attack Type")
    _rc3, _rc4 = st.columns([3, 2], gap="medium")

    with _rc3:
        st.markdown("<p class='chart-label'>Incidents by District</p>", unsafe_allow_html=True)
        if "district" in _rdf.columns:
            _dbc = (
                _rdf.groupby("district")
                .agg(incidents=("report_id", "count"), loss=("estimated_loss_inr", "sum"))
                .reset_index()
                .sort_values("incidents", ascending=True)
                .tail(15)
            )
            _fig_dbc = px.bar(
                _dbc,
                x="incidents",
                y="district",
                orientation="h",
                color="loss",
                color_continuous_scale=["#1e3a5f", "#3b82f6", "#06b6d4"],
                labels={
                    "incidents": "Incidents",
                    "district": "",
                    "loss": "Est. Loss (₹)",
                },
                hover_data={"loss": ":,.0f"},
            )
            _fig_dbc.update_layout(
                **{k: v for k, v in PLOT_BASE.items() if k != "margin"},
                margin=dict(l=16, r=16, t=48, b=24),
                height=340,
                coloraxis_colorbar=dict(title="Loss (₹)", tickformat=",.0f"),
                xaxis=dict(showgrid=True, gridcolor="#1e3a5f"),
                yaxis=dict(showgrid=False),
            )
            st.plotly_chart(_fig_dbc, use_container_width=True)
        else:
            st.caption("Column `district` not found in uploaded file.")

    with _rc4:
        st.markdown("<p class='chart-label'>Attack Type Distribution</p>", unsafe_allow_html=True)
        if "attack_type" in _rdf.columns:
            _atk = _rdf["attack_type"].value_counts().reset_index()
            _atk.columns = ["attack_type", "count"]
            _fig_atk = px.pie(
                _atk,
                names="attack_type",
                values="count",
                hole=0.50,
                color_discrete_sequence=_PALETTE,
            )
            _fig_atk.update_traces(
                textposition="outside",
                textinfo="percent+label",
                textfont_size=10,
            )
            _fig_atk.update_layout(
                **{k: v for k, v in PLOT_BASE.items() if k != "margin"},
                margin=dict(l=16, r=16, t=48, b=48),
                height=340,
                showlegend=False,
            )
            st.plotly_chart(_fig_atk, use_container_width=True)
        else:
            st.caption("Column `attack_type` not found in uploaded file.")

    # ── Verification + Resolution status breakdowns ───────────────────────────
    section_heading("📋", "Status Breakdown Summary")
    _sb1, _sb2 = st.columns(2, gap="medium")

    with _sb1:
        st.markdown("<p class='chart-label'>Verification Status Counts</p>", unsafe_allow_html=True)
        if "verification_status" in _rdf.columns:
            _vsc = _rdf["verification_status"].value_counts().reset_index()
            _vsc.columns = ["Status", "Count"]
            _vsc["Pct"] = (_vsc["Count"] / _vsc["Count"].sum() * 100).round(1).astype(str) + "%"
            st.dataframe(_vsc, use_container_width=True, hide_index=True)

    with _sb2:
        st.markdown("<p class='chart-label'>Resolution Status Counts</p>", unsafe_allow_html=True)
        if "resolution_status" in _rdf.columns:
            _rsc = _rdf["resolution_status"].value_counts().reset_index()
            _rsc.columns = ["Status", "Count"]
            _rsc["Pct"] = (_rsc["Count"] / _rsc["Count"].sum() * 100).round(1).astype(str) + "%"
            st.dataframe(_rsc, use_container_width=True, hide_index=True)

    # ── Uploaded report footer note ───────────────────────────────────────────
    st.markdown(
        "<div style='text-align:center;margin-top:28px;padding-top:12px;"
        "border-top:1px solid #1e3a5f;color:#334155;font-size:0.7rem;'>"
        f"Uploaded file: <strong style='color:#475569;'>{_name}</strong> · "
        "Automated analysis only · Not a substitute for manual review"
        "</div>",
        unsafe_allow_html=True,
    )
