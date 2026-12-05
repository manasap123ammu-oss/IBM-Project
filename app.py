import streamlit as st

st.set_page_config(
    page_title="Cyber Incident Reporting & Analysis System",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── App-level global CSS injected before any page runs ────────────────────────
st.markdown(
    """
    <style>

    /* ════════════════════════════════════════════════════════
       GLOBAL BASE
       ════════════════════════════════════════════════════════ */
    html, body,
    [data-testid="stApp"],
    [data-testid="stAppViewContainer"],
    .main { background-color: #0d1b2a !important; }

    /* ════════════════════════════════════════════════════════
       TOPBAR — collapse to zero height so our custom header
       is the first visible element, while the sidebar-toggle
       button remains accessible (it is position:fixed).
       ════════════════════════════════════════════════════════ */
    [data-testid="stHeader"] {
        height: 0 !important;
        min-height: 0 !important;
        padding: 0 !important;
        overflow: visible !important;    /* keep toggle button clickable */
        background: transparent !important;
        border: none !important;
    }
    [data-testid="stToolbar"] {
        top: 4px !important;
        right: 1rem !important;
        z-index: 999 !important;
    }

    /* Remove the top padding Streamlit adds to compensate for its topbar */
    [data-testid="stMainBlockContainer"],
    .block-container {
        padding-top: 0.5rem !important;
    }

    /* ════════════════════════════════════════════════════════
       SIDEBAR BACKGROUND + SCROLL
       ════════════════════════════════════════════════════════ */
    [data-testid="stSidebar"],
    [data-testid="stSidebarContent"],
    section[data-testid="stSidebar"] > div,
    section[data-testid="stSidebar"] > div > div {
        background-color: #0a1628 !important;
    }

    /* The main inner div that holds both nav and user widgets —
       make it scrollable so nothing ever gets clipped */
    section[data-testid="stSidebar"] > div:first-child {
        overflow-y: auto !important;
        overflow-x: hidden !important;
        height: 100vh !important;
        display: flex !important;
        flex-direction: column !important;
    }

    /* ════════════════════════════════════════════════════════
       NAV CONTAINER — always full height, never collapse
       ════════════════════════════════════════════════════════ */
    [data-testid="stSidebarNavItems"] {
        /* Show all items, never truncate or collapse */
        display: block !important;
        overflow: visible !important;
        height: auto !important;
        max-height: none !important;
        padding: 4px 0 8px !important;
    }

    /* Every group section — always visible, never hidden */
    [data-testid="stSidebarNavItems"] > *,
    [data-testid="stNavSectionHeader"],
    [data-testid="stSidebarNavLinkContainer"] {
        display: block !important;
        visibility: visible !important;
        opacity: 1 !important;
        height: auto !important;
        overflow: visible !important;
    }

    [data-testid="stSidebarNavLinkContainer"] {
        padding: 1px 8px !important;
    }

    /* ════════════════════════════════════════════════════════
       NAV SECTION HEADERS  (e.g. "MAIN", "ANALYSIS")
       ════════════════════════════════════════════════════════ */
    [data-testid="stNavSectionHeader"] {
        color: #3b82f6 !important;
        font-size: 0.62rem !important;
        font-weight: 800 !important;
        letter-spacing: 0.14em !important;
        text-transform: uppercase !important;
        padding: 14px 16px 4px !important;
        margin: 0 !important;
        opacity: 1 !important;
    }

    /* Section separator line */
    [data-testid="stSidebarNavSeparator"] {
        border-color: #1e3a5f !important;
        margin: 4px 12px !important;
        display: block !important;
    }

    /* ════════════════════════════════════════════════════════
       NAV LINK  — DEFAULT (unselected)
       ════════════════════════════════════════════════════════ */
    [data-testid="stSidebarNavLink"] {
        /* Layout */
        display: flex !important;
        align-items: center !important;
        gap: 10px !important;
        width: 100% !important;
        box-sizing: border-box !important;

        /* Spacing */
        padding: 9px 14px !important;
        border-radius: 8px !important;
        margin: 1px 0 !important;

        /* Text */
        color: #94a3b8 !important;
        font-size: 0.88rem !important;
        font-weight: 500 !important;
        line-height: 1.4 !important;
        text-decoration: none !important;
        white-space: nowrap !important;

        /* Background */
        background-color: transparent !important;
        border: 1px solid transparent !important;

        /* Transition */
        transition: background-color 0.18s ease,
                    color 0.18s ease,
                    border-color 0.18s ease !important;
    }

    /* Inner text paragraph */
    [data-testid="stSidebarNavLink"] p {
        color: inherit !important;
        font-size: inherit !important;
        font-weight: inherit !important;
        margin: 0 !important;
        padding: 0 !important;
        line-height: 1.4 !important;
    }

    /* Inner icon / emoji */
    [data-testid="stSidebarNavLink"] span:first-child,
    [data-testid="stSidebarNavLink"] svg {
        font-size: 1.05rem !important;
        opacity: 0.9 !important;
        flex-shrink: 0 !important;
    }

    /* ════════════════════════════════════════════════════════
       NAV LINK  — SELECTED / ACTIVE PAGE
       ════════════════════════════════════════════════════════ */
    [data-testid="stSidebarNavLink"][aria-current="page"] {
        background-color: #1d4ed8 !important;   /* solid bright blue */
        color: #ffffff !important;
        font-weight: 700 !important;
        border: 1px solid #3b82f6 !important;
        border-radius: 8px !important;
        padding-left: 14px !important;
        box-shadow: 0 2px 8px rgba(29,78,216,0.4) !important;
    }

    [data-testid="stSidebarNavLink"][aria-current="page"] p {
        color: #ffffff !important;
        font-weight: 700 !important;
    }

    [data-testid="stSidebarNavLink"][aria-current="page"] span:first-child,
    [data-testid="stSidebarNavLink"][aria-current="page"] svg {
        opacity: 1 !important;
    }

    /* ════════════════════════════════════════════════════════
       NAV LINK  — HOVER (unselected only)
       ════════════════════════════════════════════════════════ */
    [data-testid="stSidebarNavLink"]:not([aria-current="page"]):hover {
        background-color: rgba(59,130,246,0.14) !important;
        color: #e2e8f0 !important;
        border-color: #1e3a5f !important;
    }

    [data-testid="stSidebarNavLink"]:not([aria-current="page"]):hover p {
        color: #e2e8f0 !important;
    }

    /* ════════════════════════════════════════════════════════
       SIDEBAR USER CONTENT (filter widgets area)
       ════════════════════════════════════════════════════════ */
    [data-testid="stSidebarUserContent"] {
        padding-top: 0 !important;
    }

    </style>
    """,
    unsafe_allow_html=True,
)

# ── Page definitions ───────────────────────────────────────────────────────────
overview      = st.Page("pages/overview.py",              title="Dashboard Overview",      icon="🏠", default=True)
area          = st.Page("pages/area_analysis.py",         title="Area-wise Analysis",      icon="📍")
attack        = st.Page("pages/attack_analysis.py",       title="Attack Analysis",         icon="⚔️")
trend         = st.Page("pages/trend_analysis.py",        title="Trend Analysis",          icon="📊")
predictive    = st.Page("pages/predictive_analytics.py",  title="Predictive Analysis",     icon="📈")
statistical   = st.Page("pages/statistical_analysis.py",  title="Statistical Analysis",    icon="📐")
verification  = st.Page("pages/report_verification.py",   title="Report Verification",     icon="🔍")
reports       = st.Page("pages/incident_reports.py",      title="Incident Reports",        icon="📋")
prevention    = st.Page("pages/prevention_resolution.py", title="Prevention & Safety Tips", icon="🛡️")

pg = st.navigation(
    {
        "Main":     [overview],
        "Analysis": [area, attack, trend, predictive, statistical],
        "Tools":    [verification, reports],
        "Resources":[prevention],
    }
)
pg.run()
