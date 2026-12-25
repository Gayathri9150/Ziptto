# CFO DECISION MEMO — ZIPPTO NIGHT OWL (1 PAGE)

**TO:** Chief Financial Officer, Zippto &nbsp;|&nbsp; **DATE:** 25 December 2026 &nbsp;|&nbsp; **PERIOD:** 28 Sep – 22 Nov 2026 (56 Nights / 8 Weeks)  
**SUBJECT:** Late-Night Delivery Profitability & Free-Delivery Experiment Decision

---

## DECISION
**End unconditional free night delivery immediately, restore the ₹25 delivery fee across all 16 night-enabled stores, freeze night expansion, and review consolidating Hyderabad & Gurugram from 4 → 2 night hubs.**

---

## THREE PIECES OF EVIDENCE

### 1. Night Orders Lose Money on a Fully Loaded Basis (Fixed-Cost Density Problem)
- Across **29,343** night orders (`16.89%` share of `173,726` post-launch orders; `316,981` delivered across all 16 weeks; Net GMV `₹95,121,024.41`), night earns **+₹48.71/order** in *variable* CM (`₹113.71` net revenue − `₹58.00` rider − `₹7.00` packaging), **but loses −₹21.52/order fully loaded** (**−₹631,513.43** total; refund-adjusted: **−₹24.36/order**) because fixed night store overhead (`16 × 56 × ₹2,300 = ₹2,060,800`) adds **₹70.23/order**.
- **Daytime earns +₹97.17/order** (`+₹14,030,313.76` total). Every hour band from `06:00–23:59` is strongly profitable (`+₹90.02` to `+₹98.88/order`); both night bands lose money (`00–01`: **−₹21.49**, `02–03`: **−₹21.60**).
- **15 of 16 night-enabled stores lose money** (only `SBEN01` is profitable at `+₹636.62`). Variable CM is nearly identical across all 4 cities (`₹47.68–₹49.65/order`), proving **Hyderabad (`−₹52.14/order`, 22.6 orders/store-night)** and **Gurugram (`−₹50.65/order`, 23.4/store-night)** lose purely on density vs **Mumbai (`−₹9.41`, 40.1/night)** and **Bengaluru (`−₹1.77`, 45.0/night)**.

### 2. Free Delivery Destroyed Margin *and* Collapsed to Zero Lift (Novelty Effect!)
- Across all **42,000 assigned users** (`21,098` free delivery vs `20,902` control; SRM `p = 0.3389`, pre-launch balance `p = 0.8257`, no day spillover `p = 0.2752`), pooled 8-week lift was **+14.85%** (`0.7467` vs `0.6501` orders/user, `p = 1.644×10⁻¹⁰`).
- **Critical novelty decay:** Weekly lift fell from **+36.57% (W9)** to **+27.19% (W10)**, **+12.05% (W11)**, **+7.47% (W15, NS)**, and **−0.03% in Week 16 (zero lift!)** — decaying **`−4.26 pp/week`** (`t = −5.13`).
- Meanwhile, **conversion did NOT move** (`21.53%` vs `21.18%`, **`p = 0.3773`**, NS), **AOV did NOT move** (`₹475.54` vs `₹474.54`, **`p = 0.7072`**, NS), and **variable CM plunged −₹12.48 per assigned user** (`₹27.82` vs `₹40.30`, **`p = 4.114×10⁻⁴⁸`**; **`−₹263,247.90`** total deficit, worsening from `−₹0.77/user` in W9 to `−₹2.17/user` in W16).

### 3. Operational Economics Favor Pricing Discipline Over Subsidies
- With the **₹25 control fee**, night variable CM rises from **+₹48.71 → +₹61.99/order**, dropping store breakeven from **47.2 → 37.1 orders/store-night** — a mark **all 8 Bengaluru and Mumbai stores already clear** (`38.7–46.2/night`).
- Night has strong repeat habit (**85.72%** repeat rate; `7,687 / 8,968`), so blanket waivers subsidize repeat buyers rather than acquiring new ones. Night refunds run **50% higher than day** (`2.72%` vs `1.81%` GMV; `4.62%` vs `2.99%` orders), and night's `80.31%` on-time rate masks **3.39 min slower delivery** (`12.51m / 15m promise` vs `9.12m / 10m promise` day).

---

## KEY RISKS & NEXT ACTIONS
- **Fixed-cost scaling risk:** Adding night stores before exceeding `~37–47` orders/store-night multiplies the `₹20.61 L / 8-week` overhead drag.
- **Elasticity risk on fee rollback:** Monitor weekly night orders and CM/user after restoring ₹25 (though W16 shows lift already faded to `−0.03%`).
- **Refund & SLA blind-spot risk:** Target the `2.72%` night refund rate (`99.34%` partial) via picking QA and track raw delivery minutes alongside SLA %.
- **Data governance risk:** Automated checks must keep catching UTC/IST mixing (`102,224` rows), format-masked duplicates (`3,702` rows), test rows (`900` unique), and `+6 hr` refund timestamp shifts.
