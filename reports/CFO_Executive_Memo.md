# MEMORANDUM — EXECUTIVE FINANCE REVIEW

**TO:** Chief Financial Officer & Executive Leadership Team, Zippto  
**FROM:** Data Analytics Team (India AI Open Round 2 — Zippto Night Owl)  
**DATE:** 25 December 2026  
**SUBJECT:** Night Delivery Profitability Review & Free-Delivery Experiment Decision  
**ANALYSIS PERIOD:** 3 August 2026 – 22 November 2026 (16 Weeks; Night Launch: 28 September 2026, 8 Weeks / 56 Nights)  
**STATUS:** Final — Based on Validated Cleaned Data (18/18 Cleaning, 12/12 Analysis, 24/24 Dashboard Checks Passed)

---

## 1. Executive Summary

Zippto launched late-night delivery (`00:00–03:59 IST`) across 16 night-enabled stores (4 per city in Bengaluru, Mumbai, Gurugram, and Hyderabad) on **28 September 2026**. After rigorous data hygiene and reconciliation across 340,249 raw records, the financial verdict is clear:

- **Night delivery is currently losing money on a fully loaded basis**, generating **−₹21.52 per order** (**−₹631,513.43** total over 8 weeks; **−₹24.36/order** or **−₹714,893.05** refund-adjusted). Only **1 of 16** night-enabled stores (`SBEN01`, Bengaluru) achieved profitability (**+₹636.62** total).
- **However, core unit economics are positive before fixed store costs:** night orders earn **+₹48.71/order** in variable contribution margin (**+₹45.87/order** refund-adjusted). Losses stem from **₹2,060,800.00** in fixed night store overhead (`₹2,300/store-night × 896 store-nights`), averaging **₹70.23/order**.
- **By contrast, daytime operations remain highly profitable**, earning **+₹97.17/order** (**+₹14,030,313.76** total over the same 8 weeks; **+₹94.88/order** refund-adjusted).
- **Unconditional free night delivery is destroying margin:** While waiving the ₹25 delivery fee increased night orders per assigned user by **+14.85%** (`p = 1.644×10⁻¹⁰`), it produced **no statistically significant gain in new night buyers** (`p = 0.3773`) or **basket size** (`p = 0.7072`), and reduced **variable contribution margin by −₹12.48 per assigned user** (`p = 4.114×10⁻⁴⁸`).
- **Decision:** **End unconditional free night delivery immediately, freeze night expansion, restore the ₹25 delivery fee, and optimize store-night density in Hyderabad (−₹52.14/order) and Gurugram (−₹50.65/order).**

### Headline KPI Snapshot

| Metric | Verified Value | Context / Scope |
| --- | ---: | --- |
| Delivered Orders (All 16 Weeks) | **316,981** | Cleaned, non-test, deduplicated (`143,255` pre-launch · `173,726` post-launch) |
| Post-Launch Net GMV | **₹95,121,024.41** | Gross GMV ₹97,003,805.44 minus ₹1,882,781.03 refunded GMV |
| Night Order Share (Since Launch) | **16.89%** | 29,343 night / 173,726 total delivered orders |
| Night Contribution Margin / Order | **−₹21.52** | Variable CM: **+₹48.71** · Fixed store cost: **−₹70.23** · Ref-adj: **−₹24.36** |
| Day Contribution Margin / Order | **+₹97.17** | Total: **+₹14,030,313.76** · Ref-adj: **+₹94.88** |
| Worst Night City | **Hyderabad (−₹52.14/ord)** | Gurugram: −₹50.65 · Mumbai: −₹9.41 · Bengaluru: −₹1.77 |
| Night Repeat Rate | **85.72%** | 7,687 / 8,968 night buyers placed ≥2 night orders |
| Night Refund Rate (GMV %) | **2.72%** | vs **1.81%** Day (order-count rate: 4.62% Night vs 2.99% Day) |
| Free-Delivery Experiment Lift | **+14.85%** | `0.7467` vs `0.6501` orders/assigned user (`p = 1.644×10⁻¹⁰`) |
| Free-Delivery Conversion Result | **Not Significant** | 21.53% vs 21.18% (`+0.35 pp`, **`p = 0.3773`**) |
| Free-Delivery Variable CM Impact | **−₹12.48 / user** | ₹27.82 vs ₹40.30 per assigned user (`p = 4.114×10⁻⁴⁸`) |

---

## 2. Business Performance Overview

### Data Quality & Governance Foundation
Executive conclusions are grounded on an audited, reproducible pipeline whose 9 original files remain byte-for-byte unchanged (SHA-256 verified):
- **Raw `orders.csv`:** 340,249 rows → **316,981** clean delivered orders (`orders_clean.csv`), **10,005** linked refunds (`refunds_clean.csv`), **8,661** cancelled orders (`orders_cancelled.csv`), **900** unique test orders excluded, and **3,702** duplicate `order_id` rows removed (`3,685` non-test, `17` test; `0` business-field conflicts).
- **Timestamp correction:** **102,224** raw `legacy_pos` rows (`30.04%`) stamped in UTC (`Z`) were converted to IST (`+05:30`), verified to the exact second across 1,547 cross-system duplicates.
- **Refund linkage correction:** All 10,005 unique refund rows carried `-R` suffixes and were stamped **exactly +6 hours (`21,600 s`) after** their parent order. Each refund was linked via `parent_order_id` and classified using its parent's IST timestamp.
- **Experiment preservation:** All **42,000** assigned users (`free_delivery`: 21,098 · `control`: 20,902) were preserved unchanged.

### Core Definitions & Formulas (`cost_sheet.json` & `cost_rider_by_hour.csv`)
- **Night** = `00:00–03:59 IST` (hours `0, 1, 2, 3`); **Day** = `04:00–23:59 IST`.
- **Post-Launch Window** = `28 September 2026 00:00:00 IST` through `22 November 2026 23:59:59 IST` (**56 nights / 8 weeks**).
- **Net Revenue (Primary, literal `cost_sheet.json`):** `0.22 × (GMV − discount) + delivery_fee`
- **Variable Contribution Margin (CM):** `Net Revenue − rider_cost − packaging_cost`  
  *(Variable costs: ₹7.00/order packaging; rider cost = ₹58 at 00:00–03:59, ₹42 at 04:00–05:59 & 22:00–23:59, ₹34 at 06:00–21:59 IST.)*
- **Fully Loaded Contribution Margin (CM):** `Variable CM − fixed_night_store_cost`  
  *(Fixed night cost = ₹2,300/store-night × 16 night-enabled stores × 56 nights = **₹2,060,800.00**, including zero-order store-nights — verified complete across all 896 store-nights.)*
- **Refund-Adjusted Sensitivity:** `0.22 × (GMV − refunded_GMV − discount) + delivery_fee − rider_cost − packaging_cost − fixed_night_store_cost`

---

## 3. Night vs Day Performance (Since Launch)

Over the 8 weeks since launch (**173,726** delivered orders, **₹95,121,024.41** Net GMV), night delivery accounts for **16.89%** of order volume (**29,343** orders) and **14.26%** of Net GMV (**₹13,561,155.98**), while daytime accounts for **83.11%** of orders (**144,383**) and **85.74%** of Net GMV (**₹81,559,868.43**).

| Unit Economics & SLA Line Item | Night (`n = 29,343`) | Day (`n = 144,383`) | Overall (`n = 173,726`) |
| --- | ---: | ---: | ---: |
| Gross AOV (GMV / order) | **₹475.08** | **₹575.30** | ₹558.37 |
| Net AOV (after refunds / order) | ₹462.16 | ₹564.89 | ₹547.53 |
| Avg Discount / Order | −₹10.84 | −₹11.73 | −₹11.58 |
| Goods Margin @ 22% (Gross Basis) | +₹102.13 | +₹123.99 | +₹120.30 |
| Avg Delivery Fee / Order | +₹11.58 | +₹15.00 | +₹14.42 |
| **Net Revenue / Order (Primary)** | **₹113.71** | **₹138.99** | **₹134.72** |
| Rider Cost / Order | −₹58.00 | −₹34.81 | −₹38.73 |
| Packaging Cost / Order | −₹7.00 | −₹7.00 | −₹7.00 |
| **Variable CM / Order (Excl. Store Cost)** | **+₹48.71** | **+₹97.17** | **+₹88.99** |
| Fixed Night Store Cost / Order | −₹70.23 | ₹0.00 | −₹11.86 |
| **Fully Loaded CM / Order (Primary)** | **−₹21.52** | **+₹97.17** | **+₹77.13** |
| **Total CM (₹, Primary)** | **−₹631,513.43** | **+₹14,030,313.76** | **+₹13,398,800.33** |
| *Refund-Adjusted CM / Order (Sensitivity)* | *−₹24.36* | *+₹94.88* | *+₹74.74* |
| *Refund-Adjusted Total CM (₹, Sensitivity)* | *−₹714,893.05* | *+₹13,699,481.55* | *+₹12,984,588.50* |

**Why Night Variable CM Is Half of Day CM (`+₹48.71` vs `+₹97.17`):**
1. **Lower basket size:** Night AOV is **₹100.22 lower** than day (₹475.08 vs ₹575.30), costing **₹21.86/order** in lower net goods margin after discount.
2. **Higher rider cost:** Night rider payouts average **₹58.00/order** vs **₹34.81/order** during daytime (**+₹23.19/order** cost disadvantage).
3. **Lower delivery fee capture:** Free delivery pulled night average fee down to **₹11.58/order** vs **₹15.00/order** during daytime (**−₹3.42/order**).

---

## 4. City-wise Financial Performance (Since Launch)

### Overall City Ranking (Net GMV & Combined Day + Night CM)

| Rank | City | Delivered Orders | Gross GMV (₹) | Refunded GMV (₹) | Net GMV (₹) | Combined CM Primary (₹) | Combined CM / Order |
| :-: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **1** | **Bengaluru** | 58,749 | 32,768,928.70 | 645,156.96 | **32,123,771.74** | **+4,703,279.64** | +₹80.06 |
| **2** | **Mumbai** | 53,326 | 29,750,190.00 | 586,162.51 | **29,164,027.49** | **+4,224,145.68** | +₹79.21 |
| **3** | **Gurugram** | 31,009 | 17,351,666.92 | 334,294.26 | **17,017,372.66** | **+2,250,422.17** | +₹72.57 |
| **4** | **Hyderabad** | 30,642 | 17,133,019.82 | 317,167.30 | **16,815,852.52** | **+2,220,952.83** | +₹72.48 |
| — | **Total** | **173,726** | **97,003,805.44** | **1,882,781.03** | **95,121,024.41** | **+13,398,800.33** | **+₹77.13** |

### Night-Only Profitability by City (4 Night-Enabled Stores / 224 Store-Nights / ₹515,200 Fixed Cost Each)

| City | Night Orders | Orders / Store-Night | Variable CM / Order | Fixed Cost / Order | Full CM / Order (Primary) | Full CM / Order (Ref-Adj) | Total Night CM (Primary) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Hyderabad** *(worst)* | 5,061 | 22.6 | **+₹49.65** | −₹101.80 | **−₹52.14** | −₹54.67 | **−₹263,896.17** |
| **Gurugram** | 5,239 | 23.4 | +₹47.68 | −₹98.34 | **−₹50.65** | −₹53.49 | **−₹265,379.95** |
| **Mumbai** | 8,973 | 40.1 | +₹48.01 | −₹57.42 | **−₹9.41** | −₹12.34 | **−₹84,421.58** |
| **Bengaluru** | 10,070 | 45.0 | +₹49.39 | −₹51.16 | **−₹1.77** | −₹4.69 | **−₹17,815.72** |

**Key CFO Insight:** Variable CM per night order is nearly identical across all 4 cities (**₹47.68–₹49.65**). Hyderabad actually has the **highest** variable CM per night order, yet the **worst** fully loaded CM (`−₹52.14/order`) strictly because its 4 night-enabled stores generate half the order volume of Bengaluru (**22.6** vs **45.0** orders/store-night). Note that Gurugram posts a slightly larger *total* night loss (`−₹265,379.95` vs `−₹263,896.17`) due to slightly higher volume.

---

## 5. Night Operations Profitability — Store-Level View

Across all **16 night-enabled stores** (`896` store-nights, `0` zero-order store-nights, fixed cost `₹128,800.00/store` over 56 nights):
- **Profitable stores:** **1 of 16** — `SBEN01` (Bengaluru): `2,588` orders (`46.2/night` vs `46.0/night` breakeven), **+₹636.62** total CM (**+₹0.25/order**).
- **Near-breakeven stores (Bengaluru):** `SBEN00` (−₹5,952.62), `SBEN02` (−₹6,855.60), `SBEN03` (−₹5,644.12) — running `44.1–44.9` orders/night vs `46.1–47.1` breakeven.
- **Moderate-loss stores (Mumbai):** `SMUM00–SMUM03` (−₹14,538.25 to −₹26,060.90) — running `38.7–41.3` orders/night vs `46.5–50.3` breakeven.
- **Severe-loss stores (Hyderabad & Gurugram):** All 8 stores (`SHYD00–03`, `SGUR00–03`) lose **−₹62,991.95 to −₹67,813.49 each** — running **22.1–23.9 orders/night**, roughly **50% below** their `45.4–50.2` breakeven requirement.

**Structural Breakeven Math (Observed Figures):**  
At the current blended night variable CM of **+₹48.71/order**, a night store needs **₹2,300 ÷ ₹48.71 = 47.2 orders/night** to break even. Under the `control` arm's ₹25 delivery fee (variable CM **+₹61.99/order**), the breakeven drops sharply to **₹2,300 ÷ ₹61.99 = 37.1 orders/night** — meaning **all 4 Bengaluru stores and all 4 Mumbai stores** already exceed that threshold!

---

## 6. Refund and Delivery Analysis

### Refund Performance (Since Launch, Parent-Order IST Classification)
- **Night refund rate (GMV %):** **2.72%** (`₹378,998.28 / ₹13,940,154.26`) — **50% higher** than Day (**1.81%**, `₹1,503,782.75 / ₹83,063,651.18`).
- **Order-count refund rate:** **4.62%** Night (`1,357` orders) vs **2.99%** Day (`4,320` orders).
- **City night refund rates (GMV %):** Mumbai `2.82%`, Bengaluru `2.78%`, Gurugram `2.73%`, Hyderabad `2.40%`.
- **Full vs partial (all 16 weeks, `10,005` unique refunds):** **66 full refunds** (0.66%) and **9,939 partial refunds** (99.34%).
- **Margin impact:** Deducting refunded GMV from the 22% margin base reduces night CM by **−₹2.84/order** (`−₹83,379.62` over 8 weeks) and day CM by **−₹2.29/order** (`−₹330,832.20` over 8 weeks).

### Delivery Performance & The On-Time % Paradox
| Metric | Night (`00:00–03:59 IST`) | Day (`04:00–23:59 IST`) | Interpretation |
| --- | ---: | ---: | --- |
| On-Time % (`delivered ≤ promised`) | **80.31%** (`23,566/29,343`) | **66.58%** (`96,136/144,383`) | Night looks +13.73 pp better |
| Strict On-Time % (`delivered < promised`) | 71.66% | 55.62% | Same directional pattern |
| Avg Delivered Time | **12.51 min** | **9.12 min** | Night is **3.39 min slower** |
| Promised SLA Window | **15.0 min** | **10.0 min** | Night has a **50% longer** buffer |

> **Governance Warning:** Do not cite night's 80.31% on-time rate as evidence of superior night execution. Night orders take 37% longer to deliver than day orders (12.51m vs 9.12m); the higher SLA compliance stems solely from the softer 15-minute promise.

---

## 7. Free Delivery Experiment Results (`n = 42,000` Assigned Users)

### Randomization & Integrity Checks (All Passed)
- **Sample Ratio Mismatch (SRM):** `21,098` (`50.233%`) `free_delivery` vs `20,902` (`49.767%`) `control` (`χ² = 0.9147`, `p = 0.3389`) → **Balanced.**
- **Pre-Launch Balance (W1–W8 orders/user):** `3.4076` vs `3.4141` (`diff = −0.0065`, `p = 0.8257`) → **No bias.**
- **Day Spillover Check (post-launch day orders/user):** `3.4539` vs `3.4213` (`diff = +0.0326`, `p = 0.2752`) → **No cannibalization or halo.**
- **Treatment Fidelity:** `100.0%` of `free_delivery` night orders paid `₹0.00` delivery fee (`15,754`); `100.0%` of `control` night orders paid `₹25.00` (`13,589`).

### Experimental Metrics — Statistically Significant vs Non-Significant

| Metric | `free_delivery` | `control` | Difference / Lift | 95% CI | Test Stat & p-value | Significant (α=0.05)? |
| --- | ---: | ---: | ---: | --- | --- | :---: |
| **Night Orders / Assigned User** | **0.7467** | **0.6501** | **+0.0966 (+14.85%)** | Lift `[+9.99%, +19.72%]` | `t = 6.39`, `p = 1.644×10⁻¹⁰` | **YES (Positive)** |
| **Night Conversion Rate (≥1 order)** | 21.53% (`4,542`) | 21.18% (`4,426`) | +0.35 pp (+1.67% rel.) | `[−0.43, +1.14] pp` | `z = 0.88`, **`p = 0.3773`** | **NO** |
| **Night AOV (Gross GMV / Order)** | ₹475.54 | ₹474.54 | +₹0.99 | `[−₹4.19, +₹6.18]` | `t = 0.38`, `p = 0.7072` | **NO** |
| **Variable Night CM / Assigned User (Primary)** | **₹27.82** | **₹40.30** | **−₹12.48 (−30.96%)** | `[−₹14.16, −₹10.80]` | `t = −14.57`, **`p = 4.114×10⁻⁴⁸`** | **YES (Negative)** |
| **Variable Night CM / Assigned User (Ref-Adj)** | ₹25.71 | ₹38.44 | −₹12.73 (−33.13%) | `[−₹14.35, −₹11.12]` | `t = −15.48`, `p = 5.048×10⁻⁵⁴` | **YES (Negative)** |
| Variable Night CM / Order *(excl. store cost)* | +₹37.26 | +₹61.99 | −₹24.73 / order | — | — | Descriptive |
| Fully Loaded Night CM / Order *(incl. ₹70.23)* | −₹32.97 | −₹8.25 | −₹24.73 / order | — | — | Descriptive |
| Night Refund Rate (GMV %) | 2.70% | 2.73% | −0.03 pp | — | — | Descriptive |

**Economic Interpretation:** Free delivery succeeded as a **frequency lever** on existing night buyers (consistent with the **85.72% night repeat rate**), **not** as an acquisition or basket-size lever. Subsidizing ₹25 on **every** night order eroded **−₹12.48 per assigned user** — a **−₹263,248** observed variable CM deficit across the 21,098 treatment users relative to control's per-user rate.

---

## 8. Key Business Risks

1. **Fixed-Cost Drag from Low Store-Night Density:** At ₹2,300/store-night across 16 stores, fixed costs total **₹2,060,800.00 per 8 weeks**. Expanding into new cities or stores before exceeding ~37–47 orders/store-night will scale losses linearly.
2. **Blanket Subsidy Cannibalization:** With **85.72%** repeat share among night buyers, unconditional fee waivers primarily subsidize orders that repeat customers would already place at ₹25.
3. **Refund Leakage:** Night refunds are **50% higher than day** on GMV (2.72% vs 1.81%) and **55% higher** on order count (4.62% vs 2.99%), eroding margins by an extra **₹2.84/order** under refund-adjusted accounting.
4. **SLA Complacency:** Relying on the 15-minute night promise hides a 3.39-minute average speed gap vs daytime (`12.51m` vs `9.12m`).
5. **Margin & Data Governance Risk:** Uncleaned raw data contained 102,224 UTC timestamps, 3,702 format-masked duplicates, 900 test orders, and +6 hr refund timestamp shifts — ongoing automated pipeline checks are required to prevent future reporting errors.

---

## 9. Strategic Recommendations (Evidence-Backed)

| Priority | Strategic Area | Concrete Action | Evidence Base |
| :-: | --- | --- | --- |
| **P0** | **Free Delivery Policy** | **Discontinue unconditional free night delivery** immediately; restore the ₹25 delivery fee. Any future waiver must be gated (e.g., high-AOV basket threshold or strictly first-time night users). | Treatment destroyed **−₹12.48 var. CM/user** (`p = 4.11×10⁻⁴⁸`) with no conversion lift (`p = 0.3773`) or AOV lift (`p = 0.7072`). |
| **P0** | **Night Expansion** | **Freeze all night-store expansion** until existing cities sustain profitable store-night economics under the restored fee structure. | **15 of 16** night-enabled stores are currently loss-making (`−₹631,513.43` total CM over 8 weeks). |
| **P1** | **Store-Level Cost Optimization** | Maintain 4 night hubs in Bengaluru & Mumbai; **evaluate consolidating Hyderabad and Gurugram from 4 to 2 night-enabled hubs** (subject to catchment/delivery-radius feasibility) to improve orders/store-night. | Hyd & Gur run at **22.6 & 23.4** orders/store-night — half of Bengaluru (**45.0**), carrying ₹98–₹102/order fixed cost despite ₹48–₹50 var. CM/order. |
| **P1** | **City-Specific Pricing & Delivery Fees** | Adopt **tiered/city-calibrated night delivery fees** (restore ₹25 baseline everywhere; pilot higher fees or minimum-order thresholds in low-density Hyderabad & Gurugram rather than blanket waivers). | Restoring ₹25 lifts control-arm variable CM to **+₹61.99/order**, cutting breakeven from **47.2 → 37.1 orders/store-night**. |
| **P2** | **Night Delivery Operational Efficiency** | Track **actual delivered minutes** alongside SLA %, optimize night rider scheduling during peak `00:00–02:00 IST` hours, and review late-night batching/handoff steps. | Night orders average **12.51m** vs **9.12m** day (masked by 15m vs 10m promise); rider cost is ₹58 vs ₹34.81/order. |
| **P2** | **Customer Retention & Basket Growth** | Shift focus from fee subsidies to **high-margin bundle/AOV nudges** (e.g., combo packs) targeting the highly engaged repeat base. | **85.72%** repeat rate (`5,631` users placed 3+ orders), while night AOV trails day by **₹100.22** (₹475.08 vs ₹575.30). |
| **P2** | **Refund Reduction Strategies** | Audit top late-night defect causes (missing/wrong items, cold-chain, packaging damage) focusing on the 99.34% partial-refund volume; tighten dark-store picking QA at night. | Night refund rate is **2.72%** vs **1.81%** day (**4.62%** vs **2.99%** of orders); Mumbai highest at 2.82%. |

---

## 10. Financial Impact & Expected Business Outcomes

No unverified future revenue or savings forecasts are invented. The figures below state **only exact observed benchmarks and mathematical breakeven thresholds** from the validated dataset:

- **Observed 8-week night loss (status quo mix):** **−₹631,513.43** primary (**−₹714,893.05** refund-adjusted).
- **Observed free-delivery variable CM erosion (treatment arm):** **−₹263,247.90** (`21,098 users × −₹12.4774/user`) vs control's per-user rate over 8 weeks.
- **Exact fixed-cost base per city (8 weeks):** **₹515,200.00** per city (`4 stores × 56 nights × ₹2,300`); **₹2,060,800.00** total.
- **Breakeven order thresholds (pure arithmetic, holding observed costs constant):**
  - At current blended variable CM (`+₹48.71/order`): **47.2 orders/store-night** required (only `SBEN01` at 46.2/night meets its store-specific 46.0 breakeven).
  - At `control` arm variable CM with ₹25 delivery fee (`+₹61.99/order`): **37.1 orders/store-night** required (**all 8 Bengaluru & Mumbai stores** already exceed 38.7 orders/night).
- **Note on elasticity:** Ending free delivery may cause some repeat orders to drop (up to the observed `+14.85%` lift magnitude in reverse); management should monitor weekly night order volume and CM/user post-rollout to confirm realized gains.

---

## 11. Final CFO Decision

1. **APPROVE — End unconditional free night delivery immediately** and restore the **₹25 delivery fee** across all night-enabled stores.
2. **APPROVE — Pause all night-delivery expansion** into additional stores or cities until store-night economics are sustainably positive on a fully loaded basis.
3. **DIRECT — Conduct a 2-week operational feasibility review** on consolidating Hyderabad and Gurugram from 4 to 2 night hubs (keeping Bengaluru and Mumbai at 4 hubs under the ₹25 fee).
4. **DIRECT — Launch targeted QA & AOV initiatives** addressing the **2.72%** night refund rate (50% above day) and the **₹100.22** night-vs-day AOV gap, with monthly CFO reporting built on the validated pipeline and interactive Streamlit dashboard (`http://localhost:8501`).

---

*Prepared from validated project outputs: `reports/business_analysis.md`, `reports/business_answers.csv`, `reports/business_analysis_results.json`, `reports/cleaning_report.md`, and `dashboard/README.md`. All 9 original dataset files remain untouched (SHA-256 verified).*
