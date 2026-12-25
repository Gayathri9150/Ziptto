"""
Zippto Night Owl — Extended Analysis for Rubric M2 & M4:
  M2: Unit economics (CM/order) by HOUR BAND and HOUR BAND x CITY (plus hourly 00-03).
  M4: Weekly novelty-effect analysis across Weeks 9-16 (free_delivery vs control).

Reads ONLY validated data_clean/ + reference/ (never modifies originals).
Outputs:
  - reports/hour_band_unit_economics.csv
  - reports/hour_band_city_unit_economics.csv
  - reports/experiment_weekly_novelty.csv
  - reports/extended_analysis_results.json
"""

import json
import math
import os
from datetime import timedelta

import numpy as np
import pandas as pd

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN_DIR = os.path.join(PROJECT_DIR, "data_clean")
REF_DIR = os.path.join(PROJECT_DIR, "reference")
REPORTS_DIR = os.path.join(PROJECT_DIR, "reports")

HOUR_BAND_ORDER = [
    "00–01 (Night Peak)",
    "02–03 (Night Tail)",
    "06–11 (Morning)",
    "12–16 (Afternoon)",
    "17–21 (Evening)",
    "22–23 (Late Evening)",
]


def assign_hour_band(h):
    if h in (0, 1):
        return "00–01 (Night Peak)"
    if h in (2, 3):
        return "02–03 (Night Tail)"
    if 6 <= h <= 11:
        return "06–11 (Morning)"
    if 12 <= h <= 16:
        return "12–16 (Afternoon)"
    if 17 <= h <= 21:
        return "17–21 (Evening)"
    if h in (22, 23):
        return "22–23 (Late Evening)"
    return "04–05 (Closed)"


def two_sided_p(z):
    return math.erfc(abs(z) / math.sqrt(2.0))


def welch_diff(vt, vc):
    nt, nc = len(vt), len(vc)
    mt, mc = float(np.mean(vt)), float(np.mean(vc))
    var_t = float(np.var(vt, ddof=1))
    var_c = float(np.var(vc, ddof=1))
    se = math.sqrt(var_t / nt + var_c / nc)
    diff = mt - mc
    t_stat = diff / se if se > 0 else 0.0
    p_val = two_sided_p(t_stat)
    ci_l = diff - 1.95996398454 * se
    ci_h = diff + 1.95996398454 * se
    if mc > 0 and mt > 0:
        ratio = mt / mc
        se_ratio = ratio * math.sqrt((var_t / nt) / (mt ** 2) + (var_c / nc) / (mc ** 2))
        lift_pct = (ratio - 1.0) * 100.0
        lift_ci = [lift_pct - 1.95996398454 * se_ratio * 100.0, lift_pct + 1.95996398454 * se_ratio * 100.0]
    else:
        lift_pct, lift_ci = 0.0, [0.0, 0.0]
    return mt, mc, diff, [ci_l, ci_h], lift_pct, lift_ci, t_stat, p_val


def main():
    with open(os.path.join(REF_DIR, "cost_sheet.json"), encoding="utf-8") as f:
        cost_sheet = json.load(f)
    gm_rate = float(cost_sheet["gross_margin_on_goods"])
    pack_cost = float(cost_sheet["packaging_cost_per_order"])
    night_store_cost_per_night = float(cost_sheet["night_store_cost_per_store_per_night_inr"])
    rider_df = pd.read_csv(os.path.join(REF_DIR, "cost_rider_by_hour.csv"))
    rider_map = dict(zip(rider_df["hour"].astype(int), rider_df["rider_cost_per_order"].astype(float)))
    stores_df = pd.read_csv(os.path.join(REF_DIR, "stores.csv"))
    stores_df["night_enabled"] = stores_df["night_enabled"].astype(str) == "True"

    orders = pd.read_csv(os.path.join(CLEAN_DIR, "orders_clean.csv"), low_memory=False)
    refunds = pd.read_csv(os.path.join(CLEAN_DIR, "refunds_clean.csv"), low_memory=False)
    exp_df = pd.read_csv(os.path.join(CLEAN_DIR, "experiment_assignment_clean.csv"))

    # Filter post-launch delivered orders
    sl = orders[orders["is_since_launch"].astype(str) == "True"].copy()
    sl["order_hour_ist"] = sl["order_hour_ist"].astype(int)
    sl["is_night"] = sl["is_night"].astype(str) == "True"
    sl["gmv"] = sl["gmv"].astype(float)
    sl["discount"] = sl["discount"].astype(float)
    sl["delivery_fee"] = sl["delivery_fee"].astype(float)
    sl["rider_cost"] = sl["order_hour_ist"].map(rider_map)
    sl["packaging_cost"] = pack_cost
    sl["hour_band"] = sl["order_hour_ist"].apply(assign_hour_band)
    sl["order_dt"] = pd.to_datetime(sl["order_date_ist"])
    # Week number: Week 1 starts 2026-08-03, Week 9 starts 2026-09-28
    sl["week_num"] = ((sl["order_dt"] - pd.Timestamp("2026-08-03")).dt.days // 7) + 1
    sl["week_start"] = (pd.Timestamp("2026-08-03") + pd.to_timedelta((sl["week_num"] - 1) * 7, unit="D")).dt.strftime("%Y-%m-%d")

    # Join refunds (already parent-linked, 0 dupes)
    ref_map = refunds.set_index("parent_order_id")["gmv"].abs().to_dict()
    sl["refund_abs"] = sl["order_id"].map(ref_map).fillna(0.0)
    sl["net_rev_primary"] = gm_rate * (sl["gmv"] - sl["discount"]) + sl["delivery_fee"]
    sl["cm_var_primary"] = sl["net_rev_primary"] - sl["rider_cost"] - sl["packaging_cost"]
    sl["net_rev_refadj"] = gm_rate * (sl["gmv"] - sl["refund_abs"] - sl["discount"]) + sl["delivery_fee"]
    sl["cm_var_refadj"] = sl["net_rev_refadj"] - sl["rider_cost"] - sl["packaging_cost"]

    # Allocate fixed night store cost (₹2,300/store-night = ₹2,060,800 total) across night orders by store-night
    # Note: allocating proportionally by order share within each (store_id, order_date_ist) preserves exact sum!
    sn_counts = sl[sl["is_night"]].groupby(["store_id", "order_date_ist"])["order_id"].transform("count")
    sl["fixed_store_cost"] = 0.0
    sl.loc[sl["is_night"], "fixed_store_cost"] = night_store_cost_per_night / sn_counts
    sl["cm_full_primary"] = sl["cm_var_primary"] - sl["fixed_store_cost"]
    sl["cm_full_refadj"] = sl["cm_var_refadj"] - sl["fixed_store_cost"]

    # Sanity check fixed store cost sum == 2,060,800.00
    assert abs(sl["fixed_store_cost"].sum() - 2060800.0) < 0.01, f"Fixed cost mismatch: {sl['fixed_store_cost'].sum()}"

    # 1. M2: Hour Band unit economics (overall)
    def summarize_group(df):
        n = len(df)
        gmv = float(df["gmv"].sum())
        disc = float(df["discount"].sum())
        ref = float(df["refund_abs"].sum())
        fee = float(df["delivery_fee"].sum())
        nr = float(df["net_rev_primary"].sum())
        rider = float(df["rider_cost"].sum())
        pack = float(df["packaging_cost"].sum())
        fixed = float(df["fixed_store_cost"].sum())
        cm_var = float(df["cm_var_primary"].sum())
        cm_full = float(df["cm_full_primary"].sum())
        cm_full_ref = float(df["cm_full_refadj"].sum())
        return {
            "orders": int(n),
            "gmv_per_order": round(gmv / n, 2),
            "discount_per_order": round(disc / n, 2),
            "goods_margin_per_order": round(gm_rate * (gmv - disc) / n, 2),
            "delivery_fee_per_order": round(fee / n, 2),
            "net_rev_per_order": round(nr / n, 2),
            "rider_cost_per_order": round(rider / n, 2),
            "packaging_cost_per_order": round(pack / n, 2),
            "fixed_store_cost_per_order": round(fixed / n, 2),
            "var_cm_per_order": round(cm_var / n, 2),
            "full_cm_per_order": round(cm_full / n, 2),
            "full_cm_refadj_per_order": round(cm_full_ref / n, 2),
            "total_fixed_cost": round(fixed, 2),
            "total_full_cm": round(cm_full, 2),
            "margin_positive": bool(cm_full > 0),
            "refund_rate_gmv_pct": round(ref / gmv * 100.0, 2) if gmv else 0.0,
        }

    hb_rows = []
    for hb in HOUR_BAND_ORDER:
        sub = sl[sl["hour_band"] == hb]
        if len(sub) > 0:
            row = {"hour_band": hb}
            row.update(summarize_group(sub))
            hb_rows.append(row)
    hb_df = pd.DataFrame(hb_rows)
    hb_df.to_csv(os.path.join(REPORTS_DIR, "hour_band_unit_economics.csv"), index=False)

    # Also Hour Band x City
    hbc_rows = []
    for hb in HOUR_BAND_ORDER:
        for c in ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]:
            sub = sl[(sl["hour_band"] == hb) & (sl["city"] == c)]
            if len(sub) > 0:
                row = {"hour_band": hb, "city": c}
                row.update(summarize_group(sub))
                hbc_rows.append(row)
    hbc_df = pd.DataFrame(hbc_rows)
    hbc_df.to_csv(os.path.join(REPORTS_DIR, "hour_band_city_unit_economics.csv"), index=False)

    # Exact night hours 0,1,2,3 (sanity check)
    nh_rows = []
    for h in [0, 1, 2, 3]:
        sub = sl[sl["order_hour_ist"] == h]
        row = {"hour_ist": h}
        row.update(summarize_group(sub))
        nh_rows.append(row)

    # 2. M4: Weekly Novelty Effect (Weeks 9 through 16)
    treat_ids = exp_df[exp_df["experiment_group"] == "free_delivery"]["customer_id"].values
    ctrl_ids = exp_df[exp_df["experiment_group"] == "control"]["customer_id"].values
    n_treat, n_ctrl = len(treat_ids), len(ctrl_ids)

    sl_night = sl[sl["is_night"]].merge(exp_df[["customer_id", "experiment_group"]], on="customer_id", how="left")
    novelty_rows = []
    for w in range(9, 17):
        sub = sl_night[sl_night["week_num"] == w]
        w_start = sub["week_start"].iloc[0]
        # Orders per assigned user
        t_ord_map = sub[sub["experiment_group"] == "free_delivery"].groupby("customer_id")["order_id"].count().to_dict()
        c_ord_map = sub[sub["experiment_group"] == "control"].groupby("customer_id")["order_id"].count().to_dict()
        t_vals = np.array([t_ord_map.get(cid, 0) for cid in treat_ids], dtype=float)
        c_vals = np.array([c_ord_map.get(cid, 0) for cid in ctrl_ids], dtype=float)
        mt, mc, diff, ci, lift, lift_ci, tstat, pval = welch_diff(t_vals, c_vals)

        # Conversion
        t_conv = float(np.mean(t_vals >= 1) * 100.0)
        c_conv = float(np.mean(c_vals >= 1) * 100.0)

        # Variable CM per assigned user
        t_cm_map = sub[sub["experiment_group"] == "free_delivery"].groupby("customer_id")["cm_var_primary"].sum().to_dict()
        c_cm_map = sub[sub["experiment_group"] == "control"].groupby("customer_id")["cm_var_primary"].sum().to_dict()
        t_cm = np.array([t_cm_map.get(cid, 0.0) for cid in treat_ids], dtype=float)
        c_cm = np.array([c_cm_map.get(cid, 0.0) for cid in ctrl_ids], dtype=float)
        cmt, cmc, cmdiff, cmci, _, _, cmtstat, cmpval = welch_diff(t_cm, c_cm)

        # AOV
        t_aov = float(sub[sub["experiment_group"] == "free_delivery"]["gmv"].mean())
        c_aov = float(sub[sub["experiment_group"] == "control"]["gmv"].mean())

        novelty_rows.append(
            {
                "week_num": w,
                "week_label": f"W{w} ({pd.Timestamp(w_start).strftime('%d %b')})",
                "week_start": w_start,
                "orders_treat": int(t_vals.sum()),
                "orders_control": int(c_vals.sum()),
                "orders_per_user_treat": round(mt, 4),
                "orders_per_user_control": round(mc, 4),
                "diff_orders_per_user": round(diff, 4),
                "lift_pct": round(lift, 2),
                "lift_ci_low_pct": round(lift_ci[0], 2),
                "lift_ci_high_pct": round(lift_ci[1], 2),
                "p_value_orders": float(pval),
                "conv_treat_pct": round(t_conv, 2),
                "conv_control_pct": round(c_conv, 2),
                "aov_treat": round(t_aov, 2),
                "aov_control": round(c_aov, 2),
                "var_cm_per_user_treat": round(cmt, 2),
                "var_cm_per_user_control": round(cmc, 2),
                "var_cm_diff_per_user": round(cmdiff, 2),
                "p_value_cm": float(cmpval),
            }
        )
    nov_df = pd.DataFrame(novelty_rows)
    nov_df.to_csv(os.path.join(REPORTS_DIR, "experiment_weekly_novelty.csv"), index=False)

    # Simple OLS slope on weekly lift % across W9-W16 to test novelty decay
    x = np.arange(len(novelty_rows), dtype=float)
    y = np.array([r["lift_pct"] for r in novelty_rows], dtype=float)
    slope, intercept = np.polyfit(x, y, 1)
    y_hat = slope * x + intercept
    resid = y - y_hat
    se_slope = math.sqrt(float(np.sum(resid ** 2)) / (len(x) - 2) / float(np.sum((x - x.mean()) ** 2)))
    t_slope = slope / se_slope if se_slope > 0 else 0.0
    # 6 df t-test approx / note
    first_4_avg = float(np.mean(y[:4]))
    last_4_avg = float(np.mean(y[4:]))

    out = {
        "hour_band_unit_economics": hb_rows,
        "night_hours_detail": nh_rows,
        "hour_band_city_rows": len(hbc_rows),
        "weekly_novelty": novelty_rows,
        "novelty_summary": {
            "first_4_weeks_avg_lift_pct": round(first_4_avg, 2),
            "last_4_weeks_avg_lift_pct": round(last_4_avg, 2),
            "slope_pp_per_week": round(float(slope), 2),
            "se_slope": round(float(se_slope), 2),
            "t_stat_slope": round(float(t_slope), 2),
            "interpretation": (
                "No meaningful novelty decay detected; lift persists across Weeks 9–16."
                if abs(last_4_avg - first_4_avg) < 5.0 or abs(t_slope) < 2.45
                else "Potential novelty effect detected between early and late weeks."
            ),
        },
        "reconciliation": {
            "total_orders_hour_bands": int(hb_df["orders"].sum()),
            "total_fixed_cost_allocated": round(float(hb_df["total_fixed_cost"].sum()), 2),
            "total_full_cm_hour_bands": round(float(hb_df["total_full_cm"].sum()), 2),
            "total_novelty_orders": int(nov_df["orders_treat"].sum() + nov_df["orders_control"].sum()),
        },
    }
    with open(os.path.join(REPORTS_DIR, "extended_analysis_results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    print("=== HOUR BAND UNIT ECONOMICS ===")
    print(hb_df[["hour_band", "orders", "net_rev_per_order", "rider_cost_per_order", "fixed_store_cost_per_order", "var_cm_per_order", "full_cm_per_order", "margin_positive"]].to_string(index=False))
    print("\n=== WEEKLY NOVELTY CHECK (W9-W16) ===")
    print(nov_df[["week_label", "orders_treat", "orders_control", "lift_pct", "lift_ci_low_pct", "lift_ci_high_pct", "conv_treat_pct", "conv_control_pct", "var_cm_diff_per_user"]].to_string(index=False))
    print("\nNovelty summary:", out["novelty_summary"])
    print("Reconciliation:", out["reconciliation"])


if __name__ == "__main__":
    main()
