# Zippto Night Owl — Bonus Analysis Report (+30 Points)

## Bonus 1: Do Night Users Order More During the Day Too?

**Answer: NO.** Night buyers do **not** order more during the day than non-night users. Post-launch daytime frequency is virtually identical to all non-night assigned users (`3.4391` vs `3.4373`), DiD vs all non-night users is slightly negative and not significant (`−0.0530`, `p = 0.0889`), and the randomized free-delivery experiment shows **no daytime spillover** (`3.4539` vs `3.4213`, `p = 0.2752`).

| Cohort | Users | Pre-Launch Day Ord/User (W1–W8) | Post-Launch Day Ord/User (W9–W16) | Change (Post − Pre) |
| --- | ---: | ---: | ---: | ---: |
| Night Buyers (≥1 night order) | 8,968 | 3.4539 | 3.4391 | -0.0148 |
| Day-Only Active Buyers | 28,612 | 3.7304 | 3.9683 | +0.2379 |
| All Non-Night Assigned Users | 33,032 | 3.3991 | 3.4373 | +0.0382 |

- **Fair population comparison (all 42,000 assigned users):** Night buyers placed **3.4391** day orders post-launch vs **3.4373** for all non-night assigned users (`diff = +0.0018`, `p = 0.9602`, **NOT significant**). DiD (`Post − Pre`) = **`-0.0530`** (95% CI `[-0.1141, +0.0081]`, `p = 0.0889`, **NOT significant**).
- **Note on active day-only subset:** Filtering to `post_day > 0` lifts that subset's post-launch mean mechanically (`3.9683` vs `3.4391`), so the full assigned-user comparison and randomized spillover check are the unbiased benchmarks.
- **Causal Experiment Check (free delivery vs control day orders/user):** `3.4539` vs `3.4213` (`+0.0326`, `p = 0.2752`, **NOT significant**) → waiving night delivery fees does **not** drive extra daytime orders.

---

## Bonus 2: 4-Week Night Demand Forecast (Weeks 17–20: 23 Nov – 20 Dec 2026)

- **Model:** OLS Linear Trend + Day-of-Week Seasonality (trained on 56 daily observations, 28 Sep–22 Nov 2026)
- **Daily linear trend:** `-1.053` orders/day | **Residual σ:** `25.49` orders/day
- **14-Day Holdout Backtest (W15–W16):**
  - OLS Trend + DoW: **MAE `23.6`**, **RMSE `26.7`**, **MAPE `4.61%`**
  - Naive DoW Mean: **MAE `23.4`**, **RMSE `29.34`**, **MAPE `4.76%`**
- **Actual Weekly Avg (W9–W16):** `3,667.9` night orders/week
- **4-Week Total Forecast (W17–W20):** **`13,433`** night orders (**`479.7`/day**)

| Week | Dates | Forecast Orders | 95% CI (Low–High) | Implied Gross GMV | Implied CM (Current Mix) | Implied CM (₹25 Fee Mix) |
| :-: | --- | ---: | ---: | ---: | ---: | ---: |
| W17 | 2026-11-23 to 2026-11-29 | 3,436 | 3,287 – 3,584 | ₹1,632,191.37 | ₹-90,251.12 | ₹-44,640.71 |
| W18 | 2026-11-30 to 2026-12-06 | 3,384 | 3,234 – 3,534 | ₹1,607,674.06 | ₹-92,764.88 | ₹-47,839.59 |
| W19 | 2026-12-07 to 2026-12-13 | 3,332 | 3,180 – 3,485 | ₹1,583,156.74 | ₹-95,278.65 | ₹-51,038.48 |
| W20 | 2026-12-14 to 2026-12-20 | 3,281 | 3,125 – 3,436 | ₹1,558,639.43 | ₹-97,792.41 | ₹-54,237.36 |

> **Caveats:** Only 8 weeks of history exist; December seasonality/holidays are unobserved, and restoring the ₹25 delivery fee may shift actual demand.