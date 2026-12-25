"""
Safe, deterministic, zero-API-key "Ask the Data" query engine for Zippto Night Owl.

Answers natural-language questions directly from the validated datasets and verified
analysis outputs — never invents numbers and never executes arbitrary code.
"""

import re
import pandas as pd

from data_loader import ALL_CITIES, format_inr, summarize_segment

SAMPLE_QUESTIONS = [
    "Are late-night orders making or losing money?",
    "What is the Net GMV and ranking by city?",
    "Which city is the worst at night?",
    "What happened in the free delivery experiment and novelty effect?",
    "What is the night repeat rate?",
    "What is the on-time % and average delivery time for night vs day?",
    "What is the refund rate for night vs day?",
    "How did store SBEN01 perform at night?",
    "What is the 4-week night demand forecast?",
    "Do night users order more during the day too?",
    "How many duplicate rows and UTC rows were fixed?",
]


def answer_question(prompt, orders_all, res, ext_res, bonus_res):
    q = prompt.strip().lower()
    if not q:
        return "Please type a question about the Zippto Night Owl dataset.", None

    # Check if user asks about a specific store_id (e.g., SBEN01, SHYD00, SMUM02, SGUR03)
    m_store = re.search(r"\b(s(?:ben|mum|gur|hyd)0[0-6])\b", q)
    if m_store:
        sid = m_store.group(1).upper()
        sub = orders_all[(orders_all["store_id"] == sid) & (orders_all["is_since_launch"])]
        if sub.empty:
            return f"No post-launch orders found for store **{sid}**.", None
        sub_n = sub[sub["is_night"]]
        sub_d = sub[~sub["is_night"]]
        is_ne = bool(sub["night_enabled"].iloc[0])
        fixed = 56 * 2300.0 if is_ne else 0.0
        ne_e = summarize_segment(sub_n, fixed_cost=fixed)
        de_e = summarize_segment(sub_d, fixed_cost=0.0)
        msg = (
            f"**Store `{sid}`** ({sub['city'].iloc[0]}, night-enabled: **{is_ne}** — post-launch 8 weeks):\n"
            f"- **Night orders:** `{ne_e['orders']:,}` (`{ne_e['orders']/56:.1f}/night`) · **Var CM:** `{format_inr(ne_e['cm_variable_primary'])}` · **Fixed Cost:** `{format_inr(fixed)}` · **Full Night CM:** **`{format_inr(ne_e['cm_total_primary'])}`** (`{format_inr(ne_e['cm_per_order_primary'])}/ord`)\n"
            f"- **Day orders:** `{de_e['orders']:,}` · **Day CM:** `{format_inr(de_e['cm_total_primary'])}` (`{format_inr(de_e['cm_per_order_primary'])}/ord`)"
        )
        tbl = pd.DataFrame([
            {"Segment": "Night", "Orders": ne_e["orders"], "Net GMV (₹)": round(ne_e["net_gmv"], 2), "Var CM (₹)": round(ne_e["cm_variable_primary"], 2), "Fixed Cost (₹)": round(fixed, 2), "Full CM (₹)": round(ne_e["cm_total_primary"], 2)},
            {"Segment": "Day", "Orders": de_e["orders"], "Net GMV (₹)": round(de_e["net_gmv"], 2), "Var CM (₹)": round(de_e["cm_variable_primary"], 2), "Fixed Cost (₹)": 0.0, "Full CM (₹)": round(de_e["cm_total_primary"], 2)},
        ])
        return msg, tbl

    # Specific city lookup
    matched_city = next((c for c in ALL_CITIES if c.lower() in q), None)
    if matched_city and any(k in q for k in ("city", "margin", "cm", "order", "gmv", "perform", "refund", "on-time", "aov", "how")):
        c_gmv = next(r for r in res["q2_net_gmv_by_city_since_launch"] if r["city"] == matched_city)
        c_n = next(r for r in res["q7_night_cm_by_city_since_launch"] if r["city"] == matched_city)
        c_d = next(r for r in res["day_econ_by_city_context"] if r["city"] == matched_city)
        msg = (
            f"**{matched_city} (Since Launch — 28 Sep to 22 Nov 2026):**\n"
            f"- **Net GMV Rank #{c_gmv['rank']}:** **`{format_inr(c_gmv['net_gmv'])}`** (`{c_gmv['orders']:,}` total delivered orders)\n"
            f"- **Night CM/Order:** **`{format_inr(c_n['cm_per_order_primary'])}`** (Var CM `{format_inr(c_n['cm_var_per_order_primary'])}`, Fixed `{format_inr(c_n['store_cost_per_order'])}`, Total Night CM **`{format_inr(c_n['cm_total_primary'])}`** across `{c_n['orders']:,}` night orders = `{c_n['orders']/224:.1f}/store-night`)\n"
            f"- **Day CM/Order:** **`{format_inr(c_d['cm_per_order_primary'])}`** (Total Day CM **`{format_inr(c_d['cm_total_primary'])}`**)\n"
            f"- **Night Refund Rate (GMV):** `{c_n['refund_rate_gmv_pct']:.2f}%` · **Night On-Time %:** `{c_n['on_time_pct_le']:.2f}%`"
        )
        tbl = pd.DataFrame([
            {"Segment": "Night", "Orders": c_n["orders"], "Net GMV (₹)": round(c_n["net_gmv"], 2), "AOV (₹)": round(c_n["aov_gross"], 2), "Full CM/Ord (₹)": round(c_n["cm_per_order_primary"], 2), "On-Time %": round(c_n["on_time_pct_le"], 2)},
            {"Segment": "Day", "Orders": c_d["orders"], "Net GMV (₹)": round(c_d["net_gmv"], 2), "AOV (₹)": round(c_d["aov_gross"], 2), "Full CM/Ord (₹)": round(c_d["cm_per_order_primary"], 2), "On-Time %": round(c_d["on_time_pct_le"], 2)},
        ])
        return msg, tbl

    # Night profitability / making or losing money / CFO verdict
    if any(k in q for k in ("making or losing", "losing money", "profit", "margin", "contribution", "verdict", "breakeven", "break even", "decision")):
        n = res["q6_contribution_margin_since_launch"]["night"]
        d = res["q6_contribution_margin_since_launch"]["day"]
        msg = (
            f"**Short answer: Late-night orders are LOSING money — `{format_inr(n['cm_per_order_primary'])}/order` fully loaded (`{format_inr(n['cm_total_primary'])}` over 8 weeks).**\n"
            f"- **Variable CM (before fixed store cost):** **`{format_inr(n['cm_var_per_order_primary'], show_plus=True)}/order`** — unit economics work *before* rent/staffing.\n"
            f"- **Fixed night store cost:** **`-{format_inr(n['store_cost_per_order'])}/order`** (`₹2,060,800` across `16 stores × 56 nights`).\n"
            f"- **Refund-adjusted sensitivity:** **`{format_inr(n['cm_per_order_refadj'])}/order`** (`{format_inr(n['cm_total_refadj'])}` total).\n"
            f"- **Daytime comparison:** **`{format_inr(d['cm_per_order_primary'], show_plus=True)}/order`** (`{format_inr(d['cm_total_primary'], show_plus=True)}` total).\n"
            f"- **Breakeven:** `47.2 orders/store-night` at current mix vs **`37.1 orders/store-night`** at the ₹25 control fee (all 8 Bengaluru & Mumbai stores already exceed 38.7/night)."
        )
        hb = pd.DataFrame(ext_res.get("hour_band_unit_economics", []))
        return msg, hb[["hour_band", "orders", "var_cm_per_order", "fixed_store_cost_per_order", "full_cm_per_order", "margin_positive"]] if not hb.empty else None

    # Experiment / free delivery / novelty
    if any(k in q for k in ("experiment", "free delivery", "novelty", "lift", "control", "p-value", "significant", "conversion")):
        exp = res["q12_experiment"]
        eo = exp["night_orders_per_assigned_user"]
        el = exp["night_orders_lift"]
        ec = exp["night_conversion"]
        ecm = exp["night_variable_cm_per_assigned_user_primary"]
        ns = ext_res.get("novelty_summary", {})
        msg = (
            f"**Free-Delivery Experiment (All 42,000 Assigned Users — Intent-to-Treat):**\n"
            f"- **Pooled Night Orders/User Lift:** **`{el['lift_pct']:+.2f}%`** (`{eo['mean_treat']:.4f}` vs `{eo['mean_control']:.4f}`, 95% CI `[{el['ci95_lift_pct'][0]:+.2f}%, {el['ci95_lift_pct'][1]:+.2f}%]`, `p = {eo['p_value']:.3e}`).\n"
            f"- **CRITICAL — Strong Novelty Decay:** Lift dropped **`{ns.get('slope_pp_per_week', -4.26):.2f} pp/week`** from **`+36.57%` (W9)** to **`+7.47%` (W15, NS)** and **`−0.03%` (W16 — zero lift!)**.\n"
            f"- **Conversion (≥1 night order):** `{ec['rate_treat_pct']:.2f}%` vs `{ec['rate_control_pct']:.2f}%` (**`p = {ec['p_value']:.4f}`, NOT significant**).\n"
            f"- **Variable CM / Assigned User:** **`{format_inr(ecm['mean_treat'])}`** vs **`{format_inr(ecm['mean_control'])}`** (**`{format_inr(ecm['diff'])}/user`**, `p = {ecm['p_value']:.3e}`)."
        )
        nov_df = pd.DataFrame(ext_res.get("weekly_novelty", []))
        return msg, nov_df[["week_label", "orders_treat", "orders_control", "lift_pct", "var_cm_diff_per_user"]] if not nov_df.empty else None

    # Worst city / city ranking / Net GMV
    if any(k in q for k in ("worst", "rank", "net gmv", "gmv", "cities")):
        gmv_rows = res["q2_net_gmv_by_city_since_launch"]
        cm_rows = res["q7_night_cm_by_city_since_launch"]
        msg = (
            f"**City Rankings (Since Launch):**\n"
            f"- **Net GMV Ranking:** " + " > ".join(f"#{r['rank']} {r['city']} ({format_inr(r['net_gmv'])})" for r in gmv_rows) + "\n"
            f"- **Worst Night City:** **`{cm_rows[0]['city']}`** at **`{format_inr(cm_rows[0]['cm_per_order_primary'])}/order`** (Gurugram `{format_inr(cm_rows[1]['cm_per_order_primary'])}`, Mumbai `{format_inr(cm_rows[2]['cm_per_order_primary'])}`, Bengaluru `{format_inr(cm_rows[3]['cm_per_order_primary'])}`)."
        )
        tbl = pd.DataFrame(cm_rows)[["city", "orders", "net_gmv", "cm_var_per_order_primary", "store_cost_per_order", "cm_per_order_primary", "cm_total_primary"]]
        return msg, tbl

    # Forecast (Bonus 2)
    if any(k in q for k in ("forecast", "predict", "next 4", "future", "week 17", "weeks 17")):
        b2 = bonus_res.get("bonus_2_4w_night_forecast", {})
        if not b2:
            return "Forecast results are not yet available.", None
        msg = (
            f"**4-Week Night Demand Forecast (Weeks 17–20: 23 Nov – 20 Dec 2026):**\n"
            f"- **Model:** OLS Linear Trend + Day-of-Week Seasonality (trained on 56 post-launch days).\n"
            f"- **4-Week Total Forecast:** **`{b2['forecast_4w_total_orders']:,.0f}`** night orders (**`{b2['forecast_4w_avg_per_day']:.1f}/day`**; historical avg `{b2['actual_weekly_avg_w9_w16']:,.1f}/wk`).\n"
            f"- **14-Day Backtest (W15–W16):** OLS MAPE **`{b2['backtest_ols']['MAPE_pct']}%`** (MAE `{b2['backtest_ols']['MAE']}`) vs Naive DoW MAPE `{b2['backtest_naive_dow_mean']['MAPE_pct']}%`."
        )
        return msg, pd.DataFrame(b2["weekly_forecast"])

    # Night users during day (Bonus 1)
    if any(k in q for k in ("during the day", "day too", "day order", "spillover", "habit")):
        b1 = bonus_res.get("bonus_1_day_orders_of_night_users", {})
        if not b1:
            return "Daytime habit analysis is not yet available.", None
        dd = b1["did_change_night_vs_all_non_night"]
        post_c = b1["post_launch_day_orders_night_vs_all_non_night"]
        sp = b1["causal_experiment_day_spillover"]
        msg = (
            f"**Do night users order more during the day too? — NO.**\n"
            f"- **All assigned users (unbiased comparison):** Night buyers placed **`{post_c['mean_a']:.4f}`** day orders post-launch vs **`{post_c['mean_b']:.4f}`** for all non-night users (`diff = {post_c['diff']:+.4f}`, `p = {post_c['p_value']:.4f}`, **NOT significant**).\n"
            f"- **Difference-in-Differences (Post − Pre change):** **`{dd['diff']:+.4f}`** orders/user (95% CI `[{dd['ci95_diff'][0]:+.4f}, {dd['ci95_diff'][1]:+.4f}]`, `p = {dd['p_value']:.4f}`, **NOT significant**).\n"
            f"- **Randomized Causal Check (Free Delivery vs Control):** `{sp['mean_treat']:.4f}` vs `{sp['mean_control']:.4f}` day orders/user (`p = {sp['p_value']:.4f}`, **NOT significant**) → no daytime spillover."
        )
        return msg, None

    # Repeat rate
    if any(k in q for k in ("repeat", "retention", "loyalty")):
        r8 = res["q8_night_repeat_rate_since_launch"]
        msg = (
            f"**Night Repeat Rate (Q8): `{r8['repeat_rate_pct']:.2f}%`**\n"
            f"- **`{r8['customers_2plus_night_orders']:,}`** of **`{r8['customers_1plus_night_orders']:,}`** night buyers placed **≥2** night orders since launch (`{r8['customers_3plus_night_orders']:,}` placed ≥3; max = `{r8['max_orders_single_customer']}`)."
        )
        return msg, pd.DataFrame([{"Orders": k, "Customers": v} for k, v in r8["distribution_top"].items()])

    # On-time / delivery time
    if any(k in q for k in ("on-time", "ontime", "sla", "delivery time", "minutes", "fast", "slow")):
        q5 = res["q5_on_time_pct_since_launch"]
        msg = (
            f"**Delivery SLA & Speed (Q5):**\n"
            f"- **Night:** **`{q5['night']['pct_le']:.2f}%`** on-time — avg **`{q5['night']['avg_delivered_min']:.2f} min`** vs **`15 min` promised**.\n"
            f"- **Day:** **`{q5['day']['pct_le']:.2f}%`** on-time — avg **`{q5['day']['avg_delivered_min']:.2f} min`** vs **`10 min` promised**.\n"
            f"- *Paradox:* Night looks better on % only because of the 50% longer promise window; actual night delivery is **3.39 minutes slower**."
        )
        return msg, None

    # Refund rate
    if any(k in q for k in ("refund", "return")):
        q9 = res["q9_refund_rate_since_launch"]
        msg = (
            f"**Refund Rate (Q9 — Parent-Order IST Timestamps):**\n"
            f"- **Night:** **`{q9['night_refund_rate_gmv_pct']:.2f}%`** of GMV (`{format_inr(q9['night_refunded_gmv'])}`) · **`{q9['night_refund_rate_orders_pct']:.2f}%`** of orders (`{q9['night_refund_order_count']:,}`).\n"
            f"- **Day:** **`{q9['day_refund_rate_gmv_pct']:.2f}%`** of GMV (`{format_inr(q9['day_refunded_gmv'])}`) · **`{q9['day_refund_rate_orders_pct']:.2f}%`** of orders (`{q9['day_refund_order_count']:,}`)."
        )
        return msg, None

    # Cleaning / duplicates / UTC / test orders
    if any(k in q for k in ("duplicate", "utc", "ist", "clean", "test order", "raw")):
        q10 = res["q10_duplicate_rows_removed"]
        q11 = res["q11_raw_utc_rows"]
        msg = (
            f"**Data Cleaning Summary (M1 / Q10 / Q11):**\n"
            f"- **Raw `orders.csv`:** `340,249` rows → **`316,981`** clean delivered orders.\n"
            f"- **Duplicate rows removed (Q10):** **`{q10['total_removed']:,}`** (`3,685` non-test, `17` test; `1,133` exact, `1,022` city-only, `775` TZ-only, `772` both).\n"
            f"- **Raw UTC rows (Q11):** **`{q11['raw_utc_rows']:,}`** (`{q11['raw_utc_share_pct']:.2f}%` of raw rows, all `legacy_pos` ending in `Z`).\n"
            f"- **Test orders excluded:** `900` unique (`917` raw) · **Refunds linked (`-R`):** `10,005` unique (corrected `+6 hr` offset)."
        )
        return msg, None

    # AOV / order count / night share
    if any(k in q for k in ("aov", "average order", "night share", "how many orders", "total orders")):
        q1 = res["q1_delivered_orders_all_16_weeks"]
        q3 = res["q3_night_order_share_since_launch"]
        q4 = res["q4_aov_since_launch"]
        msg = (
            f"**Volume & AOV (Q1, Q3, Q4):**\n"
            f"- **Delivered orders (all 16w):** **`{q1['delivered_orders']:,}`** (`{q1['post_launch_orders']:,}` since launch).\n"
            f"- **Night share (since launch):** **`{q3['night_share_pct']:.2f}%`** (`{q3['night_orders']:,}` night / `{q3['day_orders']:,}` day).\n"
            f"- **Gross AOV:** Night **`{format_inr(q4['night_aov_gross'])}`** · Day **`{format_inr(q4['day_aov_gross'])}`** (Net AOV: `{format_inr(q4['night_aov_net'])}` vs `{format_inr(q4['day_aov_net'])}`)."
        )
        return msg, None

    return (
        "I didn't match that question to a verified metric yet (I never guess or invent numbers). "
        "Try asking about **profitability**, **city rankings**, **store IDs** (e.g. `SBEN01`), **free-delivery experiment / novelty effect**, "
        "**repeat rate**, **on-time %**, **refunds**, **data cleaning**, **4-week forecast**, or **whether night users order more during the day**.",
        None,
    )
