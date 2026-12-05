"""
pages/predictive_analytics.py
------------------------------
CyberShield Analytics — Predictive Analytics

Fits a simple Ordinary Least-Squares (Linear Regression) model on
published NCRB "Crime in India" annual cybercrime totals (India-wide)
and projects the trend forward to 2027.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚠  IMPORTANT LIMITATIONS — displayed prominently in the UI
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• Forecast values are STATISTICAL ESTIMATES, NOT actual incident counts.
• Model: degree-1 polynomial (OLS linear regression via numpy.polyfit).
• Historical source: NCRB "Crime in India" reports (India-wide totals).
  Data is NOT Karnataka-specific.
• A straight-line extrapolation cannot capture sudden shifts, policy
  changes, or emerging attack vectors.
• Confidence interval shown is ±1 RMSE (in-sample); it does NOT represent
  a statistical prediction interval derived from out-of-sample evaluation.
• The 2023 CSV dataset used elsewhere in this app is synthetic and is NOT
  the source for the regression — it is shown as a separate overlay only.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st
from data_loader import load_data
from ui_helpers import inject_css, page_header, section_heading, sidebar_nav_header, PLOT_BASE as _BASE

inject_css()

# ══════════════════════════════════════════════════════════════════════════════
# NCRB HISTORICAL DATA (India-wide cybercrime cases registered)
# Source: NCRB "Crime in India" annual reports
#   2017–2019: Crime in India 2019, Chapter 9 (Table 9.1)
#   2020–2022: Crime in India 2022, Chapter 9 (Table 9A.1)
# These are TOTAL cases under IT Act + IPC cyber-related sections.
# ══════════════════════════════════════════════════════════════════════════════
NCRB_HISTORICAL = pd.DataFrame(
    {
        "year":   [2017,  2018,  2019,  2020,  2021,  2022],
        "cases":  [21796, 27248, 44546, 50035, 52974, 65893],
        "source": ["NCRB"] * 6,
    }
)


# ══════════════════════════════════════════════════════════════════════════════
# Regression helpers
# ══════════════════════════════════════════════════════════════════════════════

def fit_linear(years: np.ndarray, values: np.ndarray):
    """OLS linear fit via numpy.polyfit(degree=1). Returns (slope, intercept)."""
    coeffs = np.polyfit(years, values, 1)
    return coeffs  # [slope, intercept]


def predict(coeffs, years: np.ndarray) -> np.ndarray:
    return np.polyval(coeffs, years)


def rmse(actual: np.ndarray, predicted: np.ndarray) -> float:
    return float(np.sqrt(np.mean((actual - predicted) ** 2)))


def r_squared(actual: np.ndarray, predicted: np.ndarray) -> float:
    ss_res = np.sum((actual - predicted) ** 2)
    ss_tot = np.sum((actual - actual.mean()) ** 2)
    return float(1 - ss_res / ss_tot) if ss_tot != 0 else 0.0


# ══════════════════════════════════════════════════════════════════════════════
# Synthetic CSV — aggregate by year (for overlay only, NOT for regression)
# ══════════════════════════════════════════════════════════════════════════════
@st.cache_data(show_spinner=False)
def _load_synthetic():
    return load_data()


df_syn, _qr = _load_synthetic()
syn_yearly = (
    df_syn.groupby("year")
    .size()
    .reset_index(name="cases")
    .rename(columns={"year": "year"})
)

# ══════════════════════════════════════════════════════════════════════════════
# Sidebar
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    sidebar_nav_header("Predictive Analysis")
    st.divider()

    st.markdown("<p class='sec-label'>Forecast Settings</p>", unsafe_allow_html=True)

    forecast_year = st.slider(
        "Forecast up to year",
        min_value=2023,
        max_value=2030,
        value=2027,
        step=1,
        key="pa_forecast_year",
    )

    show_ci = st.toggle("Show confidence band (±1 RMSE)", value=True, key="pa_ci")
    show_syn = st.toggle(
        "Overlay synthetic dataset counts",
        value=True,
        key="pa_syn",
        help="Plots year-wise counts from the app's synthetic Karnataka CSV. "
             "These are NOT NCRB figures and NOT used in the regression.",
    )

    st.divider()
    st.markdown(
        "<p class='sec-label'>Model Info</p>",
        unsafe_allow_html=True,
    )
    st.caption(
        "Algorithm: OLS Linear Regression  \n"
        "Library: numpy.polyfit (degree 1)  \n"
        "Training data: NCRB 2017–2022  \n"
        "Scope: India-wide (not Karnataka)"
    )

    st.divider()
    st.markdown(
        "<p style='color:#1e3a5f;font-size:0.68rem;'>"
        "NCRB source: Crime in India reports 2019 &amp; 2022</p>",
        unsafe_allow_html=True,
    )


# ══════════════════════════════════════════════════════════════════════════════
# Compute regression
# ══════════════════════════════════════════════════════════════════════════════
hist_years  = NCRB_HISTORICAL["year"].to_numpy(dtype=float)
hist_values = NCRB_HISTORICAL["cases"].to_numpy(dtype=float)

coeffs = fit_linear(hist_years, hist_values)
slope, intercept = coeffs

hist_pred   = predict(coeffs, hist_years)
model_rmse  = rmse(hist_values, hist_pred)
model_r2    = r_squared(hist_values, hist_pred)

# Full year range for the chart
all_years   = np.arange(2017, forecast_year + 1, dtype=float)
all_pred    = predict(coeffs, all_years)
all_pred    = np.maximum(all_pred, 0)   # never negative

# Forecast-only slice (years beyond last NCRB data point)
last_hist   = int(hist_years[-1])
fc_years    = np.arange(last_hist + 1, forecast_year + 1, dtype=float)
fc_pred     = predict(coeffs, fc_years)
fc_pred     = np.maximum(fc_pred, 0)


# ══════════════════════════════════════════════════════════════════════════════
# Page header
# ══════════════════════════════════════════════════════════════════════════════
page_header("Predictive Analysis",
            f"Linear regression forecast · NCRB India cybercrime data · trend to {forecast_year}")
st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# ⚠ Prominent disclaimer banner
# ══════════════════════════════════════════════════════════════════════════════
st.markdown(
    """
    <div class='disclaimer-box'>
        <b style='color:#f59e0b;'>⚠ Forecast Limitations — please read before interpreting results</b><br>
        <ul style='margin:6px 0 0 16px;padding:0;'>
            <li>All projected values are <b>statistical estimates only</b> and do <b>not</b> represent
                actual or anticipated cybercrime incidents.</li>
            <li>The model is a <b>straight-line (OLS) extrapolation</b>; it cannot predict sudden
                trend changes, policy interventions, or new attack categories.</li>
            <li>Training data: <b>NCRB "Crime in India" 2017–2022, India-wide totals</b>.
                These figures are <b>not Karnataka-specific</b>.</li>
            <li>Confidence band = ±1 in-sample RMSE — <b>not</b> a formal prediction interval.</li>
            <li>The synthetic Karnataka dataset overlay is shown for context only;
                it is <b>not used</b> in the regression model.</li>
        </ul>
    </div>
    """,
    unsafe_allow_html=True,
)
st.markdown("<br>", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# KPI strip — model quality + forecast
# ══════════════════════════════════════════════════════════════════════════════
fc_2027     = int(predict(coeffs, np.array([2027.0]))[0])
yoy_growth  = slope  # cases per year from linear model
pct_growth  = slope / hist_values[-1] * 100

# ── Model quality cards ───────────────────────────────────────────────────────
def _metric_card(icon, label, value, note, accent, bg="#0d1f35"):
    return (
        f"<div style='"
        f"background:{bg};"
        f"border:1px solid {accent};"
        f"border-left:4px solid {accent};"
        f"border-radius:10px;"
        f"padding:20px 22px;"
        f"height:100%;"
        f"box-sizing:border-box;"
        f"'>"
        f"<div style='font-size:1.6rem;line-height:1;margin-bottom:8px;'>{icon}</div>"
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
        f"font-size:1.75rem;"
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

mk1, mk2, mk3, mk4 = st.columns(4, gap="medium")
mk1.markdown(_metric_card(
    "📐", "Model R²",
    f"{model_r2:.4f}",
    "Closer to 1.0 = better fit",
    "#6366f1",
), unsafe_allow_html=True)
mk2.markdown(_metric_card(
    "📏", "RMSE",
    f"{model_rmse:,.0f}",
    "Avg. error on training years (cases)",
    "#f59e0b",
), unsafe_allow_html=True)
mk3.markdown(_metric_card(
    "📈", "Linear Slope",
    f"+{slope:,.0f} / yr",
    "NCRB 2017–2022 annual trend",
    "#3b82f6",
), unsafe_allow_html=True)
mk4.markdown(_metric_card(
    "🔭", "2027 Projection",
    f"~{fc_2027:,}",
    "⚠ Estimate only — not a forecast",
    "#10b981",
), unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# Main forecast chart
# ══════════════════════════════════════════════════════════════════════════════
section_heading("📈", "Historical vs. Projected Cybercrime Cases", "India · NCRB data")

fig = go.Figure()

# 1. Confidence band (behind everything)
if show_ci:
    band_x = list(all_years) + list(all_years[::-1])
    band_y = (
        list(all_pred + model_rmse) + list((all_pred - model_rmse)[::-1])
    )
    fig.add_trace(
        go.Scatter(
            x=band_x,
            y=band_y,
            fill="toself",
            fillcolor="rgba(59,130,246,0.08)",
            line=dict(color="rgba(0,0,0,0)"),
            hoverinfo="skip",
            name="±1 RMSE band",
            showlegend=True,
        )
    )

# 2. Regression line (full range: history + forecast)
fig.add_trace(
    go.Scatter(
        x=list(all_years),
        y=list(all_pred),
        mode="lines",
        name="Regression line (full range)",
        line=dict(color="#6366f1", width=2, dash="dash"),
    )
)

# 3. Forecast segment (dashed, distinct colour)
if len(fc_years) > 0:
    # Connect from last historical point for visual continuity
    fc_x = [last_hist] + list(fc_years)
    fc_y = [float(predict(coeffs, np.array([float(last_hist)]))[0])] + list(fc_pred)
    fig.add_trace(
        go.Scatter(
            x=fc_x,
            y=fc_y,
            mode="lines+markers",
            name=f"Forecast {last_hist + 1}–{forecast_year} (estimate)",
            line=dict(color="#f59e0b", width=2, dash="dot"),
            marker=dict(
                symbol="diamond",
                size=8,
                color="#f59e0b",
                line=dict(color="#0d1b2a", width=1),
            ),
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Projected: <b>~%{y:,.0f}</b><br>"
                "<i>Statistical estimate — not actual data</i>"
                "<extra></extra>"
            ),
        )
    )

# 4. NCRB historical actuals
fig.add_trace(
    go.Scatter(
        x=NCRB_HISTORICAL["year"].tolist(),
        y=NCRB_HISTORICAL["cases"].tolist(),
        mode="lines+markers",
        name="NCRB actual (India)",
        line=dict(color="#3b82f6", width=3),
        marker=dict(size=8, color="#3b82f6", line=dict(color="#0d1b2a", width=1.5)),
        hovertemplate=(
            "<b>%{x}</b><br>"
            "Actual: <b>%{y:,}</b><br>"
            "Source: NCRB Crime in India"
            "<extra></extra>"
        ),
    )
)

# 5. Synthetic CSV overlay (optional)
if show_syn and not syn_yearly.empty:
    fig.add_trace(
        go.Scatter(
            x=syn_yearly["year"].tolist(),
            y=syn_yearly["cases"].tolist(),
            mode="lines+markers",
            name="Synthetic CSV (Karnataka — context only)",
            line=dict(color="#10b981", width=2, dash="dot"),
            marker=dict(symbol="square", size=7, color="#10b981"),
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Synthetic count: <b>%{y:,}</b><br>"
                "<i>NOT used in regression</i>"
                "<extra></extra>"
            ),
        )
    )

# Vertical divider between history and forecast
if len(fc_years) > 0:
    fig.add_vline(
        x=last_hist + 0.5,
        line_width=1,
        line_dash="dash",
        line_color="#334155",
        annotation_text="  Forecast →",
        annotation_font_color="#475569",
        annotation_font_size=11,
        annotation_position="top right",
    )

fig.update_layout(
    **_BASE,
    height=440,
    xaxis=dict(
        title="Year",
        tickmode="linear",
        dtick=1,
        showgrid=False,
        tickangle=-30,
    ),
    yaxis=dict(
        title="Cybercrime Cases",
        gridcolor="#1e3a5f",
        tickformat=",",
    ),
    legend=dict(
        orientation="h",
        yanchor="top",
        y=-0.22,
        xanchor="left",
        x=0,
        font=dict(size=11),
    ),
    hovermode="x unified",
)
st.plotly_chart(fig, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# Row 2 — Annual growth bar + Residuals chart
# ══════════════════════════════════════════════════════════════════════════════
st.divider()
section_heading("🔬", "Model Diagnostics", "In-sample fit quality")
row2_l, row2_r = st.columns(2, gap="medium")

# ── Year-over-year growth (NCRB historical) ───────────────────────────────────
with row2_l:
    st.markdown(
        "<p style='color:#94a3b8;font-size:0.8rem;margin-bottom:4px;'>"
        "Year-on-Year Growth (NCRB Actual)</p>",
        unsafe_allow_html=True,
    )
    yoy_df = NCRB_HISTORICAL.copy()
    yoy_df["yoy_pct"] = yoy_df["cases"].pct_change() * 100
    yoy_df = yoy_df.dropna()

    fig_yoy = go.Figure(
        go.Bar(
            x=yoy_df["year"].tolist(),
            y=yoy_df["yoy_pct"].tolist(),
            marker_color=[
                "#10b981" if v >= 0 else "#ef4444"
                for v in yoy_df["yoy_pct"]
            ],
            text=[f"{v:.1f}%" for v in yoy_df["yoy_pct"]],
            textposition="outside",
            textfont=dict(size=11, color="#94a3b8"),
            hovertemplate="<b>%{x}</b><br>Growth: <b>%{y:.1f}%</b><extra></extra>",
        )
    )
    fig_yoy.update_layout(
        **_BASE,
        height=280,
        xaxis=dict(tickmode="linear", dtick=1, showgrid=False),
        yaxis=dict(title="YoY Growth (%)", gridcolor="#1e3a5f", zeroline=True,
                   zerolinecolor="#334155"),
    )
    st.plotly_chart(fig_yoy, use_container_width=True)

# ── Residuals (actual – predicted) ───────────────────────────────────────────
with row2_r:
    st.markdown(
        "<p style='color:#94a3b8;font-size:0.8rem;margin-bottom:4px;'>"
        "Residuals (Actual − Predicted) on Training Data</p>",
        unsafe_allow_html=True,
    )
    residuals = hist_values - hist_pred
    fig_res = go.Figure(
        go.Bar(
            x=hist_years.astype(int).tolist(),
            y=residuals.tolist(),
            marker_color=[
                "#3b82f6" if r >= 0 else "#ef4444" for r in residuals
            ],
            text=[f"{r:+,.0f}" for r in residuals],
            textposition="outside",
            textfont=dict(size=11, color="#94a3b8"),
            hovertemplate="<b>%{x}</b><br>Residual: <b>%{y:+,.0f}</b><extra></extra>",
        )
    )
    fig_res.add_hline(y=0, line_color="#334155", line_dash="dash")
    fig_res.update_layout(
        **_BASE,
        height=280,
        xaxis=dict(tickmode="linear", dtick=1, showgrid=False),
        yaxis=dict(title="Residual (cases)", gridcolor="#1e3a5f", zeroline=False),
    )
    st.plotly_chart(fig_res, use_container_width=True)
    st.caption(
        "Residuals measure how far each actual NCRB value is from the "
        "regression line. Larger bars = poorer fit for that year."
    )


# ══════════════════════════════════════════════════════════════════════════════
# Row 3 — Forecast table
# ══════════════════════════════════════════════════════════════════════════════
st.divider()
section_heading("📋", "Predictive Insights — Forecast Table", "⚠ Estimates only")

table_years = np.arange(2017, forecast_year + 1, dtype=float)
table_pred  = np.maximum(predict(coeffs, table_years), 0)

rows = []
for y, p in zip(table_years.astype(int), table_pred):
    actual = NCRB_HISTORICAL.loc[NCRB_HISTORICAL["year"] == y, "cases"]
    actual_val = int(actual.values[0]) if not actual.empty else None
    rows.append(
        {
            "Year":          int(y),
            "Actual (NCRB)": f"{actual_val:,}" if actual_val is not None else "—",
            "Model Estimate": f"~{int(p):,}",
            "Residual":      (
                f"{actual_val - int(p):+,}" if actual_val is not None else "N/A (forecast)"
            ),
            "Type":          "Historical" if actual_val is not None else "⚠ Estimate",
        }
    )

table_df = pd.DataFrame(rows)
st.dataframe(
    table_df,
    use_container_width=True,
    hide_index=True,
    height=min(460, (len(table_df) + 1) * 36 + 4),
)
st.caption(
    "Actual values: NCRB Crime in India 2019 & 2022 (India-wide IT Act + IPC cyber cases).  "
    "Model estimates: OLS linear extrapolation — treat as indicative trend only."
)


# ══════════════════════════════════════════════════════════════════════════════
# Statistical Insights on NCRB historical data
# ══════════════════════════════════════════════════════════════════════════════
st.divider()
section_heading("📐", "Statistical Insights — NCRB Historical Data", "Descriptive statistics on 2017–2022 cybercrime cases")

_ncrb_cases = NCRB_HISTORICAL["cases"].values.astype(float)
_ncrb_yoy   = np.diff(_ncrb_cases)          # year-on-year absolute growth
_ncrb_yoy_pct = (_ncrb_yoy / _ncrb_cases[:-1]) * 100

def _pa_card(label, value, note, accent="#3b82f6"):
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

_pa1, _pa2, _pa3, _pa4 = st.columns(4, gap="medium")
_pa1.markdown(_pa_card(
    "Mean (NCRB Cases)",
    f"{np.mean(_ncrb_cases):,.0f}",
    "Average annual cybercrime cases 2017–2022",
    "#3b82f6",
), unsafe_allow_html=True)
_pa2.markdown(_pa_card(
    "Median",
    f"{np.median(_ncrb_cases):,.0f}",
    "Middle value of historical cases",
    "#6366f1",
), unsafe_allow_html=True)
_pa3.markdown(_pa_card(
    "Std Dev",
    f"{np.std(_ncrb_cases, ddof=1):,.0f}",
    "Spread of annual case counts",
    "#f59e0b",
), unsafe_allow_html=True)
_pa4.markdown(_pa_card(
    "Mean YoY Growth",
    f"{np.mean(_ncrb_yoy_pct):.1f}% / yr",
    f"Range: {_ncrb_yoy_pct.min():.1f}% to {_ncrb_yoy_pct.max():.1f}%",
    "#10b981",
), unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Z-scores on NCRB data ─────────────────────────────────────────────────────
st.markdown("<p class='chart-label'>Z-Score Analysis — NCRB Annual Cases</p>", unsafe_allow_html=True)
st.caption(
    "Z-score shows how many standard deviations each year's case count is from the "
    "historical mean. Years with |Z| > 1.0 are notable deviations from the trend."
)
from scipy import stats as _scipy_stats
_z_scores = _scipy_stats.zscore(_ncrb_cases)
_z_df = pd.DataFrame({
    "Year": NCRB_HISTORICAL["year"].tolist(),
    "Actual Cases": [f"{int(c):,}" for c in _ncrb_cases],
    "Z-Score": [round(z, 3) for z in _z_scores],
    "Deviation": ["Above avg" if z > 0 else "Below avg" for z in _z_scores],
})

def _zc(val):
    try:
        z = float(val)
    except (ValueError, TypeError):
        return ""
    if z > 1.0:  return "color:#ef4444;font-weight:700;"
    if z < -1.0: return "color:#10b981;font-weight:600;"
    return "color:#94a3b8;"

st.dataframe(
    _z_df.style.map(_zc, subset=["Z-Score"]),
    use_container_width=True,
    hide_index=True,
    height=(len(_z_df) + 1) * 36 + 10,
)

# ── Pearson correlation: year vs. cases (should be strong for OLS to be valid) ─
st.markdown("<br>", unsafe_allow_html=True)
st.markdown("<p class='chart-label'>Pearson Correlation — Year vs. Cases</p>", unsafe_allow_html=True)
_r_yr, _p_yr = _scipy_stats.pearsonr(hist_years, hist_values)
st.caption(
    f"r = **{_r_yr:.4f}**, p = **{_p_yr:.4f}** — "
    + ("Strong linear relationship supports OLS model." if _r_yr > 0.9
       else "Moderate linear relationship — OLS has some limitations.")
)
_pa5, _pa6, _pa7 = st.columns(3, gap="medium")
_pa5.markdown(_pa_card("Pearson r (Year↔Cases)", f"{_r_yr:.4f}", "Linear fit quality indicator", "#3b82f6"), unsafe_allow_html=True)
_pa6.markdown(_pa_card("p-value", f"{_p_yr:.4f}", "< 0.05 = trend is significant", "#f59e0b" if _p_yr < 0.05 else "#64748b"), unsafe_allow_html=True)
_pa7.markdown(_pa_card(
    "OLS Validity",
    "✅ Strong" if _r_yr > 0.9 else "⚠️ Moderate",
    f"r² = {_r_yr**2:.4f} explains variance in cases",
    "#10b981" if _r_yr > 0.9 else "#ef4444",
), unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# Data source reference
# ══════════════════════════════════════════════════════════════════════════════
st.divider()
with st.expander("📚  Data Sources & Methodology", expanded=False):
    st.markdown(
        """
        **NCRB Historical Data**
        | Year | Cases | Report |
        |------|-------|--------|
        | 2017 | 21,796 | Crime in India 2019, Chapter 9 |
        | 2018 | 27,248 | Crime in India 2019, Chapter 9 |
        | 2019 | 44,546 | Crime in India 2019, Chapter 9 |
        | 2020 | 50,035 | Crime in India 2022, Chapter 9A |
        | 2021 | 52,974 | Crime in India 2022, Chapter 9A |
        | 2022 | 65,893 | Crime in India 2022, Chapter 9A |

        > Cases include offences registered under the Information Technology Act
        > and IPC sections related to cybercrime, as reported to NCRB by all
        > Indian states and UTs.

        **Regression Method**
        - Algorithm: Ordinary Least Squares (OLS) linear regression
        - Implementation: `numpy.polyfit(degree=1)`
        - Training window: 2017–2022 (6 data points)
        - No cross-validation or hold-out set (insufficient data for split)

        **Confidence Band**
        - Displayed band is ±1 RMSE computed on the training set
        - This is an in-sample error metric and underestimates true forecast uncertainty
        - A proper prediction interval requires more data and out-of-sample evaluation

        **Synthetic Dataset Overlay**
        - The app's Karnataka CSV contains 500 synthetic records (2023–2025)
        - Counts shown are fictional and are displayed purely for context
        - They are **not** used in the regression computation
        """,
        unsafe_allow_html=True,
    )

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown(
    "<div style='text-align:center;margin-top:36px;padding-top:14px;"
    "border-top:1px solid #1e3a5f;color:#334155;font-size:0.7rem;'>"
    "CyberShield Analytics · Synthetic Karnataka Data + NCRB Public Data · 2026"
    "</div>",
    unsafe_allow_html=True,
)
