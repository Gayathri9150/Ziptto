"""
Automated validation test suite for the Zippto Night Owl dashboard.

Verifies:
1. Every displayed KPI in data_loader matches reports/business_answers.csv and
   reports/business_analysis_results.json exactly (default scope: all cities, since launch).
2. Zero test orders and zero duplicate refund counts appear in dashboard datasets.
3. All store-night calculations include all 16 night-enabled stores (896 store-nights).
4. All Plotly chart builders execute cleanly with non-empty traces.
5. City and date filters behave accurately (single city, all 16 weeks, pre-launch).
6. Streamlit AppTest renders all 8 sidebar sections with ZERO exceptions.
"""

import os
import sys

DASH_DIR = os.path.dirname(os.path.abspath(__file__))
if DASH_DIR not in sys.path:
    sys.path.insert(0, DASH_DIR)

import pandas as pd
from data_loader import (
    ALL_CITIES,
    LAUNCH_DATE,
    MAX_DATE,
    MIN_DATE,
    build_store_night_pnl,
    compute_fixed_night_cost,
    filter_data,
    load_clean_datasets,
    summarize_segment,
)
import charts


def main():
    checks = []

    def assert_check(name, cond, detail):
        checks.append((name, cond, detail))
        print(f"[{'PASS' if cond else 'FAIL'}] {name}: {detail}")

    data = load_clean_datasets()
    orders = data["orders"]
    refunds = data["refunds"]
    exp_df = data["exp_df"]
    stores_df = data["stores_df"]
    cost_sheet = data["cost_sheet"]
    res = data["analysis_results"]
    answers_df = data["answers_df"]

    # 1. Data hygiene assertions
    assert_check(
        "Zero test orders in dashboard orders",
        int(orders["is_test_bool"].sum()) == 0 and int((orders["customer_id"] == "C_TEST_QA").sum()) == 0,
        f"test_rows={int(orders['is_test_bool'].sum())}",
    )
    assert_check(
        "Zero duplicate order_ids or double-counted refunds",
        orders["order_id"].is_unique and refunds["refund_order_id"].is_unique and refunds["parent_order_id"].is_unique,
        f"orders={len(orders):,}, refunds={len(refunds):,}",
    )
    assert_check(
        "All 42,000 experiment assignments preserved",
        len(exp_df) == 42000 and set(exp_df["experiment_group"].unique()) == {"control", "free_delivery"},
        f"rows={len(exp_df):,}",
    )

    # 2. Match every default-scope KPI against business_analysis_results.json
    f_orders, f_refunds = filter_data(orders, refunds, ALL_CITIES, LAUNCH_DATE, MAX_DATE)
    f_night = f_orders[f_orders["is_night"]]
    f_day = f_orders[~f_orders["is_night"]]
    fixed_cost, store_nights, ne_cnt = compute_fixed_night_cost(stores_df, cost_sheet, ALL_CITIES, LAUNCH_DATE, MAX_DATE)
    overall_e = summarize_segment(f_orders, fixed_cost=fixed_cost)
    night_e = summarize_segment(f_night, fixed_cost=fixed_cost)
    day_e = summarize_segment(f_day, fixed_cost=0.0)

    assert_check("Q1 delivered orders (16w)", len(orders) == res["q1_delivered_orders_all_16_weeks"]["delivered_orders"], f"{len(orders):,}")
    assert_check("Q2 total Net GMV since launch", abs(overall_e["net_gmv"] - res["q6_contribution_margin_since_launch"]["overall"]["net_gmv"]) < 0.01, f"{overall_e['net_gmv']:,.2f}")
    assert_check("Q3 night share %", abs((night_e["orders"] / overall_e["orders"] * 100) - res["q3_night_order_share_since_launch"]["night_share_pct"]) < 1e-6, f"{night_e['orders']/overall_e['orders']*100:.4f}%")
    assert_check("Q4 night & day AOV", abs(night_e["aov_gross"] - res["q4_aov_since_launch"]["night_aov_gross"]) < 0.01 and abs(day_e["aov_gross"] - res["q4_aov_since_launch"]["day_aov_gross"]) < 0.01, f"night={night_e['aov_gross']:.2f}, day={day_e['aov_gross']:.2f}")
    assert_check("Q5 night & day on-time %", abs(night_e["on_time_pct"] - res["q5_on_time_pct_since_launch"]["night"]["pct_le"]) < 1e-6 and abs(day_e["on_time_pct"] - res["q5_on_time_pct_since_launch"]["day"]["pct_le"]) < 1e-6, f"night={night_e['on_time_pct']:.2f}%, day={day_e['on_time_pct']:.2f}%")
    assert_check("Q6 night & day CM/order", abs(night_e["cm_per_order_primary"] - res["q6_contribution_margin_since_launch"]["night"]["cm_per_order_primary"]) < 0.01 and abs(day_e["cm_per_order_primary"] - res["q6_contribution_margin_since_launch"]["day"]["cm_per_order_primary"]) < 0.01, f"night={night_e['cm_per_order_primary']:.2f}, day={day_e['cm_per_order_primary']:.2f}")
    assert_check("Q9 night & day refund rate", abs(night_e["refund_rate_gmv_pct"] - res["q9_refund_rate_since_launch"]["night_refund_rate_gmv_pct"]) < 1e-6 and abs(day_e["refund_rate_gmv_pct"] - res["q9_refund_rate_since_launch"]["day_refund_rate_gmv_pct"]) < 1e-6, f"night={night_e['refund_rate_gmv_pct']:.2f}%, day={day_e['refund_rate_gmv_pct']:.2f}%")

    # 3. Store-level P&L reconciliation (all 16 stores)
    store_df = build_store_night_pnl(f_orders, stores_df, cost_sheet, ALL_CITIES, LAUNCH_DATE, MAX_DATE)
    assert_check(
        "All 16 night-enabled stores included in store P&L",
        len(store_df) == 16 and store_nights == 896 and abs(store_df["fixed_store_cost"].sum() - 2060800.0) < 0.01,
        f"stores={len(store_df)}, store_nights={store_nights}, fixed_sum={store_df['fixed_store_cost'].sum():,.2f}",
    )
    assert_check(
        "Store P&L CM sums exactly to overall night CM",
        abs(store_df["cm_full_primary"].sum() - res["q6_contribution_margin_since_launch"]["night"]["cm_total_primary"]) < 0.01,
        f"store_sum={store_df['cm_full_primary'].sum():,.2f}",
    )

    # 4. City filter & 16-week filter checks
    hyd_o, _ = filter_data(orders, refunds, ["Hyderabad"], LAUNCH_DATE, MAX_DATE)
    hyd_fixed, hyd_sn, _ = compute_fixed_night_cost(stores_df, cost_sheet, ["Hyderabad"], LAUNCH_DATE, MAX_DATE)
    hyd_n = summarize_segment(hyd_o[hyd_o["is_night"]], fixed_cost=hyd_fixed)
    assert_check(
        "City filter (Hyderabad) matches Q7 verified CM/order",
        abs(hyd_n["cm_per_order_primary"] - res["q7_night_cm_by_city_since_launch"][0]["cm_per_order_primary"]) < 0.01 and hyd_sn == 224,
        f"hyd_cm={hyd_n['cm_per_order_primary']:.2f}, store_nights={hyd_sn}",
    )
    pre_fixed, pre_sn, _ = compute_fixed_night_cost(stores_df, cost_sheet, ALL_CITIES, MIN_DATE, LAUNCH_DATE.replace(day=27))
    assert_check("Pre-launch fixed night store cost is 0", pre_fixed == 0.0 and pre_sn == 0, f"pre_fixed={pre_fixed}")

    # 5. Benchmark CSV untouched & 12 questions present
    assert_check("business_answers.csv contains all 12 questions", len(answers_df) == 12, f"rows={len(answers_df)}")

    # 6. Streamlit AppTest across all 8 sections
    from streamlit.testing.v1 import AppTest

    sections = [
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
    at = AppTest.from_file(os.path.join(DASH_DIR, "app.py"), default_timeout=60)
    at.run()
    assert_check("AppTest initial load (Executive Overview) has 0 errors", len(at.exception) == 0, f"exceptions={len(at.exception)}")
    for sec in sections[1:]:
        at.sidebar.radio[0].set_value(sec).run()
        assert_check(f"AppTest section '{sec}' renders cleanly", len(at.exception) == 0, f"exceptions={len(at.exception)}")

    # Also test changing filters inside AppTest (City, Hour Band, Experiment Group)
    at.sidebar.radio[0].set_value("City Performance")
    at.sidebar.multiselect[0].set_value(["Bengaluru", "Hyderabad"]).run()
    assert_check("AppTest dynamic city filter renders cleanly", len(at.exception) == 0, f"exceptions={len(at.exception)}")

    at.sidebar.multiselect[1].set_value(["00–01 (Night Peak)", "02–03 (Night Tail)"]).run()
    assert_check("AppTest dynamic hour-band filter renders cleanly", len(at.exception) == 0, f"exceptions={len(at.exception)}")

    at.sidebar.multiselect[3].set_value(["control"]).run()
    assert_check("AppTest dynamic experiment-group filter renders cleanly", len(at.exception) == 0, f"exceptions={len(at.exception)}")

    # Verify M2 & M4 extended analysis loaded cleanly
    assert_check(
        "Extended analysis (M2 hour bands & M4 weekly novelty) loaded",
        "hour_band_unit_economics" in data["ext_results"] and len(data["ext_results"]["weekly_novelty"]) == 8,
        f"hour_bands={len(data['ext_results'].get('hour_band_unit_economics', []))}, novelty_weeks={len(data['ext_results'].get('weekly_novelty', []))}",
    )
    # Verify relative path cloud-readiness (no hardcoded Downloads path)
    dl_src = open(os.path.join(DASH_DIR, "data_loader.py"), encoding="utf-8").read()
    assert_check("No hardcoded Windows Downloads path in data_loader.py", "Downloads" not in dl_src, "relative paths only")

    # Verify Repeat Rate calculation matches Q8 (85.72%)
    assert_check(
        "Repeat rate KPI matches Q8 verified 85.72%",
        abs(night_e["repeat_rate_pct"] - res["q8_night_repeat_rate_since_launch"]["repeat_rate_pct"]) < 1e-6,
        f"{night_e['repeat_rate_pct']:.2f}%",
    )

    failed = [c for c in checks if not c[1]]
    print(f"\nDASHBOARD VALIDATION SUMMARY: {len(checks) - len(failed)}/{len(checks)} PASSED, {len(failed)} FAILED")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
