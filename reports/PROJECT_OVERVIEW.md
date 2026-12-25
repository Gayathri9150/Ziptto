# Zippto Night Owl — Project Overview

## 1. Project Title & Objective
- **Title:** Zippto Night Owl — Business Analytics & Profitability Analysis (*"Are late-night orders making or losing money?"*)
- **Competition:** AccioJob India AI Open — Round 2 (Data Analyst Build)
- **Objective:** Audit and clean Zippto's 16-week operational dataset, answer all 12 business questions with reproducible accuracy, evaluate the late-night free-delivery A/B experiment, build an interactive CFO analytics dashboard, and deliver an executive decision memo.

## 2. Business Problem
On **28 September 2026** (Week 9), Zippto launched late-night delivery (`00:00–03:59 IST`) across 16 night-enabled dark stores (4 each in Bengaluru, Mumbai, Gurugram, and Hyderabad) and ran a free-delivery experiment (`₹0` vs `₹25` delivery fee). Leadership needed to know:
1. Whether late-night orders generate positive or negative unit economics once rider costs, packaging, discounts, refunds, and fixed night store overhead are included.
2. Which cities and stores drive profitability or losses.
3. Whether unconditional free night delivery should be continued or ended.

## 3. Dataset Overview
Original dataset (v1.1, **read-only**, SHA-256 verified unchanged) located at `C:\Users\GAYATHRI\Downloads\Zippto_Night_Owl`:
- `orders.csv`: **340,249 raw rows × 15 columns** spanning **16 weeks** (`3 August 2026` – `22 November 2026` IST).
- `customers.csv`: **42,000 rows × 3 columns** (clean customer master).
- `experiment_assignment.csv`: **42,000 rows × 3 columns** (`free_delivery`: 21,098 · `control`: 20,902, all assigned `2026-09-28`).
- `stores.csv`: **28 rows × 3 columns** (7 stores/city; **16 night-enabled**, 12 day-only).
- `riders.csv`: **240 rows × 2 columns** (60 riders/city).
- `cost_rider_by_hour.csv`: **24 rows × 2 columns** (`₹58` hours 0–3, `₹42` hours 4–5 & 22–23, `₹34` hours 6–21).
- `cost_sheet.json`: 22% goods margin on `(GMV − discount)`, ₹7.00/order packaging, ₹2,300/store-night fixed cost.
- `README.md` & `questions.md`: Dataset metadata and the 12 business questions.

## 4. Data-Cleaning Methodology
Implemented reproducibly in `scripts/clean_data.py` and independently verified by `scripts/validate_clean_data.py` (**18/18 PASSED, 0 FAILED**):
1. **City Standardization (before dedup):** Stripped trailing spaces and mapped **13 raw city strings** (`BLR`, `Bangalore`, `'bengaluru '`, `Bombay`, `mumbai`, `Gurgaon`, `gurugram`, `Hyd`, `'hyderabad '`) — **102,359 rows** — to 4 canonical cities (`Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad`), achieving 0 mismatches vs dimension tables.
2. **UTC → IST Conversion:** Converted **102,224 raw `legacy_pos` rows** (`YYYY-MM-DDTHH:MM:SSZ`) by `+05:30` to IST; kept **238,025 `app` rows** directly as IST. Proven empirically across all 1,547 cross-system duplicates matching to the exact second, plus 0 real pre-launch/non-night-store orders in `00:00–03:59 IST`.
3. **Conflict-Checked Deduplication:** Verified **0 conflicts** across all 13 business fields on all **336,547** unique `order_id`s before removing **3,702 duplicate rows** (`1,133` exact, `1,022` city-only, `775` TZ-only, `772` both; `3,685` non-test, `17` test).
4. **Test Order Removal:** Excluded **900 unique test orders** (`is_test=True`, `T*` IDs, `C_TEST_QA`, `gmv=₹1.00`), also resolving all 171 `discount > gmv` anomalies.
5. **Refund Linkage & +6h Shift Correction:** Deduplicated **10,005 unique `-R` refund rows** (0 orphans, all `DELIVERED` non-test parents), stripped `-R` to create `parent_order_id`, and inherited each parent's IST timestamp/night/day/launch flags to eliminate the exact **+21,600 s (+6 hour)** refund timestamp offset.
6. **Table Separation:** Saved `orders_clean.csv` (**316,981**), `refunds_clean.csv` (**10,005**), `orders_cancelled.csv` (**8,661**), `removed_duplicates.csv` (**3,702**), and `experiment_assignment_clean.csv` (**42,000**) into `data_clean/`. Exact reconciliation: `316,981 + 10,005 + 8,661 + 900 + 3,702 = 340,249`.

## 5. Analysis Methodology
Implemented reproducibly in `scripts/business_analysis.py` (**12/12 checks PASSED, 0 FAILED**):
- **Night** = `00:00–03:59 IST`; **Day** = `04:00–23:59 IST`; **Since launch** = `>= 2026-09-28 00:00:00 IST` (56 nights / 8 weeks).
- **Primary Net Revenue (`cost_sheet.json`):** `0.22 × (GMV − discount) + delivery_fee`.
- **Variable CM:** `Net Revenue − rider_cost − ₹7.00 packaging`.
- **Fully Loaded CM:** `Variable CM − fixed_night_store_cost` (`16 stores × 56 nights × ₹2,300 = ₹2,060,800.00`, full grid checked, `0` empty store-nights).
- **Refund-Adjusted Sensitivity:** Also reported transparently (`0.22 × (GMV − refunded_GMV − discount) + delivery_fee − rider − packaging − fixed_store_cost`).
- **Experiment (ITT):** Uses all **42,000 assigned users** with Welch's t-test, two-proportion z-test, delta-method 95% CI for relative lift, SRM chi-square check, pre-launch balance check, and daytime spillover check.

## 6. The 12 Business Questions & Key Findings

| Q# | Question | Verified Answer |
| :-: | --- | --- |
| 1 | Delivered orders after cleaning (all 16 weeks) | **316,981** (`143,255` pre-launch · `173,726` post-launch) |
| 2 | Net GMV by city since launch (ranked) | **#1 Bengaluru** ₹32,123,771.74 · **#2 Mumbai** ₹29,164,027.49 · **#3 Gurugram** ₹17,017,372.66 · **#4 Hyderabad** ₹16,815,852.52 (Total: **₹95,121,024.41**) |
| 3 | Night order share since launch (%) | **16.89%** (`29,343 / 173,726`) |
| 4 | AOV (GMV) night vs day since launch | **Night: ₹475.08** · **Day: ₹575.30** |
| 5 | On-time % (`delivered ≤ promised`) | **Night: 80.31%** (12.51m vs 15m) · **Day: 66.58%** (9.12m vs 10m) |
| 6 | Contribution margin / order night vs day | **Night: −₹21.52** (var `+₹48.71`, fixed `−₹70.23`, ref-adj `−₹24.36`) · **Day: +₹97.17** (ref-adj `+₹94.88`) |
| 7 | Most negative night CM/order by city | **Hyderabad: −₹52.14/order** (ref-adj `−₹54.67`) |
| 8 | Night repeat rate (2+ among 1+ buyers) | **85.72%** (`7,687 / 8,968`) |
| 9 | Refund rate (refunded GMV % of GMV) | **Night: 2.72%** · **Day: 1.81%** (order-count: `4.62%` vs `2.99%`) |
| 10 | Duplicate order rows removed | **3,702** (`3,685` non-test, `17` test) |
| 11 | Raw rows stamped in UTC | **102,224** (`30.04%` of raw `orders.csv`) |
| 12 | Free-delivery night orders/user & lift | **`free_delivery`: 0.7467** · **`control`: 0.6501** · **Lift: +14.85%** (`p = 1.644×10⁻¹⁰`) |

## 7. Interactive Dashboard Features (`dashboard/`)
Built with **Streamlit**, **Pandas**, and **Plotly** using a dark-navy & white CFO analytics theme (**24/24 validation checks PASSED**, running at `http://localhost:8501`):
1. Executive Overview (6 KPI cards, weekly stacked bar chart, 12-question table)
2. Night vs Day Performance (volume, GMV, AOV, CM, SLA, hourly IST demand profile)
3. City Performance (Net GMV & Night CM ranking, density diagnostics)
4. Night Profitability Analysis (unit-economics waterfall bridge, all 16 store-level P&Ls)
5. Refund Analysis (GMV/order rates, full vs partial buckets, weekly trend)
6. Delivery Performance (on-time % paradox, delivery-time histogram, city SLA table)
7. Experiment Analysis (42,000-user ITT readouts, 95% CI error-bar charts, SRM/balance checks)
8. Business Recommendations (most profitable/worst city, free-delivery verdict, risks)
- Interactive global **City** multiselect and **Date Scope** filters (Since Launch / All 16 Weeks / Custom).

## 8. Experiment Analysis Summary
- **Randomization valid:** SRM `p = 0.3389`, pre-launch balance `p = 0.8257`, day spillover `p = 0.2752`, 100% fee fidelity (`₹0` vs `₹25`).
- **Orders / assigned user:** `0.7467` vs `0.6501` (**+14.85% lift**, 95% CI `[+9.99%, +19.72%]`, **`p = 1.644×10⁻¹⁰`**, significant).
- **Conversion (≥1 night order):** `21.53%` vs `21.18%` (`+0.35 pp`, **`p = 0.3773`**, **not significant**).
- **Night AOV:** `₹475.54` vs `₹474.54` (`+₹0.99`, **`p = 0.7072`**, **not significant**).
- **Variable Night CM / assigned user:** `₹27.82` vs `₹40.30` (**−₹12.48/user**, 95% CI `[−₹14.16, −₹10.80]`, **`p = 4.114×10⁻⁴⁸`**, significant negative).

## 9. Financial Findings
- **Night loses −₹631,513.43** over 8 weeks (**−₹714,893.05** refund-adjusted); **15 of 16 night-enabled stores** are loss-making (only `SBEN01` profitable at `+₹636.62`).
- **Day earns +₹14,030,313.76** over the same 8 weeks (`+₹97.17/order`).
- **Root cause:** Variable CM is nearly identical across all 4 cities (`₹47.68–₹49.65/order`). Losses come from fixed store overhead (`₹2,300/store-night`) spread over half the volume in Hyderabad (`22.6/night`) and Gurugram (`23.4/night`) versus Bengaluru (`45.0/night`).
- **Breakeven math:** `47.2 orders/store-night` at blended var. CM (`+₹48.71`); `37.1 orders/store-night` with the ₹25 delivery fee (`+₹61.99` control var. CM).

## 10. Business Recommendations
1. **P0:** End unconditional free night delivery and restore the ₹25 delivery fee.
2. **P0:** Freeze night-store expansion until existing hubs turn sustainably profitable.
3. **P1:** Maintain 4 hubs in Bengaluru & Mumbai; assess consolidating Hyderabad & Gurugram from 4 → 2 night hubs.
4. **P1:** Calibrate city-specific fees/minimum-order thresholds for low-density markets.
5. **P2:** Track raw delivery minutes alongside SLA %; shift promotions toward AOV bundles for repeat buyers (85.72%); audit night picking QA to cut the 2.72% refund rate.

## 11. Tools & Technologies
- **Python 3.12.10** (standard library for lossless ETL/validation/statistics)
- **Pandas 3.1.2**, **NumPy 2.5.4**, **Plotly 7.3.0**, **Streamlit 1.69.0** (interactive dashboard)
- **ReportLab** & **pypdf 6.21.3** (corporate PDF generation & automated validation)
- **SHA-256** checksum verification (raw dataset immutability)

## 12. Validation Results Summary

| Phase | Suite | Result |
| --- | --- | :---: |
| Phase 1 | Read-only Data Quality Audit | **Complete** (`reports/data_quality_audit.md`) |
| Phase 2 | Data Cleaning & Validation (`validate_clean_data.py`) | **18 / 18 PASSED, 0 FAILED** |
| Phase 2.5 | Business Analysis & Reconciliation (`business_analysis.py`) | **12 / 12 PASSED, 0 FAILED** |
| Phase 3 | Streamlit Dashboard (`validate_dashboard.py`) | **24 / 24 PASSED, 0 FAILED** |
| Phase 4 | CFO Memo MD ↔ PDF Parity & PDF Render (`validate_cfo_memo.py`) | **27 / 27 matched, 4 pages, PASS** |
| Phase 5 | Original Files SHA-256 Integrity | **9 / 9 UNCHANGED** |

## 13. Limitations & Assumptions
- **Refunds in `cost_sheet.json`:** The cost sheet defines net revenue literally as `22% of (GMV − discount) + delivery fee`. Both primary (literal) and refund-adjusted sensitivities are provided; conclusions are identical under both.
- **No unverified forecasts:** All reported financial impacts are exact observed 8-week figures or arithmetic breakeven thresholds (`₹2,300 ÷ var_CM`). Removing free delivery involves price elasticity that must be monitored post-rollout.
- **Store consolidation feasibility:** Consolidating Hyderabad and Gurugram (4 → 2 hubs) requires a catchment/delivery-radius review before implementation.
- **SLA comparison caveat:** Night's 80.31% on-time rate reflects a 15-minute promise vs 10 minutes during daytime.
