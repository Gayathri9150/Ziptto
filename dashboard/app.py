"""
Zippto Night Owl — Executive CFO Analytics Dashboard
Run with: streamlit run dashboard/app.py
"""

from datetime import date

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from ask_data import SAMPLE_QUESTIONS, answer_question
from charts import (
    BLUE,
    GREEN,
    NAVY,
    RED,
    AMBER,
    apply_cfo_layout,
    chart_4w_forecast,
    chart_city_hourband_heatmap,
    chart_city_net_gmv,
    chart_city_night_cm,
    chart_delivery_time_dist,
    chart_experiment_ci,
    chart_hour_band_cm,
    chart_hourly_demand,
    chart_night_cm_waterfall,
    chart_night_vs_day_metrics,
    chart_novelty_cm,
    chart_novelty_lift,
    chart_refund_buckets,
    chart_store_breakeven_scatter,
    chart_store_profitability,
    chart_weekly_orders,
    chart_weekly_refund_rate,
)
from data_loader import (
    ALL_CITIES,
    ALL_GROUPS,
    HOUR_BAND_ORDER,
    LAUNCH_DATE,
    MAX_DATE,
    MIN_DATE,
    REPORTS_DIR,
    build_store_night_pnl,
    compute_fixed_night_cost,
    filter_data,
    format_inr,
    format_inr_compact,
    load_clean_datasets,
    summarize_segment,
)

# ---------------------------------------------------------------------------
# Page Setup & Dark Navy / White CFO CSS Theme
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Zippto Night Owl — CFO Analytics Dashboard",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    /* Global canvas & clean typography (never override Streamlit icon fonts!) */
    .stApp {
        background-color: #EEF2F7;
        color: #0F172A;
        font-family: 'Inter', 'Segoe UI', sans-serif;
    }
    .block-container {
        padding-top: 1.2rem;
        padding-bottom: 2.8rem;
        max-width: 1440px;
    }

    /* Hide default Streamlit menu/footer while keeping sidebar toggle working */
    #MainMenu { visibility: hidden; }
    footer { visibility: hidden; }

    /* Premium dark navy sidebar (scoped cleanly so dropdown menus stay readable) */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #071428 0%, #0D2240 55%, #122E56 100%);
        border-right: 1px solid rgba(255,255,255,0.08);
    }
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] .stMarkdown p,
    [data-testid="stSidebar"] .stCaption,
    [data-testid="stSidebar"] label p,
    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
        color: #F1F5F9 !important;
    }
    [data-testid="stSidebar"] h2 {
        font-weight: 800 !important;
        letter-spacing: -0.02em;
        color: #FFFFFF !important;
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] label span,
    [data-testid="stSidebar"] [data-testid="stRadio"] label div {
        color: #E2E8F0 !important;
    }
    [data-testid="stSidebar"] span[data-baseweb="tag"] {
        background: linear-gradient(135deg, #2563EB, #3B82F6) !important;
        border-radius: 6px !important;
        color: #FFFFFF !important;
        font-weight: 600 !important;
    }
    [data-testid="stSidebar"] hr { border-color: rgba(255,255,255,0.14) !important; margin: 0.85rem 0 !important; }
    [data-testid="stSidebar"] [role="radiogroup"] label {
        padding: 0.42rem 0.65rem;
        border-radius: 9px;
        margin-bottom: 0.14rem;
        font-size: 0.88rem;
        font-weight: 500;
        transition: background 0.15s ease;
    }
    [data-testid="stSidebar"] [role="radiogroup"] label:hover {
        background: rgba(59, 130, 246, 0.24);
    }

    /* Hero banner */
    .cfo-hero {
        background: radial-gradient(circle at 88% 20%, rgba(56, 189, 248, 0.24), transparent 36%),
                    linear-gradient(130deg, #071428 0%, #0F294A 52%, #1D4ED8 100%);
        color: #FFFFFF;
        padding: 1.5rem 1.8rem;
        border-radius: 18px;
        margin-bottom: 1.15rem;
        box-shadow: 0 12px 30px rgba(7, 20, 40, 0.18);
        border: 1px solid rgba(255,255,255,0.12);
    }
    .hero-eyebrow {
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        color: #93C5FD;
        margin-bottom: 0.28rem;
    }
    .cfo-hero h1 {
        color: #FFFFFF !important;
        font-size: 1.72rem;
        margin: 0 0 0.25rem 0;
        font-weight: 800;
        letter-spacing: -0.025em;
    }
    .cfo-hero p { color: #CBD5E1; font-size: 0.94rem; margin: 0; max-width: 820px; }
    .cfo-pill {
        display: inline-block;
        background: rgba(255,255,255,0.12);
        backdrop-filter: blur(6px);
        border: 1px solid rgba(255,255,255,0.22);
        border-radius: 999px;
        padding: 0.24rem 0.78rem;
        font-size: 0.74rem;
        font-weight: 600;
        color: #F8FAFC;
        margin-right: 0.45rem;
        margin-top: 0.75rem;
    }

    /* Executive Verdict Panel */
    .verdict-grid {
        display: grid;
        grid-template-columns: 1.25fr 1fr 1fr 1fr;
        gap: 0.85rem;
        margin-bottom: 1.1rem;
    }
    @media (max-width: 980px) { .verdict-grid { grid-template-columns: 1fr 1fr; } }
    .verdict-main {
        background: linear-gradient(135deg, #FEF2F2 0%, #FFFFFF 100%);
        border: 1px solid #FECACA;
        border-left: 6px solid #DC2626;
        border-radius: 14px;
        padding: 1.05rem 1.2rem;
        box-shadow: 0 4px 14px rgba(220, 38, 38, 0.08);
    }
    .verdict-badge {
        display: inline-block;
        background: #DC2626;
        color: #FFFFFF;
        font-size: 0.68rem;
        font-weight: 800;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        padding: 0.18rem 0.6rem;
        border-radius: 999px;
        margin-bottom: 0.4rem;
    }
    .verdict-num { font-size: 1.75rem; font-weight: 800; color: #991B1B; letter-spacing: -0.03em; line-height: 1.1; }
    .verdict-text { font-size: 0.82rem; color: #475569; margin-top: 0.32rem; line-height: 1.42; }

    .story-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 1.0rem 1.15rem;
        box-shadow: 0 3px 12px rgba(15, 23, 42, 0.04);
        transition: transform 0.16s ease, box-shadow 0.16s ease;
    }
    .story-card:hover { transform: translateY(-2px); box-shadow: 0 8px 20px rgba(15, 23, 42, 0.08); }
    .story-step { font-size: 0.68rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 0.28rem; }
    .story-step.g { color: #059669; } .story-step.r { color: #DC2626; } .story-step.a { color: #D97706; }
    .story-num { font-size: 1.38rem; font-weight: 800; color: #0B1F3A; letter-spacing: -0.02em; }
    .story-desc { font-size: 0.8rem; color: #64748B; margin-top: 0.25rem; line-height: 1.38; }

    /* Elevated KPI Cards with hover micro-interaction */
    .kpi-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-top: 4px solid #0B1F3A;
        border-radius: 14px;
        padding: 0.95rem 1.05rem;
        box-shadow: 0 3px 10px rgba(15, 23, 42, 0.05);
        height: 100%;
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }
    .kpi-card:hover { transform: translateY(-2px); box-shadow: 0 8px 18px rgba(15, 23, 42, 0.09); }
    .kpi-card.green { border-top-color: #059669; }
    .kpi-card.red { border-top-color: #DC2626; }
    .kpi-card.blue { border-top-color: #2563EB; }
    .kpi-card.amber { border-top-color: #D97706; }
    .kpi-label {
        font-size: 0.70rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        font-weight: 700;
        color: #64748B;
        margin-bottom: 0.35rem;
    }
    .kpi-value {
        font-size: 1.42rem;
        font-weight: 800;
        color: #0B1F3A;
        letter-spacing: -0.025em;
        line-height: 1.15;
    }
    .kpi-value.neg { color: #DC2626; }
    .kpi-value.pos { color: #059669; }
    .kpi-sub { font-size: 0.76rem; color: #64748B; margin-top: 0.35rem; line-height: 1.3; }

    /* Elevated Plotly chart containers */
    [data-testid="stPlotlyChart"] {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 0.5rem 0.6rem 0.2rem 0.6rem;
        box-shadow: 0 3px 12px rgba(15, 23, 42, 0.04);
        margin-bottom: 0.85rem;
    }

    /* Section title */
    .sec-title {
        font-size: 1.12rem;
        font-weight: 800;
        color: #0B1F3A;
        letter-spacing: -0.015em;
        border-left: 4px solid #2563EB;
        padding-left: 0.7rem;
        margin: 1.25rem 0 0.75rem 0;
    }

    /* Callout boxes */
    .callout {
        background: #FFFFFF;
        border: 1px solid #CBD5E1;
        border-left: 5px solid #0B1F3A;
        border-radius: 12px;
        padding: 0.92rem 1.15rem;
        margin-bottom: 0.9rem;
        font-size: 0.9rem;
        color: #1E293B;
        line-height: 1.48;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
    }
    .callout.danger { border-left-color: #DC2626; background: #FEF2F2; border-color: #FECACA; }
    .callout.success { border-left-color: #059669; background: #ECFDF5; border-color: #A7F3D0; }
    .callout.warn { border-left-color: #D97706; background: #FFFBEB; border-color: #FDE68A; }
    .callout.info { border-left-color: #2563EB; background: #EFF6FF; border-color: #BFDBFE; }

    /* Rec cards */
    .rec-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-left: 5px solid #0B1F3A;
        border-radius: 14px;
        padding: 1.1rem 1.3rem;
        margin-bottom: 0.95rem;
        box-shadow: 0 3px 12px rgba(15, 23, 42, 0.04);
    }
    .rec-card.red { border-left-color: #DC2626; }
    .rec-card.green { border-left-color: #059669; }
    .rec-card.amber { border-left-color: #D97706; }
    .rec-card.blue { border-left-color: #2563EB; }
    .rec-card h4 { color: #0B1F3A; margin: 0 0 0.35rem 0; font-size: 1rem; font-weight: 700; }
    .rec-card p { color: #334155; margin: 0; font-size: 0.9rem; line-height: 1.52; }

    /* Styled guide grid */
    .guide-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.75rem; margin-top: 0.4rem; }
    .guide-item { background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 10px; padding: 0.75rem 0.9rem; font-size: 0.84rem; color: #334155; }
    .guide-item b { color: #0B1F3A; display: block; margin-bottom: 0.2rem; }

    /* Dataframes */
    [data-testid="stDataFrame"] {
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        overflow: hidden;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
    }

    .footer-note {
        font-size: 0.78rem;
        color: #64748B;
        text-align: center;
        margin-top: 2.2rem;
        padding-top: 0.95rem;
        border-top: 1px solid #CBD5E1;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def kpi_card(label, value, sub="", accent="", val_class=""):
    return f"""
    <div class="kpi-card {accent}">
        <div class="kpi-label">{label}</div>
        <div class="kpi-value {val_class}">{value}</div>
        <div class="kpi-sub">{sub}</div>
    </div>
    """


@st.cache_data(show_spinner="Loading validated Zippto datasets...")
def get_data():
    return load_clean_datasets()


data = get_data()
orders_all = data["orders"]
refunds_all = data["refunds"]
exp_df = data["exp_df"]
stores_df = data["stores_df"]
cost_sheet = data["cost_sheet"]
res = data["analysis_results"]
ext_res = data["ext_results"]
bonus_res = data["bonus_results"]
answers_df = data["answers_df"]

# ---------------------------------------------------------------------------
# Sidebar Navigation & Filters
# ---------------------------------------------------------------------------
SECTIONS = [
    "Executive Overview",
    "Night vs Day Performance",
    "City Performance",
    "Night Profitability Analysis",
    "Refund Analysis",
    "Delivery Performance",
    "Experiment Analysis",
    "Bonus Insights",
    "Ask the Data",
    "Business Recommendations",
]

with st.sidebar:
    st.markdown("## 🦉 Zippto Night Owl")
    st.divider()

    page = st.radio("Navigation", SECTIONS, index=0, key="nav_section")

    st.divider()
    st.markdown("### Global Filters")
    selected_cities = st.multiselect(
        "Cities",
        options=ALL_CITIES,
        default=ALL_CITIES,
        key="filter_cities",
    )
    if not selected_cities:
        st.warning("Select at least one city. Defaulting to all 4 cities.")
        selected_cities = ALL_CITIES

    date_preset = st.selectbox(
        "Date Scope",
        options=[
            "Since Launch (28 Sep – 22 Nov 2026)",
            "All 16 Weeks (3 Aug – 22 Nov 2026)",
            "Custom Range",
        ],
        index=0,
        key="filter_preset",
    )
    if date_preset.startswith("Since Launch"):
        start_date, end_date = LAUNCH_DATE, MAX_DATE
    elif date_preset.startswith("All 16 Weeks"):
        start_date, end_date = MIN_DATE, MAX_DATE
    else:
        picked = st.date_input(
            "Custom Date Range (IST)",
            value=(LAUNCH_DATE, MAX_DATE),
            min_value=MIN_DATE,
            max_value=MAX_DATE,
            key="filter_custom_dates",
        )
        if isinstance(picked, tuple) and len(picked) == 2:
            start_date, end_date = picked
        else:
            start_date, end_date = LAUNCH_DATE, MAX_DATE

    selected_hour_bands = st.multiselect(
        "Hour Band (IST)",
        options=HOUR_BAND_ORDER,
        default=HOUR_BAND_ORDER,
        key="filter_hour_bands",
    )
    if not selected_hour_bands:
        selected_hour_bands = HOUR_BAND_ORDER

    available_weeks = sorted(
        orders_all[
            (orders_all["order_date"] >= start_date)
            & (orders_all["order_date"] <= end_date)
        ]["week_num"].unique().tolist()
    )
    selected_weeks = st.multiselect(
        "Weeks",
        options=available_weeks,
        default=available_weeks,
        format_func=lambda w: f"W{w}",
        key="filter_weeks",
    )
    if not selected_weeks:
        selected_weeks = available_weeks

    selected_groups = st.multiselect(
        "Experiment Group",
        options=ALL_GROUPS,
        default=ALL_GROUPS,
        key="filter_exp_groups",
    )
    if not selected_groups:
        selected_groups = ALL_GROUPS

    st.divider()
    st.caption(
        "**Verified Definitions**\n"
        "• Night: `00:00–03:59 IST`\n"
        "• Launch: `28 Sep 2026`\n"
        "• 16 night-enabled stores\n"
        "• 42,000 experiment users\n"
        "• 0 test orders · 0 duplicates"
    )

is_default_scope = (
    set(selected_cities) == set(ALL_CITIES)
    and start_date == LAUNCH_DATE
    and end_date == MAX_DATE
    and set(selected_hour_bands) == set(HOUR_BAND_ORDER)
    and set(selected_weeks) == set(available_weeks)
    and set(selected_groups) == set(ALL_GROUPS)
)

# Filtered slices
f_orders, f_refunds = filter_data(
    orders_all, refunds_all, selected_cities, start_date, end_date,
    hour_bands=selected_hour_bands, week_nums=selected_weeks, exp_groups=selected_groups,
)
f_night = f_orders[f_orders["is_night"]]
f_day = f_orders[~f_orders["is_night"]]
# Fixed night store cost applies when at least one night band is in view
has_night_band = any(hb in selected_hour_bands for hb in ("00–01 (Night Peak)", "02–03 (Night Tail)"))
fixed_night_cost, store_nights_count, ne_store_count = (
    compute_fixed_night_cost(stores_df, cost_sheet, selected_cities, start_date, end_date, selected_weeks=selected_weeks)
    if has_night_band
    else (0.0, 0, 0)
)
# Allocate proportionally if filtering to a single experiment group or partial night hour band
alloc_factor = 1.0
if has_night_band and fixed_night_cost > 0:
    base_o, _ = filter_data(
        orders_all, refunds_all, selected_cities, start_date, end_date,
        hour_bands=["00–01 (Night Peak)", "02–03 (Night Tail)"], week_nums=selected_weeks, exp_groups=ALL_GROUPS,
    )
    if len(base_o) > 0 and (set(selected_groups) != set(ALL_GROUPS) or len([hb for hb in selected_hour_bands if "Night" in hb]) == 1):
        alloc_factor = len(f_night) / len(base_o)
fixed_night_cost = fixed_night_cost * alloc_factor

overall_econ = summarize_segment(f_orders, fixed_cost=fixed_night_cost)
night_econ = summarize_segment(f_night, fixed_cost=fixed_night_cost)
day_econ = summarize_segment(f_day, fixed_cost=0.0)
night_share = (night_econ["orders"] / overall_econ["orders"] * 100.0) if overall_econ["orders"] else 0.0

# Hero Banner
st.markdown(
    f"""
    <div class="cfo-hero">
        <div class="hero-eyebrow">Zippto Night Owl &nbsp;•&nbsp; Executive Analytics Platform</div>
        <h1>{page}</h1>
        <p>Settling the debate with verified data: <b>are midnight-to-4 AM grocery orders making or losing money</b>, and should Zippto keep waiving the delivery fee?</p>
        <span class="cfo-pill">📅 {start_date.strftime('%d %b %Y')} – {end_date.strftime('%d %b %Y')} (IST)</span>
        <span class="cfo-pill">🏙️ {', '.join(selected_cities)}</span>
        <span class="cfo-pill">🏪 {ne_store_count} Night Stores ({store_nights_count:,} store-nights)</span>
        <span class="cfo-pill">👥 {len(selected_groups)} Exp. Group(s)</span>
        <span class="cfo-pill">✅ SHA-256 Verified Data</span>
    </div>
    """,
    unsafe_allow_html=True,
)

if not is_default_scope and page not in ("Experiment Analysis", "Bonus Insights", "Ask the Data", "Business Recommendations"):
    st.markdown(
        f"""<div class="callout info"><strong>Filtered View Active:</strong> Showing <b>{', '.join(selected_cities)}</b> from <b>{start_date.strftime('%d %b %Y')}</b> to <b>{end_date.strftime('%d %b %Y')}</b>. Select <i>Since Launch (28 Sep – 22 Nov 2026)</i> and all 4 cities to match the headline benchmark answers (Q2–Q9).</div>""",
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------------------------
# SECTION 1: EXECUTIVE OVERVIEW
# ---------------------------------------------------------------------------
if page == "Executive Overview":
    # Executive Verdict Hero Strip (answers the core question in 1 second!)
    st.markdown(
        """
        <div class="verdict-grid">
            <div class="verdict-main">
                <span class="verdict-badge">Main Verdict · Night Loses Money</span>
                <div class="verdict-num">−₹21.52 / order</div>
                <div class="verdict-text">Total 8-week night loss: <b>−₹6,31,513.43</b> (refund-adj: <b>−₹24.36/ord</b>). 15 of 16 night stores lose money.</div>
            </div>
            <div class="story-card">
                <div class="story-step g">1 · Core Order Works</div>
                <div class="story-num">+₹48.71 / order</div>
                <div class="story-desc">Positive <b>variable margin</b> before store overhead. The product itself makes money.</div>
            </div>
            <div class="story-card">
                <div class="story-step r">2 · Fixed Cost Drags</div>
                <div class="story-num">−₹70.23 / order</div>
                <div class="story-desc">₹20.61 L fixed store cost hurts low-density <b>Hyderabad (−₹52.14)</b> &amp; <b>Gurugram (−₹50.65)</b>.</div>
            </div>
            <div class="story-card">
                <div class="story-step a">3 · Free Delivery Faded</div>
                <div class="story-num">W9 +36.6% → W16 −0.03%</div>
                <div class="story-desc">Novelty effect collapsed to <b>zero lift</b> while losing <b>−₹12.48 CM / assigned user</b>.</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.expander("🧭 New here? How to use this dashboard (3 quick steps)", expanded=False):
        st.markdown(
            """
            <div class="guide-grid">
                <div class="guide-item"><b>1 · Filter on the Left Sidebar</b>Slice any metric by <i>City</i>, <i>Hour Band</i>, <i>Week</i>, <i>Experiment Group</i>, or <i>Date Scope</i>. Default view matches the 8-week post-launch benchmark.</div>
                <div class="guide-item"><b>2 · Explore the Story Tabs</b>Start with <i>Night vs Day</i> &amp; <i>City Performance</i>, check the 16-store matrix in <i>Night Profitability</i>, and inspect the novelty decay inside <i>Experiment Analysis</i>.</div>
                <div class="guide-item"><b>3 · Ask Plain-English Questions</b>Open <i>Ask the Data</i> in the sidebar to query any city, store (e.g. <code>SBEN01</code>), refund rate, forecast, or CFO recommendation instantly.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Row 1: Core Headline KPIs (incl. Repeat Rate & On-Time %)
    c1, c2, c3, c4, c5, c6, c7 = st.columns(7)
    with c1:
        st.markdown(
            kpi_card(
                "Orders (View)",
                f"{overall_econ['orders']:,}",
                f"16w total: {res['q1_delivered_orders_all_16_weeks']['delivered_orders']:,}",
                accent="blue",
            ),
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            kpi_card(
                "Net GMV",
                format_inr_compact(overall_econ["net_gmv"]),
                f"Exact: {format_inr(overall_econ['net_gmv'])}",
                accent="navy",
            ),
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            kpi_card(
                "Avg Order Value",
                format_inr(overall_econ["aov_gross"]),
                f"Night {format_inr(night_econ['aov_gross'])}",
                accent="navy",
            ),
            unsafe_allow_html=True,
        )
    with c4:
        cm_po = overall_econ["cm_per_order_primary"]
        st.markdown(
            kpi_card(
                "CM / Order",
                format_inr(cm_po, show_plus=True),
                f"Night: {format_inr(night_econ['cm_per_order_primary'])}",
                accent="green" if cm_po >= 0 else "red",
                val_class="pos" if cm_po >= 0 else "neg",
            ),
            unsafe_allow_html=True,
        )
    with c5:
        rep_show = night_econ["repeat_rate_pct"] if night_econ["orders"] > 0 else overall_econ["repeat_rate_pct"]
        rep_label = "Night Repeat Rate" if night_econ["orders"] > 0 else "Repeat Rate"
        st.markdown(
            kpi_card(
                rep_label,
                f"{rep_show:.2f}%",
                f"All view: {overall_econ['repeat_rate_pct']:.2f}%",
                accent="blue",
            ),
            unsafe_allow_html=True,
        )
    with c6:
        st.markdown(
            kpi_card(
                "On-Time %",
                f"{overall_econ['on_time_pct']:.2f}%",
                f"Night share: {night_share:.2f}%",
                accent="green",
            ),
            unsafe_allow_html=True,
        )
    with c7:
        lift = res["q12_experiment"]["night_orders_lift"]["lift_pct"]
        st.markdown(
            kpi_card(
                "Exp. Lift (Q12)",
                f"{lift:+.2f}%",
                "W16: -0.03% (novelty!)",
                accent="amber",
            ),
            unsafe_allow_html=True,
        )

    st.markdown('<div class="sec-title">Headline Verdict</div>', unsafe_allow_html=True)
    vc1, vc2 = st.columns(2)
    with vc1:
        st.markdown(
            f"""<div class="callout danger">
            <strong>Night Delivery Is Losing Money:</strong> Since launch, night orders generate <b>+₹48.71/order</b> in variable CM, but <b>₹70.23/order</b> in fixed night store costs (₹20,60,800 across 896 store-nights) pushes fully loaded CM to <b>−₹21.52/order</b> (total loss: <b>−₹6,31,513.43</b>; refund-adjusted: <b>−₹24.36/order</b>).
            </div>""",
            unsafe_allow_html=True,
        )
    with vc2:
        st.markdown(
            f"""<div class="callout warn">
            <strong>Free Delivery Grew Volume, Not Profit:</strong> Waiving the ₹25 fee lifted night orders/user by <b>+14.85%</b> (<i>p = 1.64×10⁻¹⁰</i>), but conversion barely moved (<i>p = 0.377</i>) and variable CM dropped by <b>−₹12.48 per assigned user</b> (<i>p = 4.11×10⁻⁴⁸</i>).
            </div>""",
            unsafe_allow_html=True,
        )

    # Weekly order trend + City x Hour-Band Heatmap side-by-side
    st.markdown('<div class="sec-title">Demand Trend &amp; Profitability Heatmap</div>', unsafe_allow_html=True)
    ov1, ov2 = st.columns([1.05, 1.0])
    with ov1:
        wk_df = (
            f_orders.groupby(["week_start", "is_night"], as_index=False)
            .agg(orders=("order_id", "count"))
            .pivot(index="week_start", columns="is_night", values="orders")
            .fillna(0)
            .reset_index()
        )
        if False not in wk_df.columns:
            wk_df[False] = 0
        if True not in wk_df.columns:
            wk_df[True] = 0
        wk_df = wk_df.rename(columns={False: "day_orders", True: "night_orders"}).sort_values("week_start")
        wk_df["week_label"] = pd.to_datetime(wk_df["week_start"]).dt.strftime("%d %b")
        st.plotly_chart(chart_weekly_orders(wk_df), width="stretch")
    with ov2:
        try:
            hbc_df = pd.read_csv(f"{REPORTS_DIR}/hour_band_city_unit_economics.csv")
            st.plotly_chart(chart_city_hourband_heatmap(hbc_df, HOUR_BAND_ORDER), width="stretch")
        except FileNotFoundError:
            pass

    # Benchmark 12 Answers Table (immutable from reports/business_answers.csv)
    st.markdown('<div class="sec-title">Verified Benchmark Table — All 12 Business Questions</div>', unsafe_allow_html=True)
    st.dataframe(
        answers_df.rename(
            columns={
                "question_no": "Q#",
                "question": "Business Question",
                "primary_answer": "Verified Answer",
                "secondary_detail": "Detail / Sensitivity",
                "formula_and_denominator": "Formula & Denominator",
            }
        ),
        width="stretch",
        hide_index=True,
    )
    st.download_button(
        "⬇️ Download 12 Verified Answers (CSV)",
        data=answers_df.to_csv(index=False).encode("utf-8"),
        file_name="zippto_12_business_answers.csv",
        mime="text/csv",
    )

    sql_md_path = f"{REPORTS_DIR}/12_questions_answer_table.md"
    try:
        with open(sql_md_path, "r", encoding="utf-8") as sf:
            sql_md_text = sf.read()
        with st.expander("View Exact Runnable SQL Queries for All 12 Questions (M3)"):
            st.markdown(sql_md_text)
    except FileNotFoundError:
        pass

# ---------------------------------------------------------------------------
# SECTION 2: NIGHT VS DAY PERFORMANCE
# ---------------------------------------------------------------------------
elif page == "Night vs Day Performance":
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(
            kpi_card("Night Orders", f"{night_econ['orders']:,}", f"{night_share:.2f}% share of current view", "navy"),
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            kpi_card("Day Orders", f"{day_econ['orders']:,}", f"{100 - night_share:.2f}% share of current view", "blue"),
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            kpi_card("Night CM / Order", format_inr(night_econ["cm_per_order_primary"]), f"Var CM: {format_inr(night_econ['cm_var_per_order_primary'], show_plus=True)}", "red" if night_econ["cm_per_order_primary"] < 0 else "green", "neg" if night_econ["cm_per_order_primary"] < 0 else "pos"),
            unsafe_allow_html=True,
        )
    with c4:
        st.markdown(
            kpi_card("Day CM / Order", format_inr(day_econ["cm_per_order_primary"]), f"Total: {format_inr_compact(day_econ['cm_total_primary'], show_plus=True)}", "green", "pos"),
            unsafe_allow_html=True,
        )

    col_a, col_b = st.columns(2)
    with col_a:
        st.plotly_chart(
            chart_night_vs_day_metrics(
                ["Orders"], [night_econ["orders"]], [day_econ["orders"]],
                "Order Volume: Night vs Day", "Delivered Orders", decimals=0,
            ),
            width="stretch",
        )
    with col_b:
        st.plotly_chart(
            chart_night_vs_day_metrics(
                ["Gross GMV (₹ Cr)", "Net GMV (₹ Cr)"],
                [night_econ["gross_gmv"] / 1e7, night_econ["net_gmv"] / 1e7],
                [day_econ["gross_gmv"] / 1e7, day_econ["net_gmv"] / 1e7],
                "GMV Comparison: Night vs Day (₹ Crores)", "₹ Crores", fmt_prefix="₹", fmt_suffix=" Cr", decimals=2,
            ),
            width="stretch",
        )

    col_c, col_d = st.columns(2)
    with col_c:
        st.plotly_chart(
            chart_night_vs_day_metrics(
                ["Gross AOV", "Net AOV", "Variable CM/Order", "Full CM/Order"],
                [
                    night_econ["aov_gross"],
                    night_econ["aov_net"],
                    night_econ["cm_var_per_order_primary"],
                    night_econ["cm_per_order_primary"],
                ],
                [
                    day_econ["aov_gross"],
                    day_econ["aov_net"],
                    day_econ["cm_var_per_order_primary"],
                    day_econ["cm_per_order_primary"],
                ],
                "Per-Order Value & Margin Comparison (₹)", "₹ per Order", fmt_prefix="₹", decimals=2,
            ),
            width="stretch",
        )
    with col_d:
        st.plotly_chart(
            chart_night_vs_day_metrics(
                ["On-Time %", "Refund Rate (GMV %)"],
                [night_econ["on_time_pct"], night_econ["refund_rate_gmv_pct"]],
                [day_econ["on_time_pct"], day_econ["refund_rate_gmv_pct"]],
                "SLA & Quality: On-Time % vs Refund Rate (%)", "Percentage (%)", fmt_suffix="%", decimals=2,
            ),
            width="stretch",
        )

    st.markdown('<div class="sec-title">Hourly Demand Profile (IST)</div>', unsafe_allow_html=True)
    hourly_df = (
        f_orders.groupby("order_hour_ist", as_index=False)
        .agg(orders=("order_id", "count"))
        .sort_values("order_hour_ist")
    )
    hourly_df["hour_label"] = hourly_df["order_hour_ist"].apply(lambda h: f"{h:02d}:00")
    st.plotly_chart(chart_hourly_demand(hourly_df), width="stretch")

    # M2: Hour-Band Unit Economics
    if ext_res and "hour_band_unit_economics" in ext_res:
        st.markdown('<div class="sec-title">Unit Economics by Hour Band — Full Post-Launch Benchmark (M2)</div>', unsafe_allow_html=True)
        hb_df = pd.DataFrame(ext_res["hour_band_unit_economics"])
        st.plotly_chart(chart_hour_band_cm(hb_df), width="stretch")
        st.dataframe(
            pd.DataFrame({
                "Hour Band (IST)": hb_df["hour_band"],
                "Orders": hb_df["orders"].map(lambda x: f"{x:,}"),
                "GMV / Ord": hb_df["gmv_per_order"].map(format_inr),
                "Net Rev / Ord": hb_df["net_rev_per_order"].map(format_inr),
                "Rider / Ord": hb_df["rider_cost_per_order"].map(format_inr),
                "Pack / Ord": hb_df["packaging_cost_per_order"].map(format_inr),
                "Fixed Store / Ord": hb_df["fixed_store_cost_per_order"].map(format_inr),
                "Var CM / Ord": hb_df["var_cm_per_order"].map(format_inr),
                "Full CM / Ord": hb_df["full_cm_per_order"].map(format_inr),
                "Ref-Adj CM / Ord": hb_df["full_cm_refadj_per_order"].map(format_inr),
                "Margin +?": hb_df["margin_positive"].map(lambda b: "YES" if b else "NO"),
            }),
            width="stretch",
            hide_index=True,
        )

    st.markdown('<div class="sec-title">Side-by-Side Metrics Table</div>', unsafe_allow_html=True)
    comp_df = pd.DataFrame(
        [
            ("Delivered Orders", f"{night_econ['orders']:,}", f"{day_econ['orders']:,}"),
            ("Gross GMV", format_inr(night_econ["gross_gmv"]), format_inr(day_econ["gross_gmv"])),
            ("Refunded GMV", format_inr(night_econ["refunded_gmv"]), format_inr(day_econ["refunded_gmv"])),
            ("Net GMV", format_inr(night_econ["net_gmv"]), format_inr(day_econ["net_gmv"])),
            ("Gross AOV", format_inr(night_econ["aov_gross"]), format_inr(day_econ["aov_gross"])),
            ("Avg Discount / Order", format_inr(night_econ["disc_per_order"]), format_inr(day_econ["disc_per_order"])),
            ("Avg Delivery Fee / Order", format_inr(night_econ["fee_per_order"]), format_inr(day_econ["fee_per_order"])),
            ("Avg Rider Cost / Order", format_inr(night_econ["rider_per_order"]), format_inr(day_econ["rider_per_order"])),
            ("Packaging Cost / Order", format_inr(night_econ["pack_per_order"]), format_inr(day_econ["pack_per_order"])),
            ("Night Store Fixed Cost / Order", format_inr(night_econ["store_cost_per_order"]), "₹0.00"),
            ("Variable CM / Order", format_inr(night_econ["cm_var_per_order_primary"]), format_inr(day_econ["cm_var_per_order_primary"])),
            ("Fully Loaded CM / Order (Primary)", format_inr(night_econ["cm_per_order_primary"]), format_inr(day_econ["cm_per_order_primary"])),
            ("Fully Loaded CM / Order (Refund-Adj)", format_inr(night_econ["cm_per_order_refadj"]), format_inr(day_econ["cm_per_order_refadj"])),
            ("On-Time % (≤ promised min)", f"{night_econ['on_time_pct']:.2f}%", f"{day_econ['on_time_pct']:.2f}%"),
            ("Avg Delivered / Promised Min", f"{night_econ['avg_delivered_min']:.2f}m / {night_econ['avg_promised_min']:.1f}m", f"{day_econ['avg_delivered_min']:.2f}m / {day_econ['avg_promised_min']:.1f}m"),
            ("Refund Rate (GMV %)", f"{night_econ['refund_rate_gmv_pct']:.2f}%", f"{day_econ['refund_rate_gmv_pct']:.2f}%"),
        ],
        columns=["Metric", "Night (00:00–03:59 IST)", "Day (04:00–23:59 IST)"],
    )
    st.dataframe(comp_df, width="stretch", hide_index=True)

# ---------------------------------------------------------------------------
# SECTION 3: CITY PERFORMANCE
# ---------------------------------------------------------------------------
elif page == "City Performance":
    city_rows = []
    city_night_rows = []
    for c in selected_cities:
        co = f_orders[f_orders["city"] == c]
        cn = f_night[f_night["city"] == c]
        c_fixed, c_sn, c_ne_cnt = compute_fixed_night_cost(stores_df, cost_sheet, [c], start_date, end_date)
        tot_e = summarize_segment(co, fixed_cost=c_fixed)
        tot_e["city"] = c
        city_rows.append(tot_e)

        n_e = summarize_segment(cn, fixed_cost=c_fixed)
        n_e["city"] = c
        n_e["store_nights"] = c_sn
        n_e["night_stores"] = c_ne_cnt
        city_night_rows.append(n_e)

    city_df = pd.DataFrame(city_rows).sort_values("net_gmv", ascending=False).reset_index(drop=True)
    city_df["rank"] = city_df.index + 1
    city_night_df = pd.DataFrame(city_night_rows).sort_values("cm_per_order_primary", ascending=True).reset_index(drop=True)

    best_city = city_df.iloc[0]
    worst_night = city_night_df.iloc[0]
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(kpi_card("#1 City by Net GMV", best_city["city"], format_inr(best_city["net_gmv"]), "navy"), unsafe_allow_html=True)
    with c2:
        st.markdown(kpi_card("Worst Night CM / Order", worst_night["city"], format_inr(worst_night["cm_per_order_primary"]), "red", "neg"), unsafe_allow_html=True)
    with c3:
        best_n = city_night_df.iloc[-1]
        st.markdown(kpi_card("Best Night CM / Order", best_n["city"], format_inr(best_n["cm_per_order_primary"]), "amber" if best_n["cm_per_order_primary"] < 0 else "green"), unsafe_allow_html=True)
    with c4:
        st.markdown(kpi_card("Cities Analyzed", str(len(city_df)), f"{ne_store_count} night-enabled stores", "blue"), unsafe_allow_html=True)

    col_a, col_b = st.columns(2)
    with col_a:
        st.plotly_chart(chart_city_net_gmv(city_df), width="stretch")
    with col_b:
        st.plotly_chart(chart_city_night_cm(city_night_df), width="stretch")

    st.markdown('<div class="sec-title">City Ranking & Overall Performance</div>', unsafe_allow_html=True)
    disp_city = pd.DataFrame(
        {
            "Rank": city_df["rank"],
            "City": city_df["city"],
            "Delivered Orders": city_df["orders"].map(lambda x: f"{x:,}"),
            "Gross GMV": city_df["gross_gmv"].map(format_inr),
            "Refunded GMV": city_df["refunded_gmv"].map(format_inr),
            "Net GMV": city_df["net_gmv"].map(format_inr),
            "Overall CM (Primary)": city_df["cm_total_primary"].map(format_inr),
            "On-Time %": city_df["on_time_pct"].map(lambda x: f"{x:.2f}%"),
            "Refund Rate (GMV %)": city_df["refund_rate_gmv_pct"].map(lambda x: f"{x:.2f}%"),
        }
    )
    st.dataframe(disp_city, width="stretch", hide_index=True)

    st.markdown('<div class="sec-title">City Night Economics Breakdown</div>', unsafe_allow_html=True)
    disp_cn = pd.DataFrame(
        {
            "City": city_night_df["city"],
            "Night Orders": city_night_df["orders"].map(lambda x: f"{x:,}"),
            "Fixed Cost": city_night_df["night_store_cost"].map(format_inr),
            "Fixed Cost / Order": city_night_df["store_cost_per_order"].map(format_inr),
            "Variable CM / Order": city_night_df["cm_var_per_order_primary"].map(format_inr),
            "Full CM / Order (Primary)": city_night_df["cm_per_order_primary"].map(format_inr),
            "Full CM / Order (Ref-Adj)": city_night_df["cm_per_order_refadj"].map(format_inr),
            "Total Night CM (Primary)": city_night_df["cm_total_primary"].map(format_inr),
        }
    )
    st.dataframe(disp_cn, width="stretch", hide_index=True)

    st.markdown(
        """<div class="callout info"><strong>Why Hyderabad & Gurugram Trail Bengaluru & Mumbai:</strong> Variable CM per night order is nearly identical in all four cities (₹47.68 to ₹49.65). Profitability is driven entirely by <b>order density per store-night</b>: Bengaluru spreads ₹5,15,200 over 10,070 orders (₹51.16/order), while Hyderabad spreads the same ₹5,15,200 over only 5,061 orders (₹101.80/order).</div>""",
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------------------------
# SECTION 4: NIGHT PROFITABILITY ANALYSIS
# ---------------------------------------------------------------------------
elif page == "Night Profitability Analysis":
    store_df = build_store_night_pnl(f_orders, stores_df, cost_sheet, selected_cities, start_date, end_date)
    loss_stores = int((store_df["cm_full_primary"] < 0).sum()) if not store_df.empty else 0
    prof_stores = int((store_df["cm_full_primary"] >= 0).sum()) if not store_df.empty else 0

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(kpi_card("Variable Night CM / Order", format_inr(night_econ["cm_var_per_order_primary"], show_plus=True), f"Total Var CM: {format_inr_compact(night_econ['cm_variable_primary'], show_plus=True)}", "green" if night_econ["cm_variable_primary"] >= 0 else "red", "pos" if night_econ["cm_variable_primary"] >= 0 else "neg"), unsafe_allow_html=True)
    with c2:
        st.markdown(kpi_card("Fixed Night Store Cost", format_inr_compact(fixed_night_cost), f"{store_nights_count:,} store-nights × ₹2,300", "amber"), unsafe_allow_html=True)
    with c3:
        st.markdown(kpi_card("Fully Loaded Night CM", format_inr(night_econ["cm_per_order_primary"]) + "/ord", f"Total: {format_inr(night_econ['cm_total_primary'])}", "red" if night_econ["cm_total_primary"] < 0 else "green", "neg" if night_econ["cm_total_primary"] < 0 else "pos"), unsafe_allow_html=True)
    with c4:
        st.markdown(kpi_card("Loss-Making Night Stores", f"{loss_stores} / {len(store_df)}", f"{prof_stores} profitable stores in view", "red" if loss_stores > 0 else "green"), unsafe_allow_html=True)

    st.plotly_chart(chart_night_cm_waterfall(night_econ), width="stretch")

    st.markdown(
        """<div class="callout warn"><strong>Variable vs Fully Loaded Margin:</strong> Night orders are <b>margin-positive before fixed store costs (+₹48.71/order)</b>, proving core order economics work. Losses arise because fixed night store staffing/overhead (<b>₹2,300/store-night</b>) adds <b>₹70.23/order</b> overall.</div>""",
        unsafe_allow_html=True,
    )

    if not store_df.empty:
        st.markdown('<div class="sec-title">Store Density vs Breakeven Matrix (All Night-Enabled Stores)</div>', unsafe_allow_html=True)
        sc1, sc2 = st.columns([1.05, 1.0])
        with sc1:
            st.plotly_chart(chart_store_breakeven_scatter(store_df), width="stretch")
        with sc2:
            st.plotly_chart(chart_store_profitability(store_df), width="stretch")

        disp_store = pd.DataFrame(
            {
                "Store ID": store_df["store_id"],
                "City": store_df["city"],
                "Night Orders": store_df["orders"].map(lambda x: f"{x:,}"),
                "Orders / Night": store_df["orders_per_night"].map(lambda x: f"{x:.1f}"),
                "Breakeven / Night": store_df["breakeven_orders_per_night"].map(lambda x: f"{x:.1f}" if pd.notna(x) else "—"),
                "Variable CM": store_df["cm_variable"].map(format_inr),
                "Fixed Store Cost": store_df["fixed_store_cost"].map(format_inr),
                "Fully Loaded CM": store_df["cm_full_primary"].map(format_inr),
                "CM / Order": store_df["cm_full_per_order"].map(lambda x: format_inr(x) if pd.notna(x) else "—"),
                "Status": store_df["status_flag"],
            }
        )
        st.dataframe(disp_store, width="stretch", hide_index=True)
        st.download_button(
            "⬇️ Download Store-Level Night P&L (CSV)",
            data=store_df.to_csv(index=False).encode("utf-8"),
            file_name="zippto_store_night_pnl.csv",
            mime="text/csv",
        )

        # Interactive City -> Store -> Hour Drill-Down (M5)
        st.markdown('<div class="sec-title">Interactive Drill-Down: City → Store → Hour</div>', unsafe_allow_html=True)
        dd_col1, dd_col2 = st.columns(2)
        with dd_col1:
            drill_city = st.selectbox("Select City to Drill Into", options=sorted(store_df["city"].unique().tolist()), key="drill_city")
        city_stores = sorted(store_df[store_df["city"] == drill_city]["store_id"].unique().tolist())
        with dd_col2:
            drill_store = st.selectbox("Select Night-Enabled Store", options=city_stores, key="drill_store")
        sd_orders = f_orders[f_orders["store_id"] == drill_store]
        if not sd_orders.empty:
            sd_hour = (
                sd_orders.groupby("order_hour_ist", as_index=False)
                .agg(
                    orders=("order_id", "count"),
                    gmv=("gmv", "sum"),
                    aov=("gmv", "mean"),
                    var_cm_per_order=("cm_variable_primary", "mean"),
                    on_time_pct=("is_on_time", lambda s: s.mean() * 100.0),
                    avg_min=("delivered_minutes", "mean"),
                )
                .sort_values("order_hour_ist")
            )
            sd_hour["Hour (IST)"] = sd_hour["order_hour_ist"].apply(lambda h: f"{h:02d}:00–{h:02d}:59")
            st.dataframe(
                pd.DataFrame({
                    "Hour (IST)": sd_hour["Hour (IST)"],
                    "Orders": sd_hour["orders"].map(lambda x: f"{x:,}"),
                    "Gross GMV": sd_hour["gmv"].map(format_inr),
                    "AOV": sd_hour["aov"].map(format_inr),
                    "Var CM / Ord": sd_hour["var_cm_per_order"].map(format_inr),
                    "On-Time %": sd_hour["on_time_pct"].map(lambda x: f"{x:.2f}%"),
                    "Avg Min": sd_hour["avg_min"].map(lambda x: f"{x:.2f}"),
                }),
                width="stretch",
                hide_index=True,
            )
        else:
            st.info("No orders match the current filters for this store.")

# ---------------------------------------------------------------------------
# SECTION 5: REFUND ANALYSIS
# ---------------------------------------------------------------------------
elif page == "Refund Analysis":
    total_ref_gmv = overall_econ["refunded_gmv"]
    ref_rate_gmv = overall_econ["refund_rate_gmv_pct"]
    full_ref_cnt = int(f_refunds["is_full_refund"].sum())
    part_ref_cnt = len(f_refunds) - full_ref_cnt

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(kpi_card("Refunded GMV", format_inr_compact(total_ref_gmv), f"Exact: {format_inr(total_ref_gmv)}", "red"), unsafe_allow_html=True)
    with c2:
        st.markdown(kpi_card("Overall Refund Rate (GMV)", f"{ref_rate_gmv:.2f}%", f"{len(f_refunds):,} refunded orders", "amber"), unsafe_allow_html=True)
    with c3:
        st.markdown(kpi_card("Night vs Day Rate (GMV)", f"{night_econ['refund_rate_gmv_pct']:.2f}% vs {day_econ['refund_rate_gmv_pct']:.2f}%", f"Night orders: {night_econ['refund_rate_orders_pct']:.2f}% · Day: {day_econ['refund_rate_orders_pct']:.2f}%", "red"), unsafe_allow_html=True)
    with c4:
        st.markdown(kpi_card("Full vs Partial Refunds", f"{full_ref_cnt:,} / {part_ref_cnt:,}", f"{full_ref_cnt / len(f_refunds) * 100:.2f}% full refunds" if len(f_refunds) else "—", "navy"), unsafe_allow_html=True)

    col_a, col_b = st.columns(2)
    with col_a:
        st.plotly_chart(
            chart_night_vs_day_metrics(
                ["GMV Refund Rate (%)", "Order Refund Rate (%)"],
                [night_econ["refund_rate_gmv_pct"], night_econ["refund_rate_orders_pct"]],
                [day_econ["refund_rate_gmv_pct"], day_econ["refund_rate_orders_pct"]],
                "Night vs Day Refund Rates (%)", "Percentage (%)", fmt_suffix="%", decimals=2,
            ),
            width="stretch",
        )
    with col_b:
        bins = [0, 0.25, 0.50, 0.75, 0.9999, 1.01]
        labels = ["0–25%", "25–50%", "50–75%", "75–99.9%", "100% (Full)"]
        temp_r = f_refunds.copy()
        temp_r["bucket"] = pd.cut(temp_r["refund_ratio"], bins=bins, labels=labels, include_lowest=True)
        bdf = temp_r.groupby("bucket", observed=False).size().reset_index(name="count")
        st.plotly_chart(chart_refund_buckets(bdf), width="stretch")

    # Weekly refund rate trend
    st.markdown('<div class="sec-title">Weekly Refund Rate Trend (Classified by Parent Order IST Timestamp)</div>', unsafe_allow_html=True)
    wk_ref = (
        f_orders.groupby(["week_start", "is_night"], as_index=False)
        .agg(gmv=("gmv", "sum"), ref=("refund_abs", "sum"))
    )
    wk_ref["rate"] = np.where(wk_ref["gmv"] > 0, wk_ref["ref"] / wk_ref["gmv"] * 100.0, 0.0)
    wp = wk_ref.pivot(index="week_start", columns="is_night", values="rate").reset_index().sort_values("week_start")
    if False not in wp.columns:
        wp[False] = 0.0
    if True not in wp.columns:
        wp[True] = 0.0
    wp = wp.rename(columns={False: "day_refund_rate", True: "night_refund_rate"})
    wp["week_label"] = pd.to_datetime(wp["week_start"]).dt.strftime("%d %b")
    st.plotly_chart(chart_weekly_refund_rate(wp), width="stretch")

    st.markdown(
        """<div class="callout info"><strong>Data Integrity Note:</strong> All refund rows are deduplicated and joined via <code>parent_order_id</code>. Every refund inherits its parent order's IST timestamp — eliminating the raw <b>+6 hour (+21,600 s) refund timestamp shift</b> that would otherwise misclassify night refunds into daytime and evening refunds into nighttime.</div>""",
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------------------------
# SECTION 6: DELIVERY PERFORMANCE
# ---------------------------------------------------------------------------
elif page == "Delivery Performance":
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(kpi_card("Night On-Time %", f"{night_econ['on_time_pct']:.2f}%", f"{night_econ['on_time_count']:,} / {night_econ['orders']:,} (≤15 min)", "green"), unsafe_allow_html=True)
    with c2:
        st.markdown(kpi_card("Day On-Time %", f"{day_econ['on_time_pct']:.2f}%", f"{day_econ['on_time_count']:,} / {day_econ['orders']:,} (≤10 min)", "amber"), unsafe_allow_html=True)
    with c3:
        st.markdown(kpi_card("Night Avg Delivery Time", f"{night_econ['avg_delivered_min']:.2f} min", f"Promised: {night_econ['avg_promised_min']:.1f} min", "navy"), unsafe_allow_html=True)
    with c4:
        st.markdown(kpi_card("Day Avg Delivery Time", f"{day_econ['avg_delivered_min']:.2f} min", f"Promised: {day_econ['avg_promised_min']:.1f} min", "blue"), unsafe_allow_html=True)

    st.markdown(
        """<div class="callout warn"><strong>The On-Time % Paradox:</strong> Night looks better on SLA compliance (<b>80.31% vs 66.58%</b>), yet night deliveries are actually <b>3.39 minutes slower</b> on average (12.51m vs 9.12m). The higher rate is solely due to a <b>50% longer promise window</b> at night (15 min vs 10 min).</div>""",
        unsafe_allow_html=True,
    )

    col_a, col_b = st.columns(2)
    with col_a:
        st.plotly_chart(
            chart_night_vs_day_metrics(
                ["Avg Delivered (min)", "Promised SLA (min)"],
                [night_econ["avg_delivered_min"], night_econ["avg_promised_min"]],
                [day_econ["avg_delivered_min"], day_econ["avg_promised_min"]],
                "Avg Delivery vs Promised Time (Minutes)", "Minutes", fmt_suffix=" m", decimals=2,
            ),
            width="stretch",
        )
    with col_b:
        st.plotly_chart(
            chart_night_vs_day_metrics(
                ["On-Time % (≤ promised)"],
                [night_econ["on_time_pct"]],
                [day_econ["on_time_pct"]],
                "On-Time Delivery Compliance (%)", "On-Time %", fmt_suffix="%", decimals=2,
            ),
            width="stretch",
        )

    st.plotly_chart(
        chart_delivery_time_dist(f_night["delivered_minutes"], f_day["delivered_minutes"]),
        width="stretch",
    )

    # City SLA table
    st.markdown('<div class="sec-title">City-Wise Delivery SLA Comparison</div>', unsafe_allow_html=True)
    sla_rows = []
    for c in selected_cities:
        cn = f_night[f_night["city"] == c]
        cd = f_day[f_day["city"] == c]
        sla_rows.append(
            {
                "City": c,
                "Night Orders": f"{len(cn):,}",
                "Night Avg Min": f"{cn['delivered_minutes'].mean():.2f}" if len(cn) else "—",
                "Night On-Time % (≤15m)": f"{cn['is_on_time'].mean()*100:.2f}%" if len(cn) else "—",
                "Day Orders": f"{len(cd):,}",
                "Day Avg Min": f"{cd['delivered_minutes'].mean():.2f}" if len(cd) else "—",
                "Day On-Time % (≤10m)": f"{cd['is_on_time'].mean()*100:.2f}%" if len(cd) else "—",
            }
        )
    st.dataframe(pd.DataFrame(sla_rows), width="stretch", hide_index=True)

# ---------------------------------------------------------------------------
# SECTION 7: EXPERIMENT ANALYSIS (ALL 42,000 ASSIGNED USERS — VERIFIED Q12)
# ---------------------------------------------------------------------------
elif page == "Experiment Analysis":
    exp = res["q12_experiment"]
    eo = exp["night_orders_per_assigned_user"]
    el = exp["night_orders_lift"]
    ec = exp["night_conversion"]
    ecm = exp["night_variable_cm_per_assigned_user_primary"]
    ecm_adj = exp["night_variable_cm_per_assigned_user_refadj"]
    et = exp["night_order_level_free_delivery"]
    ect = exp["night_order_level_control"]
    eaov = exp["night_aov_test"]
    srm = exp["srm_check"]
    pre = exp["pre_launch_orders_per_assigned_user_check"]
    day_chk = exp["day_orders_per_assigned_user_check"]

    st.markdown(
        """<div class="callout info"><strong>Intent-to-Treat Scope:</strong> Experiment readouts use <b>all 42,000 assigned users</b> (<code>free_delivery</code>: 21,098 · <code>control</code>: 20,902) across the full post-launch window (28 Sep – 22 Nov 2026) directly from the verified analysis output.</div>""",
        unsafe_allow_html=True,
    )

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        st.markdown(kpi_card("Assigned Users", "42,000", "21,098 Treat · 20,902 Ctrl", "navy"), unsafe_allow_html=True)
    with c2:
        st.markdown(kpi_card("Orders / User Lift", f"{el['lift_pct']:+.2f}%", f"95% CI [{el['ci95_lift_pct'][0]:+.2f}%, {el['ci95_lift_pct'][1]:+.2f}%] · p=1.64e-10", "green"), unsafe_allow_html=True)
    with c3:
        st.markdown(kpi_card("Conversion Rate Diff", f"{ec['diff_pp']:+.2f} pp", f"{ec['rate_treat_pct']:.2f}% vs {ec['rate_control_pct']:.2f}% · p=0.377 (NS)", "amber"), unsafe_allow_html=True)
    with c4:
        st.markdown(kpi_card("Night AOV Diff", format_inr(eaov["diff"], show_plus=True), f"₹475.54 vs ₹474.54 · p=0.707 (NS)", "blue"), unsafe_allow_html=True)
    with c5:
        st.markdown(kpi_card("Var CM / Assigned User", format_inr(ecm["diff"]), f"₹27.82 vs ₹40.30 · p=4.11e-48", "red", "neg"), unsafe_allow_html=True)

    col_a, col_b, col_c = st.columns(3)
    with col_a:
        st.plotly_chart(
            chart_experiment_ci(
                ["Control (₹25 Fee)", "Free Delivery (₹0 Fee)"],
                [eo["mean_control"], eo["mean_treat"]],
                [eo["ci95_control"][0], eo["ci95_treat"][0]],
                [eo["ci95_control"][1], eo["ci95_treat"][1]],
                "Night Orders / Assigned User (95% CI)", "Orders per User", decimals=4,
            ),
            width="stretch",
        )
    with col_b:
        st.plotly_chart(
            chart_experiment_ci(
                ["Control (₹25 Fee)", "Free Delivery (₹0 Fee)"],
                [ec["rate_control_pct"], ec["rate_treat_pct"]],
                [ec["ci95_control_pct"][0], ec["ci95_treat_pct"][0]],
                [ec["ci95_control_pct"][1], ec["ci95_treat_pct"][1]],
                "Night Conversion Rate % (95% CI)", "Conversion (%)", fmt_suffix="%", decimals=2,
            ),
            width="stretch",
        )
    with col_c:
        st.plotly_chart(
            chart_experiment_ci(
                ["Control (₹25 Fee)", "Free Delivery (₹0 Fee)"],
                [ecm["mean_control"], ecm["mean_treat"]],
                [ecm["ci95_control"][0], ecm["ci95_treat"][0]],
                [ecm["ci95_control"][1], ecm["ci95_treat"][1]],
                "Variable Night CM / User (95% CI)", "₹ per Assigned User", fmt_prefix="₹", decimals=2,
                colors=[GREEN, RED],
            ),
            width="stretch",
        )

    st.markdown('<div class="sec-title">Full Statistical Readout Table</div>', unsafe_allow_html=True)
    stat_df = pd.DataFrame(
        [
            ("Night Orders / Assigned User", f"{et['orders']:,} / 21,098 = {eo['mean_treat']:.4f}", f"{ect['orders']:,} / 20,902 = {eo['mean_control']:.4f}", f"+{eo['diff']:.4f} ({el['lift_pct']:+.2f}%)", f"Lift [{el['ci95_lift_pct'][0]:+.2f}%, {el['ci95_lift_pct'][1]:+.2f}%]", f"t={eo['t_stat']:.2f}, p={eo['p_value']:.3e}", "YES (Positive)"),
            ("Night Conversion Rate (≥1 order)", f"{ec['conv_treat']:,} ({ec['rate_treat_pct']:.2f}%)", f"{ec['conv_control']:,} ({ec['rate_control_pct']:.2f}%)", f"{ec['diff_pp']:+.2f} pp ({ec['rel_lift_pct']:+.2f}%)", f"[{ec['ci95_diff_pp'][0]:+.2f}, {ec['ci95_diff_pp'][1]:+.2f}] pp", f"z={ec['z_stat']:.2f}, p={ec['p_value']:.4f}", "NO"),
            ("Night AOV (Gross GMV / Order)", f"₹{eaov['mean_treat']:.2f}", f"₹{eaov['mean_control']:.2f}", f"+₹{eaov['diff']:.2f}", f"[₹{eaov['ci95_diff'][0]:.2f}, ₹{eaov['ci95_diff'][1]:.2f}]", f"t={eaov['t_stat']:.2f}, p={eaov['p_value']:.4f}", "NO"),
            ("Variable Night CM / Assigned User (Primary)", f"₹{ecm['mean_treat']:.2f}", f"₹{ecm['mean_control']:.2f}", f"₹{ecm['diff']:.2f}", f"[₹{ecm['ci95_diff'][0]:.2f}, ₹{ecm['ci95_diff'][1]:.2f}]", f"t={ecm['t_stat']:.2f}, p={ecm['p_value']:.3e}", "YES (Negative!)"),
            ("Variable Night CM / Assigned User (Ref-Adj)", f"₹{ecm_adj['mean_treat']:.2f}", f"₹{ecm_adj['mean_control']:.2f}", f"₹{ecm_adj['diff']:.2f}", f"[₹{ecm_adj['ci95_diff'][0]:.2f}, ₹{ecm_adj['ci95_diff'][1]:.2f}]", f"t={ecm_adj['t_stat']:.2f}, p={ecm_adj['p_value']:.3e}", "YES (Negative!)"),
            ("Variable Night CM / Order (excl. store cost)", f"₹{et['cm_var_per_order_primary']:.2f}", f"₹{ect['cm_var_per_order_primary']:.2f}", f"₹{et['cm_var_per_order_primary'] - ect['cm_var_per_order_primary']:.2f}", "—", "—", "—"),
            ("Fully Loaded Night CM / Order", f"₹{et['cm_per_order_primary']:.2f}", f"₹{ect['cm_per_order_primary']:.2f}", f"₹{et['cm_per_order_primary'] - ect['cm_per_order_primary']:.2f}", "—", "—", "—"),
            ("Pre-Launch Balance (W1–W8 orders/user)", f"{pre['mean_treat']:.4f}", f"{pre['mean_control']:.4f}", f"{pre['diff']:+.4f}", f"[{pre['ci95_diff'][0]:+.4f}, {pre['ci95_diff'][1]:+.4f}]", f"t={pre['t_stat']:.2f}, p={pre['p_value']:.4f}", "Balanced (PASS)"),
            ("Day Spillover (Post-launch day orders/user)", f"{day_chk['mean_treat']:.4f}", f"{day_chk['mean_control']:.4f}", f"{day_chk['diff']:+.4f}", f"[{day_chk['ci95_diff'][0]:+.4f}, {day_chk['ci95_diff'][1]:+.4f}]", f"t={day_chk['t_stat']:.2f}, p={day_chk['p_value']:.4f}", "NO (No spillover)"),
        ],
        columns=["Metric", "Free Delivery", "Control", "Diff / Lift", "95% CI", "Test Stat & p-value", "Significant?"],
    )
    st.dataframe(stat_df, width="stretch", hide_index=True)

    st.markdown(
        f"""<div class="callout success"><strong>Randomization Quality Passed:</strong> Sample Ratio Mismatch check: <b>{srm['share_treat_pct']:.3f}%</b> treatment vs {100-srm['share_treat_pct']:.3f}% control (<code>χ² = {srm['chi2']:.4f}</code>, <code>p = {srm['p_value']:.4f}</code>). Pre-launch order rate is balanced (<code>p = {pre['p_value']:.4f}</code>), and treatment fidelity is 100% (₹0 fee in Free Delivery vs ₹25 fee in Control).</div>""",
        unsafe_allow_html=True,
    )

    # M4: Weekly Novelty Effect Check (W9–W16)
    if ext_res and "weekly_novelty" in ext_res:
        st.markdown('<div class="sec-title">Weekly Novelty Effect Check — Lift Decay Across Weeks 9–16 (M4)</div>', unsafe_allow_html=True)
        nov_df = pd.DataFrame(ext_res["weekly_novelty"])
        ns = ext_res["novelty_summary"]
        st.markdown(
            f"""<div class="callout danger"><strong>CRITICAL FINDING — Strong Novelty Decay Detected:</strong> The headline <b>+14.85%</b> lift is NOT steady! It spiked at <b>+36.57%</b> in launch week (W9), dropped <b>{ns['slope_pp_per_week']:.2f} pp/week</b> (<i>t = {ns['t_stat_slope']:.2f}</i>), averaged <b>+{ns['first_4_weeks_avg_lift_pct']:.2f}%</b> in Weeks 9–12 vs <b>+{ns['last_4_weeks_avg_lift_pct']:.2f}%</b> in Weeks 13–16, and <b>completely vanished to −0.03% in Week 16</b> (95% CI [−7.50%, +7.44%]). Meanwhile, weekly variable CM loss per assigned user worsened from <b>−₹0.77</b> (W9) to <b>−₹2.17</b> (W16)!</div>""",
            unsafe_allow_html=True,
        )
        nv1, nv2 = st.columns(2)
        with nv1:
            st.plotly_chart(chart_novelty_lift(nov_df), width="stretch")
        with nv2:
            st.plotly_chart(chart_novelty_cm(nov_df), width="stretch")
        st.dataframe(
            pd.DataFrame({
                "Week": nov_df["week_label"],
                "Treat Orders": nov_df["orders_treat"].map(lambda x: f"{x:,}"),
                "Ctrl Orders": nov_df["orders_control"].map(lambda x: f"{x:,}"),
                "Lift %": nov_df["lift_pct"].map(lambda x: f"{x:+.2f}%"),
                "95% CI": [f"[{l:+.2f}%, {h:+.2f}%]" for l, h in zip(nov_df["lift_ci_low_pct"], nov_df["lift_ci_high_pct"])],
                "p-value": nov_df["p_value_orders"].map(lambda x: f"{x:.3e}" if x < 0.001 else f"{x:.4f}"),
                "Conv % (T vs C)": [f"{t:.2f}% vs {c:.2f}%" for t, c in zip(nov_df["conv_treat_pct"], nov_df["conv_control_pct"])],
                "Var CM/User Diff": nov_df["var_cm_diff_per_user"].map(format_inr),
            }),
            width="stretch",
            hide_index=True,
        )

# ---------------------------------------------------------------------------
# SECTION 9: BONUS INSIGHTS (DAY ORDERS OF NIGHT USERS + 4-WEEK FORECAST)
# ---------------------------------------------------------------------------
elif page == "Bonus Insights":
    b1 = bonus_res.get("bonus_1_day_orders_of_night_users", {})
    b2 = bonus_res.get("bonus_2_4w_night_forecast", {})

    st.markdown('<div class="sec-title">Bonus 1 — Do Night Users Order More During the Day Too?</div>', unsafe_allow_html=True)
    if b1:
        dd = b1["did_change_night_vs_all_non_night"]
        pc = b1["post_launch_day_orders_night_vs_all_non_night"]
        sp = b1["causal_experiment_day_spillover"]
        st.markdown(
            f"""<div class="callout info"><strong>Answer: NO.</strong> Across all 42,000 assigned users, night buyers placed <b>{pc['mean_a']:.4f}</b> day orders post-launch vs <b>{pc['mean_b']:.4f}</b> for all non-night users (<i>p = {pc['p_value']:.4f}</i>, NS). Difference-in-Differences (Post − Pre) is <b>{dd['diff']:+.4f}</b> orders/user (<i>p = {dd['p_value']:.4f}</i>, NS), and the randomized free-delivery spillover check shows <b>no daytime lift</b> (3.4539 vs 3.4213, <i>p = {sp['p_value']:.4f}</i>, NS).</div>""",
            unsafe_allow_html=True,
        )
        b1_df = pd.read_csv(f"{REPORTS_DIR}/bonus_night_vs_day_users.csv")
        st.dataframe(b1_df, width="stretch", hide_index=True)

    st.markdown('<div class="sec-title">Bonus 2 — 4-Week Night Demand Forecast (Weeks 17–20)</div>', unsafe_allow_html=True)
    if b2:
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(kpi_card("4-Week Forecast", f"{b2['forecast_4w_total_orders']:,.0f}", f"{b2['forecast_4w_avg_per_day']:.1f} orders/day", "blue"), unsafe_allow_html=True)
        with c2:
            st.markdown(kpi_card("Daily Trend Slope", f"{b2['trend_orders_per_day']:+.2f}/day", "Reflects fading novelty lift", "amber"), unsafe_allow_html=True)
        with c3:
            st.markdown(kpi_card("14-Day Backtest MAPE", f"{b2['backtest_ols']['MAPE_pct']:.2f}%", f"RMSE {b2['backtest_ols']['RMSE']:.2f} vs Naive {b2['backtest_naive_dow_mean']['RMSE']:.2f}", "green"), unsafe_allow_html=True)
        with c4:
            st.markdown(kpi_card("Historical Weekly Avg", f"{b2['actual_weekly_avg_w9_w16']:,.0f}", "Weeks 9–16 actual", "navy"), unsafe_allow_html=True)

        fc_df = pd.read_csv(f"{REPORTS_DIR}/bonus_4w_forecast.csv")
        st.plotly_chart(chart_4w_forecast(fc_df), width="stretch")
        wf_df = pd.DataFrame(b2["weekly_forecast"])
        st.dataframe(
            pd.DataFrame({
                "Week": wf_df["week"],
                "Date Range": wf_df["date_range"],
                "Forecast Orders": wf_df["forecast_orders"].map(lambda x: f"{x:,.0f}"),
                "95% PI (Low–High)": [f"{l:,.0f} – {h:,.0f}" for l, h in zip(wf_df["ci95_low"], wf_df["ci95_high"])],
                "Implied Gross GMV": wf_df["implied_gross_gmv"].map(format_inr),
                "Implied CM (Current Mix)": wf_df["implied_cm_current_mix"].map(format_inr),
                "Implied CM (₹25 Fee)": wf_df["implied_cm_25_fee"].map(format_inr),
            }),
            width="stretch",
            hide_index=True,
        )
        st.caption("⚠️ Caveat: Trained on 8 weeks (56 days) of history; December holiday effects are unobserved and restoring the ₹25 delivery fee may shift actual demand.")

# ---------------------------------------------------------------------------
# SECTION 10: ASK THE DATA (ZERO-API-KEY DETERMINISTIC CHAT)
# ---------------------------------------------------------------------------
elif page == "Ask the Data":
    st.markdown('<div class="sec-title">Ask the Data — Interactive Q&amp;A (Verified Metrics Only)</div>', unsafe_allow_html=True)
    st.markdown(
        """<div class="callout info"><strong>Zero-Hallucination Local Engine:</strong> Ask any question about Zippto Night Owl profitability, cities, store IDs (e.g. <code>SBEN01</code>, <code>SHYD00</code>), experiment novelty decay, refunds, SLAs, data cleaning, or the 4-week forecast. Every answer pulls directly from validated datasets — no external API key required!</div>""",
        unsafe_allow_html=True,
    )

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    st.markdown("**Quick sample questions:**")
    qcols = st.columns(3)
    for idx, sq in enumerate(SAMPLE_QUESTIONS[:6]):
        with qcols[idx % 3]:
            if st.button(sq, key=f"sample_q_{idx}", width="stretch"):
                ans_text, ans_tbl = answer_question(sq, orders_all, res, ext_res, bonus_res)
                st.session_state.chat_history.append(("user", sq, None))
                st.session_state.chat_history.append(("assistant", ans_text, ans_tbl))

    user_q = st.chat_input("Ask about Zippto Night Owl (e.g. 'How did store SBEN01 perform at night?')")
    if user_q:
        ans_text, ans_tbl = answer_question(user_q, orders_all, res, ext_res, bonus_res)
        st.session_state.chat_history.append(("user", user_q, None))
        st.session_state.chat_history.append(("assistant", ans_text, ans_tbl))

    for role, msg, tbl in st.session_state.chat_history:
        with st.chat_message(role):
            st.markdown(msg)
            if tbl is not None and not tbl.empty:
                st.dataframe(tbl, width="stretch", hide_index=True)

# ---------------------------------------------------------------------------
# SECTION 8: BUSINESS RECOMMENDATIONS
# ---------------------------------------------------------------------------
elif page == "Business Recommendations":
    st.markdown('<div class="sec-title">Executive Findings & Action Plan</div>', unsafe_allow_html=True)

    st.markdown(
        """
        <div class="rec-card green">
            <h4>1. Most Profitable City: Bengaluru (Overall & Closest to Night Breakeven)</h4>
            <p>Bengaluru ranks <b>#1 in Net GMV (₹3,21,23,771.74)</b>, contributes the largest overall CM (<b>₹47,03,279.64</b> combined post-launch day+night), and is the closest to night breakeven at <b>−₹1.77/order</b> (refund-adjusted −₹4.69/order). With 10,070 night orders across 4 stores, Bengaluru spreads fixed night store cost to <b>₹51.16/order</b> — nearly half the burden of Hyderabad and Gurugram.</p>
        </div>

        <div class="rec-card red">
            <h4>2. Worst-Performing Night City: Hyderabad (−₹52.14 / Order)</h4>
            <p>Hyderabad delivers the most negative CM per night order (<b>−₹52.14/order</b> primary; <b>−₹54.67/order</b> refund-adjusted; total night loss <b>−₹2,63,896.17</b>), narrowly ahead of Gurugram (<b>−₹50.65/order</b>, total loss <b>−₹2,65,379.95</b>). Crucially, Hyderabad's variable CM (<b>+₹49.65/order</b>) is the <i>highest</i> of all four cities — the loss is purely a <b>store-density problem</b> (5,061 orders = ₹101.80/order fixed cost). Consolidating from 4 night-enabled stores to 2 hubs per city in Hyderabad and Gurugram would cut fixed store cost per order roughly in half.</p>
        </div>

        <div class="rec-card red">
            <h4>3. Free Delivery Experiment Decision: DO NOT Continue Unconditional Free Night Delivery</h4>
            <p>Free delivery lifted night orders/user by <b>+14.85%</b> (<i>p = 1.64×10⁻¹⁰</i>), but <b>failed to convert new night users</b> (21.53% vs 21.18%, <i>p = 0.377</i>) and <b>did not lift basket size</b> (₹475.54 vs ₹474.54, <i>p = 0.707</i>). Giving away ₹25/order on all existing night orders destroyed <b>−₹12.48 of variable CM per assigned user</b> (<i>p = 4.11×10⁻⁴⁸</i>, ~₹2.63 L margin erosion on treatment users alone). Restore the <b>₹25 delivery fee</b> (control arm fully loaded CM is −₹8.25/order vs −₹32.97/order in Free Delivery) — or restrict fee waivers to high-AOV baskets (e.g., ≥₹650) or first-time night buyers only.</p>
        </div>

        <div class="rec-card amber">
            <h4>4. Operational Improvements</h4>
            <p>• <b>Rationalize night footprint:</b> Keep 4 night hubs in Bengaluru & Mumbai; test hub consolidation (4 → 2 stores) in Hyderabad & Gurugram to double orders per store-night.<br>
            • <b>Raise minimum basket / AOV incentives:</b> Night AOV is ₹100 lower than day (₹475.08 vs ₹575.30). Shifting night AOV by +₹100 adds ~₹22/order in goods margin.<br>
            • <b>Attack night refund leakage:</b> Night refund rate is <b>50% higher than day</b> (2.72% vs 1.81% of GMV; 4.62% vs 2.99% of orders) — audit late-night picking accuracy and cold-chain/missing-item drivers.<br>
            • <b>Honest SLA benchmarking:</b> Night's 80.31% on-time rate masks slower delivery (12.51m vs 9.12m day) due to a 15m vs 10m promise. Track raw delivery time alongside SLA %.</p>
        </div>

        <div class="rec-card blue">
            <h4>5. Major Financial Risks</h4>
            <p>• <b>Fixed cost drag:</b> ₹20.61 L per 8 weeks (annualized ~₹1.34 Cr) in night store fixed costs across 16 stores — scaling to more cities before fixing orders/store-night multiplies losses.<br>
            • <b>Subsidy cannibalization:</b> Blanket free-delivery subsidies primarily pay existing repeat buyers (85.72% night repeat rate) for orders they would already place.<br>
            • <b>Refund & margin sensitivity:</b> Including refunded GMV reduces night CM further from −₹21.52 to −₹24.36/order (−₹7.15 L total over 8 weeks).<br>
            • <b>Data/reporting risk (fixed in pipeline):</b> Raw UTC/IST mixing (102,224 rows), format-masked duplicates (3,702 rows), and +6 hr refund timestamp shifts would severely distort profitability if not corrected before executive reporting.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

# Footer
st.markdown(
    """
    <div class="footer-note">
        Zippto Night Owl — CFO Analytics Dashboard · Source: validated <code>data_clean/</code> &amp; <code>reports/</code> · Original files untouched (SHA-256 verified) · Night = 00:00–03:59 IST · Launch = 28 Sep 2026
    </div>
    """,
    unsafe_allow_html=True,
)
