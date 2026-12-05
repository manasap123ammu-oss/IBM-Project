"""
ui_helpers.py
-------------
Shared UI utilities for CyberShield Analytics.

Provides:
  - GLOBAL_CSS  : full stylesheet injected once per page
  - page_header : renders the site-wide banner header
  - section_heading : renders a professional section heading
  - PLOT_BASE   : shared Plotly dark-theme layout dict
"""

import streamlit as st

# ── Design tokens ─────────────────────────────────────────────────────────────
PALETTE = ["#3b82f6", "#06b6d4", "#10b981", "#f59e0b", "#6366f1", "#ef4444", "#8b5cf6"]

PLOT_BASE = dict(
    paper_bgcolor="#112240",
    plot_bgcolor="#0d1b2a",
    font=dict(color="#cbd5e1", family="'Segoe UI', sans-serif", size=13),
    margin=dict(l=16, r=16, t=48, b=24),
    colorway=PALETTE,
)

# ── Global stylesheet ─────────────────────────────────────────────────────────
GLOBAL_CSS = """
<style>
/* ════════════════════════════════════════════
   BASE
   ════════════════════════════════════════════ */
.main { background-color: #0d1b2a; }
html, body, [data-testid="stAppViewContainer"] { background-color: #0d1b2a; }

/* ════════════════════════════════════════════
   GLOBAL TEXT  — ensure nothing is invisible
   ════════════════════════════════════════════ */
/* Body / paragraph text */
p, li, span, div { color: #cbd5e1; }

/* Streamlit's default markdown paragraph */
[data-testid="stMarkdownContainer"] p {
    color: #cbd5e1 !important;
    font-size: 0.9rem;
    line-height: 1.6;
}

/* Bold text inside markdown */
[data-testid="stMarkdownContainer"] strong,
[data-testid="stMarkdownContainer"] b {
    color: #f1f5f9 !important;
    font-weight: 700;
}

/* Headings produced by ## / ### */
[data-testid="stMarkdownContainer"] h1,
[data-testid="stMarkdownContainer"] h2,
[data-testid="stMarkdownContainer"] h3 {
    color: #f1f5f9 !important;
    font-weight: 800;
    letter-spacing: 0.02em;
    margin-bottom: 0.4rem;
}

/* st.caption text */
[data-testid="stCaptionContainer"] p,
small { color: #64748b !important; font-size: 0.78rem; }

/* st.write / st.text */
[data-testid="stText"] { color: #cbd5e1 !important; }

/* Widget labels */
label, [data-testid="stWidgetLabel"] p {
    color: #94a3b8 !important;
    font-size: 0.82rem !important;
    font-weight: 500 !important;
}

/* Expander header */
[data-testid="stExpander"] summary p {
    color: #93c5fd !important;
    font-weight: 600 !important;
    font-size: 0.88rem !important;
}

/* st.info / st.warning / st.error text */
[data-testid="stAlert"] p { color: #f1f5f9 !important; font-weight: 500; }

/* DataFrame / table header cells */
[data-testid="stDataFrame"] th,
[data-testid="stTable"] th {
    color: #93c5fd !important;
    font-weight: 700 !important;
    font-size: 0.82rem !important;
    background-color: #112240 !important;
    border-bottom: 2px solid #1e3a5f !important;
    white-space: nowrap;
}
/* DataFrame body cells */
[data-testid="stDataFrame"] td,
[data-testid="stTable"] td {
    color: #cbd5e1 !important;
    font-size: 0.82rem !important;
}

/* Select / multiselect chosen tags */
[data-testid="stMultiSelect"] span[data-baseweb="tag"] {
    background-color: rgba(59,130,246,0.25) !important;
    color: #93c5fd !important;
}

/* Sidebar widget text */
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span {
    color: #94a3b8 !important;
}

/* ════════════════════════════════════════════
   SITE HEADER BANNER
   ════════════════════════════════════════════ */
.site-header {
    background: linear-gradient(90deg, #0d1f3c 0%, #132f54 50%, #0d1f3c 100%);
    border-top: 3px solid #3b82f6;
    border-bottom: 2px solid #2563eb;
    padding: 18px 28px 16px;
    margin: -1rem -1rem 0 -1rem;
    display: flex;
    align-items: center;
    gap: 18px;
    box-shadow: 0 4px 16px rgba(0,0,0,0.5);
}
.site-header-icon {
    font-size: 2.6rem;
    flex-shrink: 0;
    filter: drop-shadow(0 0 10px rgba(59,130,246,0.7));
    line-height: 1;
}
.site-header-title {
    color: #f1f5f9 !important;
    font-size: 1.3rem;
    font-weight: 900;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    margin: 0;
    line-height: 1.25;
    text-shadow: 0 1px 4px rgba(0,0,0,0.6);
}
.site-header-subtitle {
    color: #60a5fa !important;
    font-size: 0.82rem;
    letter-spacing: 0.06em;
    margin: 5px 0 0;
    font-weight: 400;
}
.site-header-badge {
    margin-left: auto;
    background: rgba(37,99,235,0.25);
    border: 1px solid #3b82f6;
    border-radius: 20px;
    padding: 5px 16px;
    color: #93c5fd !important;
    font-size: 0.72rem;
    letter-spacing: 0.08em;
    white-space: nowrap;
    font-weight: 600;
}

/* ════════════════════════════════════════════
   SECTION HEADINGS
   ════════════════════════════════════════════ */
.section-heading {
    display: flex;
    align-items: center;
    gap: 10px;
    margin: 28px 0 14px;
    padding-bottom: 10px;
    border-bottom: 2px solid #1e3a5f;
}
.section-heading-icon { font-size: 1.15rem; flex-shrink: 0; }
.section-heading-text {
    color: #f1f5f9 !important;
    font-size: 1.05rem;
    font-weight: 800;
    letter-spacing: 0.03em;
    margin: 0;
}
.section-heading-sub {
    color: #475569;
    font-size: 0.74rem;
    margin-left: auto;
    white-space: nowrap;
}

/* ════════════════════════════════════════════
   METRIC CARDS
   ════════════════════════════════════════════ */
[data-testid="metric-container"] {
    background-color: #112240;
    border: 1px solid #1e3a5f;
    border-radius: 10px;
    padding: 18px 20px;
}
[data-testid="metric-container"] label {
    color: #94a3b8 !important;
    font-size: 0.74rem !important;
    letter-spacing: 0.06em;
    text-transform: uppercase;
}
[data-testid="metric-container"] [data-testid="stMetricValue"] {
    color: #f1f5f9 !important;
    font-size: 1.9rem !important;
    font-weight: 800 !important;
}
[data-testid="metric-container"] [data-testid="stMetricDelta"] {
    font-size: 0.78rem;
}

/* ════════════════════════════════════════════
   SIDEBAR BASE
   ════════════════════════════════════════════ */
[data-testid="stSidebar"],
[data-testid="stSidebarContent"] {
    background-color: #0a1628 !important;
    border-right: 2px solid #1e3a5f !important;
}
/* Sidebar text — override the global p colour for sidebar specifically */
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    color: #94a3b8 !important;
    font-size: 0.84rem;
}

/* ════════════════════════════════════════════
   TYPOGRAPHY UTILITIES
   ════════════════════════════════════════════ */
.sec-label {
    color: #64748b;
    font-size: 0.68rem;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    font-weight: 700;
    margin: 0 0 5px 0;
}
.highlight-value   { color: #60a5fa  !important; font-weight: 700; }
.highlight-danger  { color: #f87171  !important; font-weight: 700; }
.highlight-warning { color: #fbbf24  !important; font-weight: 700; }
.highlight-success { color: #34d399  !important; font-weight: 700; }

/* ════════════════════════════════════════════
   CHART SUB-LABEL (the small text above charts)
   ════════════════════════════════════════════ */
.chart-label {
    color: #93c5fd;
    font-size: 0.84rem;
    font-weight: 600;
    margin-bottom: 6px;
    letter-spacing: 0.02em;
}

/* ════════════════════════════════════════════
   CSV UPLOAD PANEL
   ════════════════════════════════════════════ */
.upload-panel {
    background: #0d1f3c;
    border: 1px dashed #2563eb;
    border-radius: 10px;
    padding: 14px 16px;
    margin-bottom: 10px;
}
.upload-panel-title {
    color: #60a5fa;
    font-size: 0.78rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin-bottom: 8px;
}

/* ════════════════════════════════════════════
   DISCLAIMER BOX
   ════════════════════════════════════════════ */
.disclaimer-box {
    background: #0f172a;
    border: 1px solid #334155;
    border-left: 3px solid #f59e0b;
    border-radius: 6px;
    padding: 12px 16px;
    color: #94a3b8;
    font-size: 0.8rem;
    line-height: 1.6;
}

/* ════════════════════════════════════════════
   CHROME
   ════════════════════════════════════════════ */
#MainMenu { visibility: hidden; }
footer    { visibility: hidden; }
</style>
"""


def inject_css() -> None:
    """Inject the global stylesheet. Call once at the top of every page."""
    st.markdown(GLOBAL_CSS, unsafe_allow_html=True)


def page_header(page_title: str, page_subtitle: str = "", badge: str = "Karnataka · 2026") -> None:
    """
    Render the site-wide banner header.

    Parameters
    ----------
    page_title    : Current page name shown in the right badge area.
    page_subtitle : Short description shown under the main title.
    badge         : Small pill text in the top-right corner.
    """
    sub = (
        f"<p class='site-header-subtitle'>{page_subtitle}</p>"
        if page_subtitle
        else ""
    )
    st.markdown(
        f"<div class='site-header'>"
        f"  <span class='site-header-icon'>🛡️</span>"
        f"  <div>"
        f"    <p class='site-header-title'>Cyber Incident Reporting &amp; Analysis System</p>"
        f"    <p class='site-header-subtitle'>Monitor, Analyze and Understand Cyber Threats"
        f"      <span style='color:#334155;'> &nbsp;·&nbsp; </span>"
        f"      <span style='color:#94a3b8;'>{page_title}</span></p>"
        f"    {sub}"
        f"  </div>"
        f"  <span class='site-header-badge'>{badge}</span>"
        f"</div>",
        unsafe_allow_html=True,
    )
    st.markdown("<div style='margin-bottom:8px;'></div>", unsafe_allow_html=True)


def section_heading(icon: str, title: str, sub: str = "") -> None:
    """
    Render a professional section heading with an icon, title, and optional subtitle.
    """
    sub_html = f"<span class='section-heading-sub'>{sub}</span>" if sub else ""
    st.markdown(
        f"<div class='section-heading'>"
        f"  <span class='section-heading-icon'>{icon}</span>"
        f"  <span class='section-heading-text'>{title}</span>"
        f"  {sub_html}"
        f"</div>",
        unsafe_allow_html=True,
    )


def stat_card(icon: str, label: str, value: str, sub: str,
              accent: str = "#3b82f6", bg: str = "#112240") -> str:
    """Return HTML for a prominent KPI card. Use with st.markdown(..., unsafe_allow_html=True)."""
    return (
        f"<div style=\"background:{bg};border:1px solid {accent};"
        f"border-top:3px solid {accent};border-radius:12px;"
        f"padding:20px 22px;text-align:left;height:100%;box-sizing:border-box;\">"
        f"<div style=\"font-size:1.6rem;margin-bottom:8px;line-height:1;\">{icon}</div>"
        f"<div style=\"color:#94a3b8;font-size:0.7rem;letter-spacing:0.1em;"
        f"text-transform:uppercase;font-weight:700;margin-bottom:6px;\">{label}</div>"
        f"<div style=\"color:#f1f5f9;font-size:2.1rem;font-weight:900;line-height:1.1;"
        f"margin-bottom:6px;letter-spacing:-0.01em;\">{value}</div>"
        f"<div style=\"color:#64748b;font-size:0.76rem;line-height:1.5;\">{sub}</div>"
        f"</div>"
    )


def _fmt_inr(val: float) -> str:
    """Format an INR float as ₹X.XX Cr / ₹X.XX L / ₹X,XXX."""
    if val >= 1e7:
        return f"₹{val/1e7:.2f} Cr"
    if val >= 1e5:
        return f"₹{val/1e5:.2f} L"
    return f"₹{val:,.0f}"


def sidebar_nav_header(subtitle: str = "") -> None:
    """Render the consistent sidebar brand block."""
    sub = f"<p style='color:#475569;font-size:0.74rem;margin:2px 0 0;'>{subtitle}</p>" if subtitle else ""
    st.markdown(
        f"<div style='padding:4px 0 8px;'>"
        f"  <p style='color:#3b82f6;font-size:1.15rem;font-weight:800;"
        f"letter-spacing:0.03em;margin:0;'>🛡️ CyberShield</p>"
        f"  <p style='color:#334155;font-size:0.68rem;letter-spacing:0.08em;"
        f"text-transform:uppercase;margin:3px 0 0;'>Cyber Incident Analytics</p>"
        f"  {sub}"
        f"</div>",
        unsafe_allow_html=True,
    )
