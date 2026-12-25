"""
Zippto Night Owl - Reproducible Business Analysis (All 12 Questions)

Uses ONLY validated files in data_clean/ plus read-only reference files
(stores.csv, cost_sheet.json, cost_rider_by_hour.csv, and raw orders.csv
solely for Q11 raw UTC row count verification & SHA-256 check).

Outputs:
- reports/business_answers.csv
- reports/business_analysis_results.json (full structured results + validations)

Does NOT create dashboard or CFO memo.
"""

import csv
import hashlib
import json
import math
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta

RAW_DIR = r"C:\Users\GAYATHRI\Downloads\Zippto_Night_Owl"
PROJECT_DIR = r"C:\Users\GAYATHRI\Documents\Zippto_Night_Owl"
CLEAN_DIR = os.path.join(PROJECT_DIR, "data_clean")
REPORTS_DIR = os.path.join(PROJECT_DIR, "reports")

LAUNCH_DATE = datetime(2026, 9, 28).date()
END_DATE = datetime(2026, 11, 22).date()


def load_csv(path):
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def norm_cdf(z):
    return 0.5 * math.erfc(-z / math.sqrt(2.0))


def two_sided_p_from_z(z):
    return math.erfc(abs(z) / math.sqrt(2.0))


def mean_var(values):
    n = len(values)
    m = sum(values) / n
    var = sum((x - m) ** 2 for x in values) / (n - 1) if n > 1 else 0.0
    return m, var


def welch_test(vals_t, vals_c):
    mt, vt = mean_var(vals_t)
    mc, vc = mean_var(vals_c)
    nt, nc = len(vals_t), len(vals_c)
    se = math.sqrt(vt / nt + vc / nc)
    diff = mt - mc
    t_stat = diff / se if se > 0 else 0.0
    # Welch-Satterthwaite df
    num = (vt / nt + vc / nc) ** 2
    den = ((vt / nt) ** 2) / (nt - 1) + ((vc / nc) ** 2) / (nc - 1)
    df = num / den if den > 0 else float(nt + nc - 2)
    # Normal approx p-value (exact to 5+ decimals at df > 10,000)
    p_val = two_sided_p_from_z(t_stat)
    ci_low = diff - 1.95996398454 * se
    ci_high = diff + 1.95996398454 * se
    return {
        "n_treat": nt,
        "n_control": nc,
        "mean_treat": mt,
        "sd_treat": math.sqrt(vt),
        "se_treat": math.sqrt(vt / nt),
        "ci95_treat": [mt - 1.95996398454 * math.sqrt(vt / nt), mt + 1.95996398454 * math.sqrt(vt / nt)],
        "mean_control": mc,
        "sd_control": math.sqrt(vc),
        "se_control": math.sqrt(vc / nc),
        "ci95_control": [mc - 1.95996398454 * math.sqrt(vc / nc), mc + 1.95996398454 * math.sqrt(vc / nc)],
        "diff": diff,
        "se_diff": se,
        "ci95_diff": [ci_low, ci_high],
        "t_stat": t_stat,
        "df": df,
        "p_value": p_val,
    }


def lift_ci_delta(mt, vt, nt, mc, vc, nc):
    """Delta-method 95% CI for relative lift (mt/mc - 1)."""
    ratio = mt / mc
    var_ratio = ratio ** 2 * ((vt / nt) / (mt ** 2) + (vc / nc) / (mc ** 2))
    se_ratio = math.sqrt(var_ratio)
    lift_pct = (ratio - 1.0) * 100.0
    se_pct = se_ratio * 100.0
    return {
        "lift_pct": lift_pct,
        "se_lift_pct": se_pct,
        "ci95_lift_pct": [lift_pct - 1.95996398454 * se_pct, lift_pct + 1.95996398454 * se_pct],
    }


def two_prop_ztest(k_t, n_t, k_c, n_c):
    pt = k_t / n_t
    pc = k_c / n_c
    p_pool = (k_t + k_c) / (n_t + n_c)
    se_pool = math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n_t + 1.0 / n_c))
    se_unpool = math.sqrt(pt * (1.0 - pt) / n_t + pc * (1.0 - pc) / n_c)
    diff = pt - pc
    z = diff / se_pool if se_pool > 0 else 0.0
    p_val = two_sided_p_from_z(z)
    return {
        "conv_treat": k_t,
        "n_treat": n_t,
        "rate_treat_pct": pt * 100.0,
        "ci95_treat_pct": [
            (pt - 1.95996398454 * math.sqrt(pt * (1 - pt) / n_t)) * 100.0,
            (pt + 1.95996398454 * math.sqrt(pt * (1 - pt) / n_t)) * 100.0,
        ],
        "conv_control": k_c,
        "n_control": n_c,
        "rate_control_pct": pc * 100.0,
        "ci95_control_pct": [
            (pc - 1.95996398454 * math.sqrt(pc * (1 - pc) / n_c)) * 100.0,
            (pc + 1.95996398454 * math.sqrt(pc * (1 - pc) / n_c)) * 100.0,
        ],
        "diff_pp": diff * 100.0,
        "ci95_diff_pp": [
            (diff - 1.95996398454 * se_unpool) * 100.0,
            (diff + 1.95996398454 * se_unpool) * 100.0,
        ],
        "rel_lift_pct": ((pt / pc) - 1.0) * 100.0,
        "z_stat": z,
        "p_value": p_val,
    }


def srm_chi2(n_t, n_c):
    total = n_t + n_c
    exp = total / 2.0
    chi2 = ((n_t - exp) ** 2) / exp + ((n_c - exp) ** 2) / exp
    # 1 df chi2 p-value == 2-sided normal tail at sqrt(chi2)
    p_val = two_sided_p_from_z(math.sqrt(chi2))
    return {"chi2": chi2, "p_value": p_val, "share_treat_pct": n_t / total * 100.0}


def main():
    # Load cost sheet and reference files
    with open(os.path.join(RAW_DIR, "cost_sheet.json"), "r", encoding="utf-8") as f:
        cost_sheet = json.load(f)
    gm_rate = float(cost_sheet["gross_margin_on_goods"])
    pack_cost = float(cost_sheet["packaging_cost_per_order"])
    night_store_cost = float(cost_sheet["night_store_cost_per_store_per_night_inr"])

    rider_cost_by_hour = {
        int(r["hour"]): float(r["rider_cost_per_order"])
        for r in load_csv(os.path.join(RAW_DIR, "cost_rider_by_hour.csv"))
    }
    stores = {r["store_id"]: r for r in load_csv(os.path.join(RAW_DIR, "stores.csv"))}
    night_enabled_stores = sorted(
        sid for sid, r in stores.items() if r["night_enabled"] == "True"
    )
    all_nights = [
        (LAUNCH_DATE + timedelta(days=i)).isoformat()
        for i in range((END_DATE - LAUNCH_DATE).days + 1)
    ]
    full_store_night_grid = [(sid, d) for sid in night_enabled_stores for d in all_nights]

    # Load cleaned datasets
    orders = load_csv(os.path.join(CLEAN_DIR, "orders_clean.csv"))
    refunds = load_csv(os.path.join(CLEAN_DIR, "refunds_clean.csv"))
    removed_dups = load_csv(os.path.join(CLEAN_DIR, "removed_duplicates.csv"))
    exp_assign = load_csv(os.path.join(CLEAN_DIR, "experiment_assignment_clean.csv"))
    exp_map = {r["customer_id"]: r["experiment_group"] for r in exp_assign}

    # Build refund lookup by parent_order_id (negative gmv stored as float)
    refund_by_parent = {}
    for r in refunds:
        pid = r["parent_order_id"]
        if pid in refund_by_parent:
            raise ValueError(f"Duplicate parent_order_id in refunds_clean.csv: {pid}")
        refund_by_parent[pid] = float(r["gmv"])  # negative

    # Re-verify Q11 directly from raw orders.csv (read-only)
    raw_utc_rows = 0
    raw_utc_by_status = Counter()
    raw_total_rows = 0
    with open(os.path.join(RAW_DIR, "orders.csv"), "r", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            raw_total_rows += 1
            if r["created_at"].endswith("Z"):
                raw_utc_rows += 1
                raw_utc_by_status[r["status"]] += 1

    # Also verify SHA-256 against audit log
    with open(os.path.join(REPORTS_DIR, "cleaning_audit_log.json"), "r", encoding="utf-8") as f:
        audit_log = json.load(f)
    hash_ok = True
    for fname, meta in audit_log["raw_file_hashes"].items():
        h = hashlib.sha256()
        with open(os.path.join(RAW_DIR, fname), "rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
        if h.hexdigest() != meta["sha256"]:
            hash_ok = False

    # Build enriched post-launch structures
    q1_delivered_all_16w = len(orders)
    sl_orders = [o for o in orders if o["is_since_launch"] == "True"]
    pre_orders = [o for o in orders if o["is_since_launch"] == "False"]
    sl_night = [o for o in sl_orders if o["is_night"] == "True"]
    sl_day = [o for o in sl_orders if o["is_night"] == "False"]

    sl_refunds = [r for r in refunds if r["is_since_launch"] == "True"]
    sl_refunds_night = [r for r in sl_refunds if r["is_night"] == "True"]
    sl_refunds_day = [r for r in sl_refunds if r["is_night"] == "False"]

    # Check store-night grid coverage
    sn_order_counts = Counter()
    for o in sl_night:
        sn_order_counts[(o["store_id"], o["order_date_ist"])] += 1
    zero_order_store_nights = [
        sn for sn in full_store_night_grid if sn_order_counts[sn] == 0
    ]
    unexpected_store_nights = [
        sn for sn in sn_order_counts.keys() if sn not in set(full_store_night_grid)
    ]
    total_fixed_night_store_cost = len(full_store_night_grid) * night_store_cost

    # Q2: Net GMV by city since launch
    city_gmv_gross = defaultdict(float)
    city_ref_neg = defaultdict(float)
    city_orders = Counter()
    for o in sl_orders:
        c = o["city"]
        city_gmv_gross[c] += float(o["gmv"])
        city_orders[c] += 1
    for r in sl_refunds:
        city_ref_neg[r["city"]] += float(r["gmv"])  # negative
    city_net_gmv_rows = []
    for c in sorted(city_gmv_gross.keys()):
        gross = city_gmv_gross[c]
        ref_abs = abs(city_ref_neg[c])
        net = gross - ref_abs
        city_net_gmv_rows.append(
            {
                "city": c,
                "orders": city_orders[c],
                "gross_gmv": gross,
                "refunded_gmv": ref_abs,
                "net_gmv": net,
            }
        )
    city_net_gmv_rows.sort(key=lambda x: -x["net_gmv"])
    for idx, row in enumerate(city_net_gmv_rows, 1):
        row["rank"] = idx

    # Helper: compute unit economics for a slice of delivered orders
    def compute_economics(order_list, fixed_night_cost=0.0):
        n = len(order_list)
        gmv = sum(float(o["gmv"]) for o in order_list)
        disc = sum(float(o["discount"]) for o in order_list)
        fee = sum(float(o["delivery_fee"]) for o in order_list)
        ref_abs = sum(abs(refund_by_parent.get(o["order_id"], 0.0)) for o in order_list)
        rider = sum(rider_cost_by_hour[int(o["order_hour_ist"])] for o in order_list)
        pack = n * pack_cost
        # Primary net revenue per literal cost_sheet.json
        net_rev_primary = gm_rate * (gmv - disc) + fee
        cm_var_primary = net_rev_primary - rider - pack
        cm_full_primary = cm_var_primary - fixed_night_cost
        # Sensitivity: refund-adjusted net revenue (net of refunded GMV)
        net_rev_refadj = gm_rate * (gmv - ref_abs - disc) + fee
        cm_var_refadj = net_rev_refadj - rider - pack
        cm_full_refadj = cm_var_refadj - fixed_night_cost
        # On-time
        on_time_le = sum(1 for o in order_list if float(o["delivered_minutes"]) <= int(o["promised_minutes"]))
        on_time_lt = sum(1 for o in order_list if float(o["delivered_minutes"]) < int(o["promised_minutes"]))
        avg_deliv = sum(float(o["delivered_minutes"]) for o in order_list) / n if n else 0.0
        avg_prom = sum(int(o["promised_minutes"]) for o in order_list) / n if n else 0.0
        # Refund count
        ref_cnt = sum(1 for o in order_list if o["order_id"] in refund_by_parent)
        # Delivery fee zero count
        free_deliv_cnt = sum(1 for o in order_list if float(o["delivery_fee"]) == 0.0)
        return {
            "orders": n,
            "gross_gmv": gmv,
            "refunded_gmv": ref_abs,
            "net_gmv": gmv - ref_abs,
            "discount": disc,
            "delivery_fee": fee,
            "rider_cost": rider,
            "packaging_cost": pack,
            "night_store_cost": fixed_night_cost,
            "net_revenue_primary": net_rev_primary,
            "cm_variable_primary": cm_var_primary,
            "cm_total_primary": cm_full_primary,
            "cm_per_order_primary": cm_full_primary / n if n else 0.0,
            "cm_var_per_order_primary": cm_var_primary / n if n else 0.0,
            "net_revenue_refadj": net_rev_refadj,
            "cm_variable_refadj": cm_var_refadj,
            "cm_total_refadj": cm_full_refadj,
            "cm_per_order_refadj": cm_full_refadj / n if n else 0.0,
            "cm_var_per_order_refadj": cm_var_refadj / n if n else 0.0,
            "aov_gross": gmv / n if n else 0.0,
            "aov_net": (gmv - ref_abs) / n if n else 0.0,
            "disc_per_order": disc / n if n else 0.0,
            "fee_per_order": fee / n if n else 0.0,
            "rider_per_order": rider / n if n else 0.0,
            "pack_per_order": pack_cost,
            "store_cost_per_order": fixed_night_cost / n if n else 0.0,
            "net_rev_per_order_primary": net_rev_primary / n if n else 0.0,
            "net_rev_per_order_refadj": net_rev_refadj / n if n else 0.0,
            "on_time_count_le": on_time_le,
            "on_time_pct_le": on_time_le / n * 100.0 if n else 0.0,
            "on_time_count_lt": on_time_lt,
            "on_time_pct_lt": on_time_lt / n * 100.0 if n else 0.0,
            "avg_delivered_minutes": avg_deliv,
            "avg_promised_minutes": avg_prom,
            "refund_order_count": ref_cnt,
            "refund_rate_gmv_pct": ref_abs / gmv * 100.0 if gmv else 0.0,
            "refund_rate_orders_pct": ref_cnt / n * 100.0 if n else 0.0,
            "free_delivery_order_count": free_deliv_cnt,
            "free_delivery_share_pct": free_deliv_cnt / n * 100.0 if n else 0.0,
        }

    # Q3, Q4, Q5, Q6, Q9
    night_econ = compute_economics(sl_night, fixed_night_cost=total_fixed_night_store_cost)
    day_econ = compute_economics(sl_day, fixed_night_cost=0.0)
    all_sl_econ = compute_economics(sl_orders, fixed_night_cost=total_fixed_night_store_cost)

    # Also cross-check per-store-night spread == total fixed cost / n
    spread_check_sum = sum(
        night_store_cost / sn_order_counts[(o["store_id"], o["order_date_ist"])]
        for o in sl_night
    )
    spread_diff = abs(spread_check_sum - total_fixed_night_store_cost)

    # Q7: City-level night contribution margin
    city_night_rows = []
    for c in sorted({stores[sid]["city"] for sid in night_enabled_stores}):
        c_stores = [sid for sid in night_enabled_stores if stores[sid]["city"] == c]
        c_fixed = len(c_stores) * len(all_nights) * night_store_cost
        c_orders = [o for o in sl_night if o["city"] == c]
        econ = compute_economics(c_orders, fixed_night_cost=c_fixed)
        econ["city"] = c
        econ["night_enabled_stores"] = len(c_stores)
        econ["store_nights"] = len(c_stores) * len(all_nights)
        city_night_rows.append(econ)
    city_night_rows.sort(key=lambda x: x["cm_per_order_primary"])  # most negative first

    # Also city-level day economics for context
    city_day_rows = []
    for c in sorted({stores[sid]["city"] for sid in stores}):
        c_orders = [o for o in sl_day if o["city"] == c]
        econ = compute_economics(c_orders, fixed_night_cost=0.0)
        econ["city"] = c
        city_day_rows.append(econ)

    # Q8: Night repeat rate
    night_orders_per_cust = Counter(o["customer_id"] for o in sl_night)
    cust_1plus = len(night_orders_per_cust)
    cust_2plus = sum(1 for _, cnt in night_orders_per_cust.items() if cnt >= 2)
    cust_3plus = sum(1 for _, cnt in night_orders_per_cust.items() if cnt >= 3)
    repeat_rate_pct = cust_2plus / cust_1plus * 100.0
    freq_dist_night = Counter(night_orders_per_cust.values())

    # Q10: Duplicate rows removed breakdown
    dup_total = len(removed_dups)
    dup_by_reason = dict(sorted(Counter(r["duplicate_reason"] for r in removed_dups).items()))
    dup_by_status = dict(sorted(Counter(r["status"] for r in removed_dups).items()))
    dup_by_test = dict(sorted(Counter(r["is_test"] for r in removed_dups).items()))
    dup_non_test = sum(1 for r in removed_dups if r["is_test"] == "False")

    # Q12: Experiment analysis (free_delivery vs control across ALL 42,000 assigned users)
    treat_users = [r["customer_id"] for r in exp_assign if r["experiment_group"] == "free_delivery"]
    ctrl_users = [r["customer_id"] for r in exp_assign if r["experiment_group"] == "control"]
    srm = srm_chi2(len(treat_users), len(ctrl_users))

    # Per-user night orders, variable CM, refadj CM, day orders, pre-launch orders
    user_night_orders = Counter()
    user_night_gmv = defaultdict(float)
    user_night_cm_var_prim = defaultdict(float)
    user_night_cm_var_refadj = defaultdict(float)
    user_day_orders = Counter()
    user_pre_orders = Counter()

    for o in sl_night:
        cid = o["customer_id"]
        gmv = float(o["gmv"])
        disc = float(o["discount"])
        fee = float(o["delivery_fee"])
        ref_abs = abs(refund_by_parent.get(o["order_id"], 0.0))
        rider = rider_cost_by_hour[int(o["order_hour_ist"])]
        user_night_orders[cid] += 1
        user_night_gmv[cid] += gmv
        user_night_cm_var_prim[cid] += (gm_rate * (gmv - disc) + fee - rider - pack_cost)
        user_night_cm_var_refadj[cid] += (gm_rate * (gmv - ref_abs - disc) + fee - rider - pack_cost)

    for o in sl_day:
        user_day_orders[o["customer_id"]] += 1
    for o in pre_orders:
        user_pre_orders[o["customer_id"]] += 1

    # Night orders per assigned user
    t_n_vals = [user_night_orders[cid] for cid in treat_users]
    c_n_vals = [user_night_orders[cid] for cid in ctrl_users]
    exp_orders_test = welch_test(t_n_vals, c_n_vals)
    mt, vt = mean_var(t_n_vals)
    mc, vc = mean_var(c_n_vals)
    exp_orders_lift = lift_ci_delta(mt, vt, len(treat_users), mc, vc, len(ctrl_users))

    # Night conversion rate (>=1 delivered night order)
    t_conv = sum(1 for cid in treat_users if user_night_orders[cid] >= 1)
    c_conv = sum(1 for cid in ctrl_users if user_night_orders[cid] >= 1)
    exp_conv_test = two_prop_ztest(t_conv, len(treat_users), c_conv, len(ctrl_users))

    # Night variable CM per assigned user (primary & refund-adjusted)
    t_cm_prim = [user_night_cm_var_prim[cid] for cid in treat_users]
    c_cm_prim = [user_night_cm_var_prim[cid] for cid in ctrl_users]
    exp_cm_user_prim = welch_test(t_cm_prim, c_cm_prim)

    t_cm_refadj = [user_night_cm_var_refadj[cid] for cid in treat_users]
    c_cm_refadj = [user_night_cm_var_refadj[cid] for cid in ctrl_users]
    exp_cm_user_refadj = welch_test(t_cm_refadj, c_cm_refadj)

    # Order-level economics by experiment group (night)
    sl_night_t = [o for o in sl_night if exp_map[o["customer_id"]] == "free_delivery"]
    sl_night_c = [o for o in sl_night if exp_map[o["customer_id"]] == "control"]
    # Allocate fixed night store cost proportionally to orders for fully-loaded reference
    total_night_n = len(sl_night)
    fixed_t = total_fixed_night_store_cost * (len(sl_night_t) / total_night_n)
    fixed_c = total_fixed_night_store_cost * (len(sl_night_c) / total_night_n)
    exp_econ_t = compute_economics(sl_night_t, fixed_night_cost=fixed_t)
    exp_econ_c = compute_economics(sl_night_c, fixed_night_cost=fixed_c)

    # Order-level AOV Welch test (night)
    t_aov_vals = [float(o["gmv"]) for o in sl_night_t]
    c_aov_vals = [float(o["gmv"]) for o in sl_night_c]
    exp_aov_test = welch_test(t_aov_vals, c_aov_vals)

    # Spillover & pre-launch balance checks
    t_day_vals = [user_day_orders[cid] for cid in treat_users]
    c_day_vals = [user_day_orders[cid] for cid in ctrl_users]
    exp_day_check = welch_test(t_day_vals, c_day_vals)

    t_pre_vals = [user_pre_orders[cid] for cid in treat_users]
    c_pre_vals = [user_pre_orders[cid] for cid in ctrl_users]
    exp_pre_check = welch_test(t_pre_vals, c_pre_vals)

    # Reconciliation & validation checks
    validations = []

    def check(name, passed, detail):
        validations.append({"check": name, "status": "PASS" if passed else "FAIL", "detail": detail})
        print(f"[{'PASS' if passed else 'FAIL'}] {name}: {detail}")

    check("Raw original files SHA-256 unchanged", hash_ok, "All 9 original files match pre-cleaning hashes")
    check("Pre-launch + post-launch = total delivered orders", len(pre_orders) + len(sl_orders) == len(orders), f"{len(pre_orders):,} + {len(sl_orders):,} = {len(orders):,}")
    check("Night + Day = total post-launch delivered orders", len(sl_night) + len(sl_day) == len(sl_orders), f"{len(sl_night):,} + {len(sl_day):,} = {len(sl_orders):,}")
    check("Sum of city Net GMV = total Net GMV since launch", abs(sum(r["net_gmv"] for r in city_net_gmv_rows) - all_sl_econ["net_gmv"]) < 0.01, f"city_sum={sum(r['net_gmv'] for r in city_net_gmv_rows):,.2f}, total={all_sl_econ['net_gmv']:,.2f}")
    check("Night store-night grid complete (16 x 56 = 896)", len(full_store_night_grid) == 896 and len(unexpected_store_nights) == 0, f"grid={len(full_store_night_grid)}, zero_order_store_nights={len(zero_order_store_nights)}, unexpected={len(unexpected_store_nights)}")
    check("Per-store-night cost spread = total fixed night store cost", spread_diff < 0.01, f"spread_sum={spread_check_sum:,.2f}, expected={total_fixed_night_store_cost:,.2f}, diff={spread_diff:.6f}")
    check("Sum of city night orders & CM = overall night orders & CM", sum(r["orders"] for r in city_night_rows) == night_econ["orders"] and abs(sum(r["cm_total_primary"] for r in city_night_rows) - night_econ["cm_total_primary"]) < 0.01, f"orders={sum(r['orders'] for r in city_night_rows):,}, cm_sum={sum(r['cm_total_primary'] for r in city_night_rows):,.2f}")
    check("Experiment group orders sum to total night orders since launch", len(sl_night_t) + len(sl_night_c) == len(sl_night), f"{len(sl_night_t):,} + {len(sl_night_c):,} = {len(sl_night):,}")
    check("Experiment assigned users sum to 42,000", len(treat_users) + len(ctrl_users) == 42000, f"{len(treat_users):,} + {len(ctrl_users):,} = 42,000")
    check("No Sample Ratio Mismatch (p > 0.05)", srm["p_value"] > 0.05, f"share_treat={srm['share_treat_pct']:.3f}%, chi2={srm['chi2']:.4f}, p={srm['p_value']:.4f}")
    check("Refunds since launch match orders_clean refund link sum", abs(abs(sum(float(r["gmv"]) for r in sl_refunds)) - all_sl_econ["refunded_gmv"]) < 0.01, f"refund_table={abs(sum(float(r['gmv']) for r in sl_refunds)):,.2f}, joined={all_sl_econ['refunded_gmv']:,.2f}")
    check("Raw UTC count matches cleaning audit log", raw_utc_rows == audit_log["counts"]["utc_rows_converted_raw"], f"raw_scan={raw_utc_rows:,}, audit_log={audit_log['counts']['utc_rows_converted_raw']:,}")

    # Night share
    night_share_pct = len(sl_night) / len(sl_orders) * 100.0
    day_share_pct = len(sl_day) / len(sl_orders) * 100.0

    # Assemble structured results JSON
    results = {
        "definitions": {
            "night_window": "00:00–03:59 IST (hours 0,1,2,3)",
            "launch_timestamp_ist": "2026-09-28 00:00:00 IST",
            "date_span_post_launch": "2026-09-28 to 2026-11-22 (56 nights / 8 weeks)",
            "night_enabled_stores": len(night_enabled_stores),
            "total_store_nights": len(full_store_night_grid),
            "zero_order_store_nights": len(zero_order_store_nights),
            "cost_sheet": cost_sheet,
            "rider_cost_by_hour": rider_cost_by_hour,
        },
        "q1_delivered_orders_all_16_weeks": {
            "delivered_orders": q1_delivered_all_16w,
            "pre_launch_orders": len(pre_orders),
            "post_launch_orders": len(sl_orders),
        },
        "q2_net_gmv_by_city_since_launch": city_net_gmv_rows,
        "q3_night_order_share_since_launch": {
            "night_orders": len(sl_night),
            "day_orders": len(sl_day),
            "total_orders": len(sl_orders),
            "night_share_pct": night_share_pct,
            "day_share_pct": day_share_pct,
        },
        "q4_aov_since_launch": {
            "night_aov_gross": night_econ["aov_gross"],
            "day_aov_gross": day_econ["aov_gross"],
            "night_aov_net": night_econ["aov_net"],
            "day_aov_net": day_econ["aov_net"],
        },
        "q5_on_time_pct_since_launch": {
            "night": {
                "on_time_le": night_econ["on_time_count_le"],
                "total": night_econ["orders"],
                "pct_le": night_econ["on_time_pct_le"],
                "pct_lt_strict": night_econ["on_time_pct_lt"],
                "avg_delivered_min": night_econ["avg_delivered_minutes"],
                "avg_promised_min": night_econ["avg_promised_minutes"],
            },
            "day": {
                "on_time_le": day_econ["on_time_count_le"],
                "total": day_econ["orders"],
                "pct_le": day_econ["on_time_pct_le"],
                "pct_lt_strict": day_econ["on_time_pct_lt"],
                "avg_delivered_min": day_econ["avg_delivered_minutes"],
                "avg_promised_min": day_econ["avg_promised_minutes"],
            },
        },
        "q6_contribution_margin_since_launch": {
            "night": night_econ,
            "day": day_econ,
            "overall": all_sl_econ,
        },
        "q7_night_cm_by_city_since_launch": city_night_rows,
        "day_econ_by_city_context": city_day_rows,
        "q8_night_repeat_rate_since_launch": {
            "customers_1plus_night_orders": cust_1plus,
            "customers_2plus_night_orders": cust_2plus,
            "customers_3plus_night_orders": cust_3plus,
            "repeat_rate_pct": repeat_rate_pct,
            "distribution_top": dict(sorted(freq_dist_night.items())[:10]),
            "max_orders_single_customer": max(freq_dist_night.keys()),
        },
        "q9_refund_rate_since_launch": {
            "night_refunded_gmv": night_econ["refunded_gmv"],
            "night_gross_gmv": night_econ["gross_gmv"],
            "night_refund_rate_gmv_pct": night_econ["refund_rate_gmv_pct"],
            "night_refund_order_count": night_econ["refund_order_count"],
            "night_refund_rate_orders_pct": night_econ["refund_rate_orders_pct"],
            "day_refunded_gmv": day_econ["refunded_gmv"],
            "day_gross_gmv": day_econ["gross_gmv"],
            "day_refund_rate_gmv_pct": day_econ["refund_rate_gmv_pct"],
            "day_refund_order_count": day_econ["refund_order_count"],
            "day_refund_rate_orders_pct": day_econ["refund_rate_orders_pct"],
        },
        "q10_duplicate_rows_removed": {
            "total_removed": dup_total,
            "non_test_removed": dup_non_test,
            "by_reason": dup_by_reason,
            "by_status": dup_by_status,
            "by_is_test": dup_by_test,
        },
        "q11_raw_utc_rows": {
            "raw_total_rows": raw_total_rows,
            "raw_utc_rows": raw_utc_rows,
            "raw_utc_share_pct": raw_utc_rows / raw_total_rows * 100.0,
            "by_status": dict(sorted(raw_utc_by_status.items())),
        },
        "q12_experiment": {
            "srm_check": srm,
            "night_orders_per_assigned_user": exp_orders_test,
            "night_orders_lift": exp_orders_lift,
            "night_conversion": exp_conv_test,
            "night_variable_cm_per_assigned_user_primary": exp_cm_user_prim,
            "night_variable_cm_per_assigned_user_refadj": exp_cm_user_refadj,
            "night_order_level_free_delivery": exp_econ_t,
            "night_order_level_control": exp_econ_c,
            "night_aov_test": exp_aov_test,
            "day_orders_per_assigned_user_check": exp_day_check,
            "pre_launch_orders_per_assigned_user_check": exp_pre_check,
        },
        "validations": validations,
    }

    with open(os.path.join(REPORTS_DIR, "business_analysis_results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    # Write reports/business_answers.csv
    city_rank_str = " > ".join(
        f"#{r['rank']} {r['city']} (INR {r['net_gmv']:,.2f})" for r in city_net_gmv_rows
    )
    worst_city = city_night_rows[0]
    answers_rows = [
        {
            "question_no": 1,
            "question": "Delivered orders after cleaning (all 16 weeks)",
            "primary_answer": f"{q1_delivered_all_16w:,}",
            "secondary_detail": f"Pre-launch: {len(pre_orders):,}; Since launch: {len(sl_orders):,}",
            "formula_and_denominator": "COUNT(*) FROM orders_clean.csv (deduplicated, non-test, DELIVERED)",
        },
        {
            "question_no": 2,
            "question": "Net GMV (GMV minus refunds) by city since launch, ranked",
            "primary_answer": city_rank_str,
            "secondary_detail": f"Total Net GMV since launch: INR {all_sl_econ['net_gmv']:,.2f}",
            "formula_and_denominator": "SUM(orders_clean.gmv) + SUM(refunds_clean.gmv) by city where is_since_launch=True",
        },
        {
            "question_no": 3,
            "question": "Share of orders since launch that are night orders (%)",
            "primary_answer": f"{night_share_pct:.2f}%",
            "secondary_detail": f"{len(sl_night):,} night / {len(sl_orders):,} total ({day_share_pct:.2f}% day)",
            "formula_and_denominator": "night_delivered_orders_since_launch / total_delivered_orders_since_launch * 100",
        },
        {
            "question_no": 4,
            "question": "Average order value (GMV) of night and day orders since launch",
            "primary_answer": f"Night: INR {night_econ['aov_gross']:.2f} | Day: INR {day_econ['aov_gross']:.2f}",
            "secondary_detail": f"Net AOV (after refunds) — Night: INR {night_econ['aov_net']:.2f} | Day: INR {day_econ['aov_net']:.2f}",
            "formula_and_denominator": "SUM(gross gmv) / COUNT(delivered orders) since launch (per segment)",
        },
        {
            "question_no": 5,
            "question": "On-time % (delivered within promised minutes) night vs day since launch",
            "primary_answer": f"Night: {night_econ['on_time_pct_le']:.2f}% | Day: {day_econ['on_time_pct_le']:.2f}%",
            "secondary_detail": f"Night {night_econ['on_time_count_le']:,}/{night_econ['orders']:,} (avg {night_econ['avg_delivered_minutes']:.2f}m); Day {day_econ['on_time_count_le']:,}/{day_econ['orders']:,} (avg {day_econ['avg_delivered_minutes']:.2f}m)",
            "formula_and_denominator": "COUNT(delivered_minutes <= promised_minutes) / COUNT(delivered orders) * 100",
        },
        {
            "question_no": 6,
            "question": "Contribution margin per order night vs day since launch",
            "primary_answer": f"Night: INR {night_econ['cm_per_order_primary']:.2f} | Day: INR {day_econ['cm_per_order_primary']:.2f}",
            "secondary_detail": f"Refund-adjusted sensitivity — Night: INR {night_econ['cm_per_order_refadj']:.2f} | Day: INR {day_econ['cm_per_order_refadj']:.2f}; Variable Night CM (excl. store cost): INR {night_econ['cm_var_per_order_primary']:.2f}",
            "formula_and_denominator": "[0.22*(GMV - discount) + delivery_fee - rider_cost - 7 - night_store_cost] / delivered_orders (896 store-nights x INR 2,300)",
        },
        {
            "question_no": 7,
            "question": "City with most negative contribution margin per night order",
            "primary_answer": f"{worst_city['city']} (INR {worst_city['cm_per_order_primary']:.2f}/order)",
            "secondary_detail": f"Refund-adjusted sensitivity: {sorted(city_night_rows, key=lambda x: x['cm_per_order_refadj'])[0]['city']} (INR {sorted(city_night_rows, key=lambda x: x['cm_per_order_refadj'])[0]['cm_per_order_refadj']:.2f}/order)",
            "formula_and_denominator": "City night CM (incl. 4 stores x 56 nights x INR 2,300 = INR 515,200/city) / city night delivered orders",
        },
        {
            "question_no": 8,
            "question": "Night repeat rate (% with 2+ night orders among 1+ night customers)",
            "primary_answer": f"{repeat_rate_pct:.2f}%",
            "secondary_detail": f"{cust_2plus:,} / {cust_1plus:,} customers placed >=2 night orders since launch",
            "formula_and_denominator": "COUNT(DISTINCT customer_id with >=2 night orders) / COUNT(DISTINCT customer_id with >=1 night order) * 100",
        },
        {
            "question_no": 9,
            "question": "Refund rate (refunded GMV as % of GMV) night vs day since launch",
            "primary_answer": f"Night: {night_econ['refund_rate_gmv_pct']:.2f}% | Day: {day_econ['refund_rate_gmv_pct']:.2f}%",
            "secondary_detail": f"Order-count refund rate — Night: {night_econ['refund_rate_orders_pct']:.2f}% ({night_econ['refund_order_count']:,}); Day: {day_econ['refund_rate_orders_pct']:.2f}% ({day_econ['refund_order_count']:,})",
            "formula_and_denominator": "SUM(ABS(refunds_clean.gmv)) / SUM(orders_clean.gmv) * 100 using parent order's IST night/day & launch flags",
        },
        {
            "question_no": 10,
            "question": "Duplicate order rows removed during cleaning",
            "primary_answer": f"{dup_total:,}",
            "secondary_detail": f"Non-test: {dup_non_test:,}, Test: {dup_by_test.get('True', 0):,}; Exact: {dup_by_reason['exact_identical']:,}, City-only: {dup_by_reason['city_spelling']:,}, TZ-only: {dup_by_reason['source_tz_diff']:,}, Both: {dup_by_reason['city_spelling+source_tz_diff']:,}",
            "formula_and_denominator": "COUNT(*) FROM data_clean/removed_duplicates.csv (strict order_id dedup after city & IST normalization)",
        },
        {
            "question_no": 11,
            "question": "Raw rows with timestamps stamped in UTC",
            "primary_answer": f"{raw_utc_rows:,}",
            "secondary_detail": f"{raw_utc_rows / raw_total_rows * 100:.2f}% of {raw_total_rows:,} raw rows (all legacy_pos, trailing 'Z')",
            "formula_and_denominator": "COUNT(*) FROM raw orders.csv WHERE created_at LIKE '%Z' (100% identical to source_system='legacy_pos')",
        },
        {
            "question_no": 12,
            "question": "Experiment: night orders per assigned user (free_delivery vs control) & % lift",
            "primary_answer": f"free_delivery: {exp_orders_test['mean_treat']:.4f} | control: {exp_orders_test['mean_control']:.4f} | Lift: {exp_orders_lift['lift_pct']:+.2f}%",
            "secondary_detail": f"95% CI lift: [{exp_orders_lift['ci95_lift_pct'][0]:+.2f}%, {exp_orders_lift['ci95_lift_pct'][1]:+.2f}%]; p={exp_orders_test['p_value']:.3e}; Conv: {exp_conv_test['rate_treat_pct']:.2f}% vs {exp_conv_test['rate_control_pct']:.2f}%",
            "formula_and_denominator": "SUM(night delivered orders since launch) / COUNT(assigned users) — free_delivery n=21,098, control n=20,902",
        },
    ]

    with open(os.path.join(REPORTS_DIR, "business_answers.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(answers_rows[0].keys()))
        w.writeheader()
        w.writerows(answers_rows)

    failed = [v for v in validations if v["status"] == "FAIL"]
    print(f"\nVALIDATIONS: {len(validations) - len(failed)}/{len(validations)} PASSED, {len(failed)} FAILED")
    if failed:
        sys.exit(1)

    print("\n=== ALL 12 ANSWERS SUMMARY ===")
    for a in answers_rows:
        print(f"Q{a['question_no']:>2}: {a['primary_answer']}  [{a['secondary_detail']}]")


if __name__ == "__main__":
    main()
