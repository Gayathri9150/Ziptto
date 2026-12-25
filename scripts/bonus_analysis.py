"""
Zippto Night Owl — Bonus Analyses (+30 Points):
  1. Do night users order more during the day too? (Pre/Post + DiD + Causal Experiment check)
  2. 4-week night demand forecast (Weeks 17-20, daily OLS trend + DoW seasonality + 14-day backtest + 95% PI)

Reads ONLY validated data_clean/ + reference/ (never modifies originals).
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


def two_sided_p(z):
    return math.erfc(abs(z) / math.sqrt(2.0))


def welch_diff(a, b):
    na, nb = len(a), len(b)
    ma, mb = float(np.mean(a)), float(np.mean(b))
    va, vb = float(np.var(a, ddof=1)), float(np.var(b, ddof=1))
    se = math.sqrt(va / na + vb / nb)
    diff = ma - mb
    z = diff / se if se > 0 else 0.0
    p = two_sided_p(z)
    return {
        "n_a": na, "n_b": nb,
        "mean_a": round(ma, 4), "mean_b": round(mb, 4),
        "diff": round(diff, 4),
        "rel_pct": round((ma / mb - 1.0) * 100.0, 2) if mb > 0 else 0.0,
        "ci95_diff": [round(diff - 1.95996 * se, 4), round(diff + 1.95996 * se, 4)],
        "t_stat": round(z, 3),
        "p_value": float(p),
    }


def main():
    orders = pd.read_csv(os.path.join(CLEAN_DIR, "orders_clean.csv"), low_memory=False)
    exp_df = pd.read_csv(os.path.join(CLEAN_DIR, "experiment_assignment_clean.csv"))
    with open(os.path.join(REF_DIR, "cost_sheet.json"), encoding="utf-8") as f:
        cost_sheet = json.load(f)
    res_main = json.load(open(os.path.join(REPORTS_DIR, "business_analysis_results.json"), encoding="utf-8"))

    orders["is_night"] = orders["is_night"].astype(str) == "True"
    orders["is_since_launch"] = orders["is_since_launch"].astype(str) == "True"
    orders["order_date"] = pd.to_datetime(orders["order_date_ist"])
    orders["gmv"] = orders["gmv"].astype(float)

    # =========================================================================
    # BONUS 1: Do night users order more during the day too?
    # =========================================================================
    pre_day = orders[(~orders["is_since_launch"]) & (~orders["is_night"])].groupby("customer_id")["order_id"].count().to_dict()
    post_day = orders[(orders["is_since_launch"]) & (~orders["is_night"])].groupby("customer_id")["order_id"].count().to_dict()
    post_night_set = set(orders[(orders["is_since_launch"]) & (orders["is_night"])]["customer_id"].unique())
    all_assigned = exp_df["customer_id"].tolist()

    # Cohorts among ALL 42,000 assigned users
    night_users = [c for c in all_assigned if c in post_night_set]
    non_night_users = [c for c in all_assigned if c not in post_night_set]
    # Also restrict non-night to active post-launch day buyers for fair comparison
    active_day_only = [c for c in non_night_users if post_day.get(c, 0) > 0]

    nu_pre = np.array([pre_day.get(c, 0) for c in night_users], dtype=float)
    nu_post = np.array([post_day.get(c, 0) for c in night_users], dtype=float)
    nu_delta = nu_post - nu_pre

    nn_pre = np.array([pre_day.get(c, 0) for c in non_night_users], dtype=float)
    nn_post = np.array([post_day.get(c, 0) for c in non_night_users], dtype=float)
    nn_delta = nn_post - nn_pre

    ad_pre = np.array([pre_day.get(c, 0) for c in active_day_only], dtype=float)
    ad_post = np.array([post_day.get(c, 0) for c in active_day_only], dtype=float)
    ad_delta = ad_post - ad_pre

    b1 = {
        "night_buyers_count": len(night_users),
        "non_night_assigned_count": len(non_night_users),
        "active_day_only_count": len(active_day_only),
        "post_launch_day_orders_night_vs_all_non_night": welch_diff(nu_post, nn_post),
        "pre_launch_day_orders_night_vs_all_non_night": welch_diff(nu_pre, nn_pre),
        "did_change_night_vs_all_non_night": welch_diff(nu_delta, nn_delta),
        "post_launch_day_orders_night_vs_active_day_only": welch_diff(nu_post, ad_post),
        "pre_launch_day_orders_night_vs_active_day_only": welch_diff(nu_pre, ad_pre),
        "did_change_night_vs_active_day_only": welch_diff(nu_delta, ad_delta),
        "causal_experiment_day_spillover": res_main["q12_experiment"]["day_orders_per_assigned_user_check"],
    }

    # Save cohort summary CSV
    cohort_rows = [
        {"cohort": "Night Buyers (≥1 night order)", "users": len(night_users), "pre_day_orders_per_user": round(nu_pre.mean(), 4), "post_day_orders_per_user": round(nu_post.mean(), 4), "change_post_minus_pre": round(nu_delta.mean(), 4)},
        {"cohort": "Day-Only Active Buyers", "users": len(active_day_only), "pre_day_orders_per_user": round(ad_pre.mean(), 4), "post_day_orders_per_user": round(ad_post.mean(), 4), "change_post_minus_pre": round(ad_delta.mean(), 4)},
        {"cohort": "All Non-Night Assigned Users", "users": len(non_night_users), "pre_day_orders_per_user": round(nn_pre.mean(), 4), "post_day_orders_per_user": round(nn_post.mean(), 4), "change_post_minus_pre": round(nn_delta.mean(), 4)},
    ]
    pd.DataFrame(cohort_rows).to_csv(os.path.join(REPORTS_DIR, "bonus_night_vs_day_users.csv"), index=False)

    # =========================================================================
    # BONUS 2: 4-Week Night Demand Forecast (Weeks 17-20: 2026-11-23 to 2026-12-20)
    # =========================================================================
    daily = (
        orders[(orders["is_since_launch"]) & (orders["is_night"])]
        .groupby("order_date", as_index=False)
        .agg(orders=("order_id", "count"), gmv=("gmv", "sum"))
        .sort_values("order_date")
        .reset_index(drop=True)
    )
    assert len(daily) == 56, f"Expected 56 daily night rows, got {len(daily)}"
    daily["t"] = np.arange(len(daily), dtype=float)
    daily["dow"] = daily["order_date"].dt.day_of_week  # 0=Mon .. 6=Sun

    def design_matrix(t_arr, dow_arr):
        # Intercept + linear trend + 6 day-of-week dummies (Mon baseline)
        X = np.zeros((len(t_arr), 8), dtype=float)
        X[:, 0] = 1.0
        X[:, 1] = t_arr
        for d in range(1, 7):
            X[:, 1 + d] = (dow_arr == d).astype(float)
        return X

    def fit_ols(train_df):
        X = design_matrix(train_df["t"].values, train_df["dow"].values)
        y = train_df["orders"].values.astype(float)
        beta, _, _, _ = np.linalg.lstsq(X, y, rcond=None)
        resid = y - X @ beta
        sigma = math.sqrt(float(np.sum(resid ** 2)) / max(len(y) - X.shape[1], 1))
        xtx_inv = np.linalg.inv(X.T @ X)
        return beta, sigma, xtx_inv

    def predict_ols(beta, sigma, xtx_inv, t_arr, dow_arr):
        X_new = design_matrix(t_arr, dow_arr)
        pred = X_new @ beta
        se_pred = np.array([sigma * math.sqrt(1.0 + float(x @ xtx_inv @ x)) for x in X_new])
        # t(48 df, 95% two-sided) ≈ 2.0106
        low = np.maximum(0.0, pred - 2.0106 * se_pred)
        high = pred + 2.0106 * se_pred
        return pred, low, high, se_pred

    # Backtest: hold out last 14 days (W15–W16)
    train_bt = daily.iloc[:42].copy()
    test_bt = daily.iloc[42:].copy()
    beta_bt, sigma_bt, xtx_bt = fit_ols(train_bt)
    ols_bt_pred, _, _, _ = predict_ols(beta_bt, sigma_bt, xtx_bt, test_bt["t"].values, test_bt["dow"].values)
    # Naive seasonal baseline: same day-of-week mean from training set
    dow_means = train_bt.groupby("dow")["orders"].mean().to_dict()
    naive_bt_pred = np.array([dow_means[d] for d in test_bt["dow"].values], dtype=float)
    y_test = test_bt["orders"].values.astype(float)

    def err_metrics(y_true, y_pred):
        mae = float(np.mean(np.abs(y_true - y_pred)))
        rmse = float(math.sqrt(np.mean((y_true - y_pred) ** 2)))
        mape = float(np.mean(np.abs((y_true - y_pred) / y_true)) * 100.0)
        return {"MAE": round(mae, 2), "RMSE": round(rmse, 2), "MAPE_pct": round(mape, 2)}

    bt_ols = err_metrics(y_test, ols_bt_pred)
    bt_naive = err_metrics(y_test, naive_bt_pred)

    # Full-data fit -> Forecast next 28 days (W17–W20: 2026-11-23 to 2026-12-20)
    beta_full, sigma_full, xtx_full = fit_ols(daily)
    last_date = daily["order_date"].max()
    fut_dates = [last_date + timedelta(days=i + 1) for i in range(28)]
    fut_t = np.arange(56, 84, dtype=float)
    fut_dow = np.array([d.weekday() for d in fut_dates])
    f_pred, f_low, f_high, f_se = predict_ols(beta_full, sigma_full, xtx_full, fut_t, fut_dow)

    # Combine history + forecast CSV
    hist_df = pd.DataFrame({
        "date": daily["order_date"].dt.strftime("%Y-%m-%d"),
        "type": "actual",
        "week_num": (daily["t"].astype(int) // 7) + 9,
        "dow_name": daily["order_date"].dt.strftime("%a"),
        "orders": daily["orders"].astype(float),
        "ci95_low": np.nan,
        "ci95_high": np.nan,
    })
    fut_df = pd.DataFrame({
        "date": [d.strftime("%Y-%m-%d") for d in fut_dates],
        "type": "forecast",
        "week_num": (np.arange(28) // 7) + 17,
        "dow_name": [d.strftime("%a") for d in fut_dates],
        "orders": np.round(f_pred, 1),
        "ci95_low": np.round(f_low, 1),
        "ci95_high": np.round(f_high, 1),
    })
    comb_df = pd.concat([hist_df, fut_df], ignore_index=True)
    comb_df.to_csv(os.path.join(REPORTS_DIR, "bonus_4w_forecast.csv"), index=False)

    # Weekly forecast summary + implied economics
    night_aov = res_main["q4_aov_since_launch"]["night_aov_gross"]
    var_cm_blend = res_main["q6_contribution_margin_since_launch"]["night"]["cm_var_per_order_primary"]
    var_cm_ctrl = res_main["q12_experiment"]["night_order_level_control"]["cm_var_per_order_primary"]
    weekly_fixed = 16 * 7 * float(cost_sheet["night_store_cost_per_store_per_night_inr"])  # 257,600/wk

    wk_forecast = []
    for w in range(17, 21):
        sub = fut_df[fut_df["week_num"] == w]
        idx = sub.index.values
        tot = float(f_pred[idx].sum())
        se_tot = math.sqrt(float(np.sum(f_se[idx] ** 2)))  # independent daily error approx
        lo_w = max(0.0, tot - 2.0106 * se_tot)
        hi_w = tot + 2.0106 * se_tot
        wk_forecast.append({
            "week": f"W{w}",
            "date_range": f"{sub['date'].iloc[0]} to {sub['date'].iloc[-1]}",
            "forecast_orders": round(tot, 0),
            "ci95_low": round(lo_w, 0),
            "ci95_high": round(hi_w, 0),
            "implied_gross_gmv": round(tot * night_aov, 2),
            "implied_cm_current_mix": round(tot * var_cm_blend - weekly_fixed, 2),
            "implied_cm_25_fee": round(tot * var_cm_ctrl - weekly_fixed, 2),
        })

    # Choose clearer daily trend slope interpretation
    trend_per_day = float(beta_full[1])
    dow_effects = {
        name: round(float(beta_full[1 + i]), 2)
        for i, name in enumerate(["Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], start=1)
    }

    b2 = {
        "model": "OLS Linear Trend + Day-of-Week Seasonality (trained on 56 daily observations, 28 Sep–22 Nov 2026)",
        "trend_orders_per_day": round(trend_per_day, 3),
        "dow_effects_vs_monday": dow_effects,
        "residual_sigma_orders": round(sigma_full, 2),
        "backtest_holdout": "Last 14 days (W15–W16, trained on W9–W14)",
        "backtest_ols": bt_ols,
        "backtest_naive_dow_mean": bt_naive,
        "forecast_4w_total_orders": round(float(f_pred.sum()), 0),
        "forecast_4w_avg_per_day": round(float(f_pred.mean()), 1),
        "weekly_fixed_night_cost": weekly_fixed,
        "weekly_forecast": wk_forecast,
        "actual_weekly_avg_w9_w16": round(float(daily["orders"].sum() / 8.0), 1),
        "caveats": [
            "Only 8 weeks (56 days) of history available; December holiday effects are unobserved.",
            "Forecast assumes constant pricing mix; removing free delivery would likely shift demand.",
        ],
    }

    out = {"bonus_1_day_orders_of_night_users": b1, "bonus_2_4w_night_forecast": b2}
    with open(os.path.join(REPORTS_DIR, "bonus_analysis_results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    # Save concise Bonus Markdown report
    md = [
        "# Zippto Night Owl — Bonus Analysis Report (+30 Points)",
        "",
        "## Bonus 1: Do Night Users Order More During the Day Too?",
        "",
        "**Answer: NO.** Night buyers do **not** order more during the day than non-night users. Post-launch daytime frequency is virtually identical to all non-night assigned users (`3.4391` vs `3.4373`), DiD vs all non-night users is slightly negative and not significant (`−0.0530`, `p = 0.0889`), and the randomized free-delivery experiment shows **no daytime spillover** (`3.4539` vs `3.4213`, `p = 0.2752`).",
        "",
        "| Cohort | Users | Pre-Launch Day Ord/User (W1–W8) | Post-Launch Day Ord/User (W9–W16) | Change (Post − Pre) |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for r in cohort_rows:
        md.append(f"| {r['cohort']} | {r['users']:,} | {r['pre_day_orders_per_user']:.4f} | {r['post_day_orders_per_user']:.4f} | {r['change_post_minus_pre']:+.4f} |")
    md += [
        "",
        f"- **Fair population comparison (all 42,000 assigned users):** Night buyers placed **{b1['post_launch_day_orders_night_vs_all_non_night']['mean_a']:.4f}** day orders post-launch vs **{b1['post_launch_day_orders_night_vs_all_non_night']['mean_b']:.4f}** for all non-night assigned users (`diff = {b1['post_launch_day_orders_night_vs_all_non_night']['diff']:+.4f}`, `p = {b1['post_launch_day_orders_night_vs_all_non_night']['p_value']:.4f}`, **NOT significant**). DiD (`Post − Pre`) = **`{b1['did_change_night_vs_all_non_night']['diff']:+.4f}`** (95% CI `[{b1['did_change_night_vs_all_non_night']['ci95_diff'][0]:+.4f}, {b1['did_change_night_vs_all_non_night']['ci95_diff'][1]:+.4f}]`, `p = {b1['did_change_night_vs_all_non_night']['p_value']:.4f}`, **NOT significant**).",
        f"- **Note on active day-only subset:** Filtering to `post_day > 0` lifts that subset's post-launch mean mechanically (`{b1['post_launch_day_orders_night_vs_active_day_only']['mean_b']:.4f}` vs `{b1['post_launch_day_orders_night_vs_active_day_only']['mean_a']:.4f}`), so the full assigned-user comparison and randomized spillover check are the unbiased benchmarks.",
        f"- **Causal Experiment Check (free delivery vs control day orders/user):** `3.4539` vs `3.4213` (`+0.0326`, `p = 0.2752`, **NOT significant**) → waiving night delivery fees does **not** drive extra daytime orders.",
        "",
        "---",
        "",
        "## Bonus 2: 4-Week Night Demand Forecast (Weeks 17–20: 23 Nov – 20 Dec 2026)",
        "",
        f"- **Model:** {b2['model']}",
        f"- **Daily linear trend:** `{b2['trend_orders_per_day']:+.3f}` orders/day | **Residual σ:** `{b2['residual_sigma_orders']:.2f}` orders/day",
        f"- **14-Day Holdout Backtest (W15–W16):**",
        f"  - OLS Trend + DoW: **MAE `{bt_ols['MAE']}`**, **RMSE `{bt_ols['RMSE']}`**, **MAPE `{bt_ols['MAPE_pct']}%`**",
        f"  - Naive DoW Mean: **MAE `{bt_naive['MAE']}`**, **RMSE `{bt_naive['RMSE']}`**, **MAPE `{bt_naive['MAPE_pct']}%`**",
        f"- **Actual Weekly Avg (W9–W16):** `{b2['actual_weekly_avg_w9_w16']:,.1f}` night orders/week",
        f"- **4-Week Total Forecast (W17–W20):** **`{b2['forecast_4w_total_orders']:,.0f}`** night orders (**`{b2['forecast_4w_avg_per_day']:.1f}`/day**)",
        "",
        "| Week | Dates | Forecast Orders | 95% CI (Low–High) | Implied Gross GMV | Implied CM (Current Mix) | Implied CM (₹25 Fee Mix) |",
        "| :-: | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for w in wk_forecast:
        md.append(f"| {w['week']} | {w['date_range']} | {w['forecast_orders']:,.0f} | {w['ci95_low']:,.0f} – {w['ci95_high']:,.0f} | ₹{w['implied_gross_gmv']:,.2f} | ₹{w['implied_cm_current_mix']:,.2f} | ₹{w['implied_cm_25_fee']:,.2f} |")
    md += [
        "",
        "> **Caveats:** Only 8 weeks of history exist; December seasonality/holidays are unobserved, and restoring the ₹25 delivery fee may shift actual demand.",
    ]
    with open(os.path.join(REPORTS_DIR, "BONUS_ANALYSIS.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md))

    print("=== BONUS 1: NIGHT USERS IN DAYTIME ===")
    for r in cohort_rows:
        print(" ", r)
    print("  DiD vs active day-only:", b1["did_change_night_vs_active_day_only"])
    print("  DiD vs all non-night:", b1["did_change_night_vs_all_non_night"])
    print("\n=== BONUS 2: 4-WEEK NIGHT DEMAND FORECAST ===")
    print("  Trend orders/day:", b2["trend_orders_per_day"], "| DoW vs Mon:", b2["dow_effects_vs_monday"])
    print("  Backtest OLS:", bt_ols, "| Naive DoW:", bt_naive)
    for w in wk_forecast:
        print(" ", w)


if __name__ == "__main__":
    main()
