# Zippto Night Owl — Interactive Business Dashboard

Executive CFO-style interactive analytics dashboard built with **Streamlit**, **Pandas**, and **Plotly** using only validated outputs from `data_clean/` and `reports/` (plus read-only reference files `stores.csv`, `cost_sheet.json`, and `cost_rider_by_hour.csv`).

## Project Safety
- Never modifies original dataset files in `C:\Users\GAYATHRI\Downloads\Zippto_Night_Owl`.
- Never modifies `data_clean/` or `reports/`.
- All dashboard code and configuration live inside `dashboard/`.

## Quick Start

```powershell
cd C:\Users\GAYATHRI\Documents\Zippto_Night_Owl
python -m pip install -r dashboard\requirements.txt
streamlit run dashboard\app.py
```

Default local URL: `http://localhost:8501`

## Dashboard Sections
1. **Executive Overview** — Headline KPIs, benchmark answer summary, weekly order trend, and key callouts.
2. **Night vs Day Performance** — Volume, GMV, AOV, on-time %, hourly demand curve, and unit economics comparison.
3. **City Performance** — Bengaluru, Mumbai, Gurugram, and Hyderabad ranking, Net GMV, Night CM, and city diagnostics.
4. **Night Profitability Analysis** — Waterfall P&L bridge, variable vs fully loaded CM, fixed store costs, and all 16 night-enabled store P&Ls.
5. **Refund Analysis** — GMV and order-count refund rates, night vs day comparison, full vs partial refund buckets, and weekly trend.
6. **Delivery Performance** — Average vs promised minutes, on-time % paradox, delivery-time distributions, and city/hour SLA view.
7. **Experiment Analysis** — Free Delivery vs Control (all 42,000 assigned users), conversion, orders/user, lift, 95% CIs, p-values, SRM/balance checks, AOV, and CM/user.
8. **Business Recommendations** — Data-backed executive action plan covering city winners/losers, free-delivery decision, operational levers, and financial risks.

## Verified Definitions
- **Night:** `00:00–03:59 IST` (hours `0, 1, 2, 3`). Everything else is **Day**.
- **Since launch:** `2026-09-28 00:00:00 IST` through `2026-11-22 23:59:59 IST` (56 nights / 8 weeks).
- **Orders:** Deduplicated, non-test, `DELIVERED` orders (`data_clean/orders_clean.csv`).
- **Refunds:** Linked via `parent_order_id` (`data_clean/refunds_clean.csv`), using parent's IST timestamp.
- **Net Revenue (primary):** `0.22 × (GMV − discount) + delivery_fee` (from `cost_sheet.json`). Refund-adjusted sensitivity is also displayed transparently where relevant.
- **Night store fixed cost:** `₹2,300` per night-enabled store per night across all 16 night-enabled stores (`896` store-nights since launch = `₹2,060,800`).
- **Experiment denominator:** All `42,000` assigned users (`free_delivery`: `21,098`, `control`: `20,902`).

## Validation
Run the headless automated dashboard verification suite:

```powershell
python dashboard\validate_dashboard.py
```
