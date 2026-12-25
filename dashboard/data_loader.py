"""
Cloud-ready data loading, formatting, and calculation helpers for Zippto Night Owl.

Uses ONLY relative repository paths (reference/, dashboard/data/, data_clean/, reports/)
so the dashboard runs identically locally and on Streamlit Community Cloud.
"""

import json
import math
import os
from datetime import date, timedelta

import numpy as np
import pandas as pd

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DASH_DATA_DIR = os.path.join(PROJECT_DIR, "dashboard", "data")
CLEAN_DIR = os.path.join(PROJECT_DIR, "data_clean")
REPORTS_DIR = os.path.join(PROJECT_DIR, "reports")
REF_DIR = os.path.join(PROJECT_DIR, "reference")

LAUNCH_DATE = date(2026, 9, 28)
MIN_DATE = date(2026, 8, 3)
MAX_DATE = date(2026, 11, 22)
ALL_CITIES = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
ALL_GROUPS = ["free_delivery", "control"]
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


def format_inr(value, decimals=2, show_plus=False):
    """Indian Rupee grouping (e.g. ₹9,51,21,024.41 or -₹21.52)."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "—"
    neg = value < 0
    s = f"{abs(value):.{decimals}f}"
    int_part, dec_suffix = (s.split(".")[0], "." + s.split(".")[1]) if "." in s else (s, "")
    if len(int_part) > 3:
        last3 = int_part[-3:]
        rest = int_part[:-3]
        pairs = []
        while len(rest) > 2:
            pairs.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            pairs.insert(0, rest)
        grouped = ",".join(pairs) + "," + last3
    else:
        grouped = int_part
    sign = "-" if neg else ("+" if show_plus and value > 0 else "")
    return f"{sign}₹{grouped}{dec_suffix}"


def format_inr_compact(value, show_plus=False):
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "—"
    neg = value < 0
    a = abs(value)
    sign = "-" if neg else ("+" if show_plus and value > 0 else "")
    if a >= 1e7:
        return f"{sign}₹{a / 1e7:.2f} Cr"
    if a >= 1e5:
        return f"{sign}₹{a / 1e5:.2f} L"
    if a >= 1e3:
        return f"{sign}₹{a:,.0f}"
    return f"{sign}₹{a:,.2f}"


def _read_table(base_name):
    """Prefer compact Parquet inside dashboard/data/, fall back to data_clean/*.csv."""
    pq_path = os.path.join(DASH_DATA_DIR, base_name + ".parquet")
    if os.path.exists(pq_path):
        return pd.read_parquet(pq_path)
    return pd.read_csv(os.path.join(CLEAN_DIR, base_name + ".csv"), low_memory=False)


def _to_bool(series):
    if series.dtype == bool:
        return series
    return series.astype(str).str.lower() == "true"


def load_reference_data():
    with open(os.path.join(REF_DIR, "cost_sheet.json"), "r", encoding="utf-8") as f:
        cost_sheet = json.load(f)
    with open(os.path.join(REPORTS_DIR, "business_analysis_results.json"), "r", encoding="utf-8") as f:
        analysis_results = json.load(f)
    ext_path = os.path.join(REPORTS_DIR, "extended_analysis_results.json")
    ext_results = json.load(open(ext_path, encoding="utf-8")) if os.path.exists(ext_path) else {}
    bonus_path = os.path.join(REPORTS_DIR, "bonus_analysis_results.json")
    bonus_results = json.load(open(bonus_path, encoding="utf-8")) if os.path.exists(bonus_path) else {}
    answers_df = pd.read_csv(os.path.join(REPORTS_DIR, "business_answers.csv"))
    stores_df = pd.read_csv(os.path.join(REF_DIR, "stores.csv"))
    stores_df["night_enabled"] = _to_bool(stores_df["night_enabled"])
    rider_cost_df = pd.read_csv(os.path.join(REF_DIR, "cost_rider_by_hour.csv"))
    return cost_sheet, analysis_results, ext_results, bonus_results, answers_df, stores_df, rider_cost_df


def load_clean_datasets():
    cost_sheet, analysis_results, ext_results, bonus_results, answers_df, stores_df, rider_cost_df = load_reference_data()
    rider_map = dict(zip(rider_cost_df["hour"].astype(int), rider_cost_df["rider_cost_per_order"].astype(float)))
    gm_rate = float(cost_sheet["gross_margin_on_goods"])
    pack_cost = float(cost_sheet["packaging_cost_per_order"])

    orders = _read_table("orders_clean").copy()
    orders["promo_code"] = orders["promo_code"].fillna("").astype(str)
    orders["is_night"] = _to_bool(orders["is_night"])
    orders["is_since_launch"] = _to_bool(orders["is_since_launch"])
    orders["is_test_bool"] = _to_bool(orders["is_test"])
    orders["order_date"] = pd.to_datetime(orders["order_date_ist"]).dt.date
    orders["order_hour_ist"] = orders["order_hour_ist"].astype(int)
    orders["hour_band"] = orders["order_hour_ist"].map(assign_hour_band)
    orders["week_num"] = ((pd.to_datetime(orders["order_date_ist"]) - pd.Timestamp("2026-08-03")).dt.days // 7) + 1
    orders["week_start"] = orders["order_date"].apply(lambda d: d - timedelta(days=d.weekday()))
    orders["week_label"] = orders.apply(lambda r: f"W{r['week_num']:02d} ({r['week_start'].strftime('%d %b')})", axis=1)
    orders["gmv"] = orders["gmv"].astype(float)
    orders["discount"] = orders["discount"].astype(float)
    orders["delivery_fee"] = orders["delivery_fee"].astype(float)
    orders["promised_minutes"] = orders["promised_minutes"].astype(int)
    orders["delivered_minutes"] = orders["delivered_minutes"].astype(float)
    orders["is_on_time"] = orders["delivered_minutes"] <= orders["promised_minutes"]
    orders["rider_cost"] = orders["order_hour_ist"].map(rider_map).astype(float)
    orders["packaging_cost"] = pack_cost
    orders["net_revenue_primary"] = gm_rate * (orders["gmv"] - orders["discount"]) + orders["delivery_fee"]
    orders["cm_variable_primary"] = orders["net_revenue_primary"] - orders["rider_cost"] - orders["packaging_cost"]

    refunds = _read_table("refunds_clean").copy()
    refunds["is_night"] = _to_bool(refunds["is_night"])
    refunds["is_since_launch"] = _to_bool(refunds["is_since_launch"])
    refunds["is_full_refund"] = _to_bool(refunds["is_full_refund"])
    refunds["order_date"] = pd.to_datetime(refunds["order_date_ist"]).dt.date
    refunds["order_hour_ist"] = refunds["order_hour_ist"].astype(int)
    refunds["hour_band"] = refunds["order_hour_ist"].map(assign_hour_band)
    refunds["week_num"] = ((pd.to_datetime(refunds["order_date_ist"]) - pd.Timestamp("2026-08-03")).dt.days // 7) + 1
    refunds["week_start"] = refunds["order_date"].apply(lambda d: d - timedelta(days=d.weekday()))
    refunds["gmv"] = refunds["gmv"].astype(float)
    refunds["refund_abs"] = refunds["gmv"].abs()
    refunds["parent_gmv"] = refunds["parent_gmv"].astype(float)
    refunds["refund_ratio"] = refunds["refund_ratio"].astype(float)

    exp_df = _read_table("experiment_assignment_clean").copy()
    exp_df["customer_id"] = exp_df["customer_id"].astype(str)
    exp_df["experiment_group"] = exp_df["experiment_group"].astype(str)

    ref_lookup = refunds[["parent_order_id", "refund_abs", "is_full_refund"]].copy()
    orders = orders.merge(ref_lookup, left_on="order_id", right_on="parent_order_id", how="left")
    orders["refund_abs"] = orders["refund_abs"].fillna(0.0)
    orders["has_refund"] = orders["parent_order_id"].notna()
    orders["is_full_refund"] = orders["is_full_refund"].fillna(False).astype(bool)
    orders.drop(columns=["parent_order_id"], inplace=True)
    orders["net_gmv"] = orders["gmv"] - orders["refund_abs"]
    orders["net_revenue_refadj"] = gm_rate * (orders["gmv"] - orders["refund_abs"] - orders["discount"]) + orders["delivery_fee"]
    orders["cm_variable_refadj"] = orders["net_revenue_refadj"] - orders["rider_cost"] - orders["packaging_cost"]

    orders = orders.merge(exp_df[["customer_id", "experiment_group"]], on="customer_id", how="left")
    orders = orders.merge(stores_df[["store_id", "night_enabled"]], on="store_id", how="left")
    refunds = refunds.merge(exp_df[["customer_id", "experiment_group"]], on="customer_id", how="left")

    return {
        "orders": orders,
        "refunds": refunds,
        "exp_df": exp_df,
        "stores_df": stores_df,
        "rider_cost_df": rider_cost_df,
        "cost_sheet": cost_sheet,
        "analysis_results": analysis_results,
        "ext_results": ext_results,
        "bonus_results": bonus_results,
        "answers_df": answers_df,
    }


def compute_fixed_night_cost(stores_df, cost_sheet, cities, start_date, end_date, selected_weeks=None):
    """Fixed night store cost across all night-enabled stores for active nights >= LAUNCH_DATE."""
    eff_start = max(start_date, LAUNCH_DATE)
    if eff_start > end_date:
        return 0.0, 0, 0
    num_days = 0
    for i in range((end_date - eff_start).days + 1):
        d = eff_start + timedelta(days=i)
        w = ((d - MIN_DATE).days // 7) + 1
        if selected_weeks is None or w in selected_weeks:
            num_days += 1
    ne_stores = stores_df[(stores_df["night_enabled"]) & (stores_df["city"].isin(cities))]
    store_count = len(ne_stores)
    store_nights = store_count * num_days
    fixed_cost = store_nights * float(cost_sheet["night_store_cost_per_store_per_night_inr"])
    return fixed_cost, store_nights, store_count


def filter_data(orders, refunds, cities, start_date, end_date, hour_bands=None, week_nums=None, exp_groups=None):
    o = orders[
        (orders["city"].isin(cities))
        & (orders["order_date"] >= start_date)
        & (orders["order_date"] <= end_date)
    ]
    r = refunds[
        (refunds["city"].isin(cities))
        & (refunds["order_date"] >= start_date)
        & (refunds["order_date"] <= end_date)
    ]
    if hour_bands is not None:
        o = o[o["hour_band"].isin(hour_bands)]
        r = r[r["hour_band"].isin(hour_bands)]
    if week_nums is not None:
        o = o[o["week_num"].isin(week_nums)]
        r = r[r["week_num"].isin(week_nums)]
    if exp_groups is not None:
        o = o[o["experiment_group"].isin(exp_groups)]
        r = r[r["experiment_group"].isin(exp_groups)]
    return o, r


def summarize_segment(df, fixed_cost=0.0):
    n = len(df)
    if n == 0:
        return {
            "orders": 0, "gross_gmv": 0.0, "refunded_gmv": 0.0, "net_gmv": 0.0,
            "discount": 0.0, "delivery_fee": 0.0, "rider_cost": 0.0, "packaging_cost": 0.0,
            "night_store_cost": fixed_cost, "net_revenue_primary": 0.0,
            "cm_variable_primary": 0.0, "cm_total_primary": -fixed_cost,
            "cm_per_order_primary": 0.0, "cm_var_per_order_primary": 0.0,
            "cm_total_refadj": -fixed_cost, "cm_per_order_refadj": 0.0,
            "aov_gross": 0.0, "aov_net": 0.0, "disc_per_order": 0.0, "fee_per_order": 0.0,
            "rider_per_order": 0.0, "pack_per_order": 0.0, "store_cost_per_order": 0.0,
            "on_time_count": 0, "on_time_pct": 0.0, "avg_delivered_min": 0.0,
            "avg_promised_min": 0.0, "refund_orders": 0, "refund_rate_gmv_pct": 0.0,
            "refund_rate_orders_pct": 0.0, "unique_customers": 0, "repeat_customers": 0,
            "repeat_rate_pct": 0.0,
        }
    gross = float(df["gmv"].sum())
    ref = float(df["refund_abs"].sum())
    disc = float(df["discount"].sum())
    fee = float(df["delivery_fee"].sum())
    rider = float(df["rider_cost"].sum())
    pack = float(df["packaging_cost"].sum())
    nr_prim = float(df["net_revenue_primary"].sum())
    cm_var_prim = float(df["cm_variable_primary"].sum())
    cm_tot_prim = cm_var_prim - fixed_cost
    cm_var_refadj = float(df["cm_variable_refadj"].sum())
    cm_tot_refadj = cm_var_refadj - fixed_cost
    ref_orders = int(df["has_refund"].sum())
    cust_counts = df["customer_id"].value_counts()
    uniq_c = int(len(cust_counts))
    rep_c = int((cust_counts >= 2).sum())
    return {
        "orders": n,
        "gross_gmv": gross,
        "refunded_gmv": ref,
        "net_gmv": gross - ref,
        "discount": disc,
        "delivery_fee": fee,
        "rider_cost": rider,
        "packaging_cost": pack,
        "night_store_cost": fixed_cost,
        "net_revenue_primary": nr_prim,
        "cm_variable_primary": cm_var_prim,
        "cm_total_primary": cm_tot_prim,
        "cm_per_order_primary": cm_tot_prim / n,
        "cm_var_per_order_primary": cm_var_prim / n,
        "cm_total_refadj": cm_tot_refadj,
        "cm_per_order_refadj": cm_tot_refadj / n,
        "aov_gross": gross / n,
        "aov_net": (gross - ref) / n,
        "disc_per_order": disc / n,
        "fee_per_order": fee / n,
        "rider_per_order": rider / n,
        "pack_per_order": pack / n,
        "store_cost_per_order": fixed_cost / n,
        "on_time_count": int(df["is_on_time"].sum()),
        "on_time_pct": float(df["is_on_time"].mean() * 100.0),
        "avg_delivered_min": float(df["delivered_minutes"].mean()),
        "avg_promised_min": float(df["promised_minutes"].mean()),
        "refund_orders": ref_orders,
        "refund_rate_gmv_pct": (ref / gross * 100.0) if gross > 0 else 0.0,
        "refund_rate_orders_pct": ref_orders / n * 100.0,
        "unique_customers": uniq_c,
        "repeat_customers": rep_c,
        "repeat_rate_pct": (rep_c / uniq_c * 100.0) if uniq_c > 0 else 0.0,
    }


def build_store_night_pnl(orders_filtered, stores_df, cost_sheet, cities, start_date, end_date, selected_weeks=None):
    eff_start = max(start_date, LAUNCH_DATE)
    ne_stores = stores_df[(stores_df["night_enabled"]) & (stores_df["city"].isin(cities))][["store_id", "city"]].copy()
    if eff_start > end_date or ne_stores.empty:
        return pd.DataFrame()
    num_nights = 0
    for i in range((end_date - eff_start).days + 1):
        d = eff_start + timedelta(days=i)
        w = ((d - MIN_DATE).days // 7) + 1
        if selected_weeks is None or w in selected_weeks:
            num_nights += 1
    if num_nights == 0:
        return pd.DataFrame()
    fixed_per_store = num_nights * float(cost_sheet["night_store_cost_per_store_per_night_inr"])
    night_df = orders_filtered[(orders_filtered["is_night"]) & (orders_filtered["order_date"] >= eff_start)]

    agg = (
        night_df.groupby("store_id", as_index=False)
        .agg(
            orders=("order_id", "count"),
            gross_gmv=("gmv", "sum"),
            refunded_gmv=("refund_abs", "sum"),
            discount=("discount", "sum"),
            delivery_fee=("delivery_fee", "sum"),
            rider_cost=("rider_cost", "sum"),
            packaging_cost=("packaging_cost", "sum"),
            net_revenue=("net_revenue_primary", "sum"),
            cm_variable=("cm_variable_primary", "sum"),
            cm_variable_refadj=("cm_variable_refadj", "sum"),
            on_time_count=("is_on_time", "sum"),
            avg_delivered_min=("delivered_minutes", "mean"),
        )
    )
    out = ne_stores.merge(agg, on="store_id", how="left")
    fill_zero = [
        "orders", "gross_gmv", "refunded_gmv", "discount", "delivery_fee",
        "rider_cost", "packaging_cost", "net_revenue", "cm_variable",
        "cm_variable_refadj", "on_time_count",
    ]
    out[fill_zero] = out[fill_zero].fillna(0)
    out["orders"] = out["orders"].astype(int)
    out["on_time_count"] = out["on_time_count"].astype(int)
    out["nights"] = num_nights
    out["fixed_store_cost"] = fixed_per_store
    out["cm_full_primary"] = out["cm_variable"] - out["fixed_store_cost"]
    out["cm_full_refadj"] = out["cm_variable_refadj"] - out["fixed_store_cost"]
    out["cm_var_per_order"] = np.where(out["orders"] > 0, out["cm_variable"] / out["orders"], 0.0)
    out["cm_full_per_order"] = np.where(out["orders"] > 0, out["cm_full_primary"] / out["orders"], np.nan)
    out["cm_full_refadj_per_order"] = np.where(out["orders"] > 0, out["cm_full_refadj"] / out["orders"], np.nan)
    out["orders_per_night"] = out["orders"] / num_nights
    out["on_time_pct"] = np.where(out["orders"] > 0, out["on_time_count"] / out["orders"] * 100.0, np.nan)
    out["refund_rate_pct"] = np.where(out["gross_gmv"] > 0, out["refunded_gmv"] / out["gross_gmv"] * 100.0, 0.0)
    out["status_flag"] = np.where(out["cm_full_primary"] >= 0, "Profitable", "Loss-Making")
    out["breakeven_orders_per_night"] = np.where(
        out["cm_var_per_order"] > 0,
        float(cost_sheet["night_store_cost_per_store_per_night_inr"]) / out["cm_var_per_order"],
        np.nan,
    )
    return out.sort_values("cm_full_primary", ascending=True).reset_index(drop=True)
