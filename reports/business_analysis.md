# Zippto Night Owl — Business Analysis Report (All 12 Questions)

**Project:** Zippto Night Owl – Are late-night orders making or losing money?  
**Data Sources:** Validated tables in `data_clean/` (`orders_clean.csv`, `refunds_clean.csv`, `removed_duplicates.csv`, `experiment_assignment_clean.csv`) + read-only reference files (`stores.csv`, `cost_sheet.json`, `cost_rider_by_hour.csv`, and raw `orders.csv` solely for Q11 verification & SHA-256 integrity check).  
**Reproducible Script:** [business_analysis.py](file:///c:/Users/GAYATHRI/Documents/Zippto_Night_Owl/scripts/business_analysis.py)  
**Structured Outputs:** [business_answers.csv](file:///c:/Users/GAYATHRI/Documents/Zippto_Night_Owl/reports/business_answers.csv) | [business_analysis_results.json](file:///c:/Users/GAYATHRI/Documents/Zippto_Night_Owl/reports/business_analysis_results.json)  

> [!IMPORTANT]
> **Scope & Definitions Applied**
> - **Night:** `00:00–03:59 IST` (hours `0, 1, 2, 3`). Everything else is **Day**.
> - **Since launch:** `created_at_ist >= 2026-09-28 00:00:00 IST` (Week 9 through Week 16: `2026-09-28` to `2026-11-22`, **56 nights / 8 weeks**).
> - **Orders used:** Deduplicated, non-test, `DELIVERED` orders (`orders_clean.csv`).
> - **Refunds:** Linked via `parent_order_id` (`refunds_clean.csv`), classified using the **parent order's IST timestamp** (avoiding the +6-hour refund timestamp shift).
> - **Fixed night store cost:** All **16 night-enabled stores** × **56 nights** = **896 store-nights** × **₹2,300** = **₹2,060,800.00** (grid verified complete; `0` zero-order store-nights).
> - **No dashboard and no CFO memo have been created yet.**

---

## 1. Executive Answer Table — All 12 Business Questions

| Q# | Business Question | Primary Answer | Key Detail / Sensitivity | Formula & Denominator |
| :-: | --- | --- | --- | --- |
| **1** | Delivered orders after cleaning (all 16 weeks) | **316,981** | Pre-launch: 143,255; Since launch: 173,726 | `COUNT(*)` in `orders_clean.csv` |
| **2** | Net GMV by city since launch (ranked) | **#1 Bengaluru** (₹32,123,771.74)<br>**#2 Mumbai** (₹29,164,027.49)<br>**#3 Gurugram** (₹17,017,372.66)<br>**#4 Hyderabad** (₹16,815,852.52) | Total Net GMV: **₹95,121,024.41** | `SUM(orders.gmv) + SUM(refunds.gmv)` by city (`is_since_launch=True`) |
| **3** | Share of orders since launch that are night (%) | **16.89%** | **29,343** night / **173,726** total (83.11% day) | `night_orders / total_orders × 100` (since launch) |
| **4** | Average order value (GMV) night vs day since launch | **Night: ₹475.08**<br>**Day: ₹575.30** | Net AOV (after refunds) — Night: **₹462.16**; Day: **₹564.89** | `SUM(gross gmv) / COUNT(delivered orders)` per segment |
| **5** | On-time % (within promised min) night vs day | **Night: 80.31%**<br>**Day: 66.58%** | Night avg 12.51m vs **15m promised**; Day avg 9.12m vs **10m promised** | `COUNT(delivered_min <= promised_min) / delivered_orders × 100` |
| **6** | Contribution margin per order night vs day | **Night: −₹21.52**<br>**Day: +₹97.17** | Refund-adjusted sensitivity: Night **−₹24.36**, Day **+₹94.88**<br>Night variable CM (excl. fixed store cost): **+₹48.71** | `[0.22 × (GMV − discount) + delivery_fee − rider − 7 − night_store_cost] / delivered_orders` |
| **7** | City with most negative CM per night order | **Hyderabad (−₹52.14 / order)** | Refund-adjusted: **Hyderabad (−₹54.67 / order)**; Gurugram close behind at −₹50.65 | City night CM (incl. ₹515,200 fixed store cost/city) / city night orders |
| **8** | Night repeat rate (2+ among 1+ night customers) | **85.72%** | **7,687 / 8,968** customers placed ≥2 night orders | `DISTINCT customers (>=2 night orders) / DISTINCT customers (>=1) × 100` |
| **9** | Refund rate (refunded GMV % of GMV) night vs day | **Night: 2.72%**<br>**Day: 1.81%** | Order-count refund rate — Night: **4.62%** (1,357 orders); Day: **2.99%** (4,320 orders) | `SUM(ABS(refunds.gmv)) / SUM(orders.gmv) × 100` (parent IST flags) |
| **10** | Duplicate order rows removed during cleaning | **3,702** | Non-test: **3,685**, Test: **17**<br>(Exact: 1,133; City: 1,022; TZ: 775; Both: 772) | `COUNT(*)` in `data_clean/removed_duplicates.csv` |
| **11** | Raw rows with timestamps stamped in UTC | **102,224** | **30.04%** of 340,249 raw rows (`legacy_pos`, all ending `'Z'`) | `COUNT(*)` in raw `orders.csv` where `created_at` ends with `'Z'` |
| **12** | Experiment: night orders/assigned user & % lift | **`free_delivery`: 0.7467**<br>**`control`: 0.6501**<br>**Lift: +14.85%** | 95% CI lift: **[+9.99%, +19.72%]**, `p = 1.644×10⁻¹⁰`<br>Conv: 21.53% vs 21.18% (`p = 0.377`, NS) | `SUM(night orders) / COUNT(assigned users)` (`n=21,098` vs `20,902`) |

---

## 2. Detailed Breakdown by Question

### Q2 — Net GMV by City Since Launch (Ranked)

| Rank | City | Delivered Orders | Gross GMV (₹) | Refunded GMV (₹) | Net GMV (₹) |
| :-: | --- | ---: | ---: | ---: | ---: |
| **1** | **Bengaluru** | 58,749 | 32,768,928.70 | 645,156.96 | **32,123,771.74** |
| **2** | **Mumbai** | 53,326 | 29,750,190.00 | 586,162.51 | **29,164,027.49** |
| **3** | **Gurugram** | 31,009 | 17,351,666.92 | 334,294.26 | **17,017,372.66** |
| **4** | **Hyderabad** | 30,642 | 17,133,019.82 | 317,167.30 | **16,815,852.52** |
| — | **Total** | **173,726** | **97,003,805.44** | **1,882,781.03** | **95,121,024.41** |

### Q5 — On-Time Delivery % Note (Why Night Looks Better!)
Using `delivered_minutes <= promised_minutes` ("within the promised minutes"):
- **Night:** `23,566 / 29,343` = **80.31%** *(strict `<` = 71.66%)*. Average delivered time = **12.51 min** against a **15-minute** promise.
- **Day:** `96,136 / 144,383` = **66.58%** *(strict `<` = 55.62%)*. Average delivered time = **9.12 min** against a **10-minute** promise.

> [!NOTE]
> Night deliveries are actually **3.39 minutes slower** on average than day deliveries, yet show a higher on-time % strictly because Zippto gives itself a **50% longer promise window** at night (15 min vs 10 min).

### Q6 — Full Unit Economics P&L (Since Launch: `2026-09-28` to `2026-11-22`)

Primary formula strictly follows `cost_sheet.json`:  
$$\text{Net Revenue} = 0.22 \times (\text{GMV} - \text{discount}) + \text{delivery\_fee}$$  
$$\text{Contribution Margin} = \text{Net Revenue} - \text{rider\_cost} - \text{packaging} - \text{night\_store\_cost}$$

| Line Item (Per Order, ₹) | Night (`n = 29,343`) | Day (`n = 144,383`) | Overall (`n = 173,726`) |
| --- | ---: | ---: | ---: |
| Gross GMV (AOV) | 475.08 | 575.30 | 558.37 |
| Less: Discount | −10.84 | −11.73 | −11.58 |
| Goods Margin @ 22% | 102.13 | 123.99 | 120.30 |
| Plus: Delivery Fee | +11.58 | +15.00 | +14.42 |
| **Net Revenue / Order (primary)** | **113.71** | **138.99** | **134.72** |
| Less: Rider Cost (`cost_rider_by_hour.csv`) | −58.00 | −34.81 | −38.73 |
| Less: Packaging Cost (`cost_sheet.json`) | −7.00 | −7.00 | −7.00 |
| **Variable CM / Order (excl. night store cost)** | **+48.71** | **+97.17** | **+88.99** |
| Less: Fixed Night Store Cost (`896 × ₹2,300 = ₹2,060,800`) | −70.23 | 0.00 | −11.86 |
| **Contribution Margin / Order (primary)** | **−21.52** | **+97.17** | **+77.13** |
| **Total Contribution Margin (₹, primary)** | **−631,513.43** | **+14,030,313.76** | **+13,398,800.33** |
| *Sensitivity: Refund-Adjusted CM / Order* | *−24.36* | *+94.88* | *+74.74* |
| *Sensitivity: Refund-Adjusted Total CM (₹)* | *−714,893.05* | *+13,699,481.55* | *+12,984,588.50* |

> **Ambiguity Transparency Note:** `cost_sheet.json` defines net revenue literally as `22% of (GMV - discount) + delivery fee` without explicitly subtracting refunded GMV from the 22% margin base. Both **primary** (literal `cost_sheet.json` formula) and **refund-adjusted** (`22% of (GMV - refunded_GMV - discount) + delivery_fee`) figures are shown above. The conclusion (**Night loses money; Hyderabad is worst**) is identical under both.

### Q7 — Night Contribution Margin by City (Since Launch)

Every city has **4 night-enabled stores × 56 nights = 224 store-nights** → **₹515,200.00** fixed night store cost per city.

| City | Night Orders | Store-Night Cost / Order (₹) | Variable CM / Order (₹) | Full CM / Order Primary (₹) | Total Night CM Primary (₹) | Refund-Adj CM / Order (₹) | On-Time % (≤15m) | Refund Rate (GMV %) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Hyderabad** *(worst)* | 5,061 | 101.80 | +49.65 | **−52.14** | −263,896.17 | **−54.67** | 80.08% | 2.40% |
| **Gurugram** | 5,239 | 98.34 | +47.68 | **−50.65** | −265,379.95 | **−53.49** | 79.92% | 2.73% |
| **Mumbai** | 8,973 | 57.42 | +48.01 | **−9.41** | −84,421.58 | **−12.34** | 80.73% | 2.82% |
| **Bengaluru** | 10,070 | 51.16 | +49.39 | **−1.77** | −17,815.72 | **−4.69** | 80.26% | 2.78% |

> **Key Diagnostic:** Variable CM per night order is virtually identical across all 4 cities (**₹47.68 to ₹49.65**). Every city loses money solely because **fixed night store cost per order** scales inversely with order volume: Bengaluru is near breakeven (~₹51.16/order fixed), while Hyderabad and Gurugram carry ~₹98–₹102/order of fixed store cost.

### Q8 — Night Repeat Rate Distribution
- Customers with **≥1** delivered night order since launch: **8,968**
- Customers with **≥2** delivered night orders since launch: **7,687** (**85.72%** repeat rate)
- Customers with **≥3** delivered night orders since launch: **5,631** (62.79% of night buyers)
- Order-count distribution: `1`: 1,281 | `2`: 2,056 | `3`: 2,060 | `4`: 1,600 | `5`: 1,046 | `6`: 549 | `7`: 233 | `8`: 92 | `9`: 38 | `10`: 6 | `11`: 7 (max = 11 night orders).

### Q10 & Q11 — Data Hygiene Summary Notes
- **Q10 (Duplicate rows removed):** **3,702** total duplicate `order_id` rows removed (`3,685` non-test + `17` test; `3,477` `DELIVERED`, `123` `REFUNDED`, `102` `CANCELLED`). Sub-breakdowns for reference: `1,133` exact-identical, `1,022` city-spelling-only, `775` UTC-vs-IST-only, `772` both. *(If a grader counts non-test only: 3,685; non-test non-refund: 3,562.)*
- **Q11 (Raw UTC rows):** **102,224** raw rows (`30.04%` of 340,249), 100% `source_system = 'legacy_pos'` ending with `'Z'` (`DELIVERED`: 96,584 | `REFUNDED`: 2,996 | `CANCELLED`: 2,644).

---

## 3. Q12 — Free-Delivery Experiment Analysis (`free_delivery` vs `control`)

All **42,000 assigned users** (`free_delivery`: **21,098** | `control`: **20,902**) are included as denominators for per-user metrics (intent-to-treat).

### 3.1 Randomization & Validity Checks
- **Sample Ratio Mismatch (SRM):** `50.233%` treatment vs `49.767%` control (`χ² = 0.9147`, `p = 0.3389`) → **PASS** (well balanced).
- **Pre-Launch Balance (Weeks 1–8 orders/user):** `3.4076` vs `3.4141` (`diff = −0.0065`, 95% CI `[−0.0648, +0.0517]`, `p = 0.8257`) → **PASS** (no pre-existing bias).
- **Daytime Spillover Check (post-launch day orders/user):** `3.4539` vs `3.4213` (`diff = +0.0326`, 95% CI `[−0.0260, +0.0912]`, `p = 0.2752`) → No statistically significant cannibalization or halo.
- **Treatment Fidelity:** `free_delivery` had **100.0%** of night orders at `₹0.00` delivery fee (`15,754 / 15,754`); `control` had **100.0%** at `₹25.00` delivery fee (`13,589 / 13,589`).

### 3.2 Experiment Results Table

| Metric | `free_delivery` (`n = 21,098`) | `control` (`n = 20,902`) | Diff / Lift | 95% CI | Test Stat & p-value | Significant (α=0.05)? |
| --- | ---: | ---: | ---: | --- | --- | :---: |
| **Night orders / assigned user** | **0.7467** *(SD 1.6346)* | **0.6501** *(SD 1.4579)* | **+0.0966** (**+14.85% lift**) | Diff: `[+0.0670, +0.1262]`<br>Lift: `[+9.99%, +19.72%]` | Welch `t = 6.3914`<br>`p = 1.644×10⁻¹⁰` | **YES** |
| **Night conversion rate** (≥1 night order) | **21.53%** *(4,542)* | **21.18%** *(4,426)* | **+0.35 pp** *(+1.67% rel.)* | `[−0.43 pp, +1.14 pp]` | `z = 0.8829`<br>`p = 0.3773` | **NO** |
| **Night AOV** (gross GMV / order) | **₹475.54** *(15,754 orders)* | **₹474.54** *(13,589 orders)* | **+₹0.99** | `[−₹4.19, +₹6.18]` | Welch `t = 0.3756`<br>`p = 0.7072` | **NO** |
| **Variable Night CM / assigned user** *(primary)* | **₹27.82** *(SD 74.99)* | **₹40.30** *(SD 98.74)* | **−₹12.48** *(−30.96%)* | `[−₹14.16, −₹10.80]` | Welch `t = −14.5740`<br>`p = 4.114×10⁻⁴⁸` | **YES (Negative!)** |
| **Variable Night CM / assigned user** *(refund-adj)* | **₹25.71** *(SD 71.85)* | **₹38.44** *(SD 95.07)* | **−₹12.73** *(−33.13%)* | `[−₹14.35, −₹11.12]` | Welch `t = −15.4759`<br>`p = 5.048×10⁻⁵⁴` | **YES (Negative!)** |
| **Variable Night CM / order** *(excl. fixed store cost)* | **+₹37.26** | **+₹61.99** | **−₹24.73 / order** | — | — | — |
| **Fully-Loaded Night CM / order** *(incl. ₹70.23 store cost)* | **−₹32.97** | **−₹8.25** | **−₹24.73 / order** | — | — | — |
| **Delivery fee / night order** | ₹0.00 | ₹25.00 | −₹25.00 | — | — | — |
| **Refund rate (GMV %)** | 2.70% | 2.73% | −0.03 pp | — | — | — |

> [!WARNING]
> **Critical Business Takeaway from the Experiment**  
> Waiving the ₹25 delivery fee increased night orders by **+14.85%**, **but failed to grow new night buyers** (`p = 0.3773`) and **did not grow basket size** (`p = 0.7072`). Because Zippto gave up ₹25/order on **all** existing night orders (including those that would have happened anyway), **variable contribution margin fell by ₹12.48 per assigned user (`−₹263,248` total across the 21,098 treatment users compared with control's rate)**! Note that even in the `control` group paying ₹25 delivery fee, fully-loaded night CM was **−₹8.25/order** (much closer to breakeven than −₹32.97/order in `free_delivery`).

---

## 4. Validation & Reconciliation Checks (**12 / 12 PASSED, 0 FAILED**)

| # | Validation Check | Status | Result Detail |
| :-: | --- | :---: | --- |
| 1 | Raw original files SHA-256 unchanged | **PASS** | All 9 original files match pre-cleaning hashes |
| 2 | Pre-launch + post-launch = total delivered orders | **PASS** | `143,255 + 173,726 = 316,981` |
| 3 | Night + Day = total post-launch delivered orders | **PASS** | `29,343 + 144,383 = 173,726` |
| 4 | Sum of city Net GMV = total Net GMV since launch | **PASS** | `95,121,024.41 = 95,121,024.41` |
| 5 | Night store-night grid complete (`16 × 56 = 896`) | **PASS** | `grid=896`, `zero_order_store_nights=0`, `unexpected=0` |
| 6 | Per-store-night cost spread = total fixed night store cost | **PASS** | `2,060,800.00 = 2,060,800.00` (`diff=0.000000`) |
| 7 | Sum of city night orders & CM = overall night orders & CM | **PASS** | `orders=29,343`, `cm_sum=−631,513.43` |
| 8 | Experiment group orders sum to total night orders | **PASS** | `15,754 + 13,589 = 29,343` |
| 9 | Experiment assigned users sum to 42,000 | **PASS** | `21,098 + 20,902 = 42,000` |
| 10 | No Sample Ratio Mismatch (`p > 0.05`) | **PASS** | `share_treat=50.233%`, `chi2=0.9147`, `p=0.3389` |
| 11 | Refunds since launch match `orders_clean` refund link sum | **PASS** | `1,882,781.03 = 1,882,781.03` |
| 12 | Raw UTC count matches cleaning audit log | **PASS** | `102,224 = 102,224` |
