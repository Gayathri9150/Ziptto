# 🦉 Zippto Night Owl — Are Late-Night Orders Making or Losing Money?

**Executive Verdict:** **NO — late-night orders (`00:00–03:59 IST`) lose −₹21.52 per order (−₹6,31,513.43 over 8 weeks)** on a fully loaded basis, and **15 of 16 night-enabled stores are loss-making**.  
However, core variable margin is **positive (+₹48.71/order)** — losses come from fixed night store overhead (`₹2,300/store-night`) on low-density cities (**Hyderabad −₹52.14/order**, **Gurugram −₹50.65/order**) and an unconditional free-delivery experiment whose **`+14.85%` pooled lift decayed from `+36.57%` (W9) to `−0.03%` (W16)** while losing **`−₹12.48` variable CM per assigned user** (`p = 4.11×10⁻⁴⁸`).

---

## Quick Links
- **📄 1-Page CFO Decision Memo (M6):** [`reports/CFO_Memo_1Page.pdf`](reports/CFO_Memo_1Page.pdf)
- **📘 Detailed 4-Page Executive Report:** [`reports/CFO_Executive_Memo.pdf`](reports/CFO_Executive_Memo.pdf)
- **🧮 All 12 Questions & Verified SQL Queries (M3):** [`sql/12_questions.sql`](sql/12_questions.sql) · [`reports/12_questions_answer_table.md`](reports/12_questions_answer_table.md)
- **🧹 Data Quality & Cleaning Audit (M1):** [`reports/cleaning_report.md`](reports/cleaning_report.md) *(18/18 checks passed)*
- **🤖 AI Judgment Log (M7):** [`reports/AI_JUDGMENT.md`](reports/AI_JUDGMENT.md)
- **⭐ Bonus Analyses (+30 pts):** [`reports/BONUS_ANALYSIS.md`](reports/BONUS_ANALYSIS.md) *(daytime habit check + 4-week forecast)*
- **📊 Interactive Streamlit Dashboard (M5):** `dashboard/app.py` *(31/31 automated checks passed)*

---

## Verified Headline Findings (All 12 Questions)

| Q# | Question | Verified Answer |
| :-: | --- | --- |
| 1 | Delivered orders after cleaning (all 16 weeks) | **316,981** |
| 2 | Net GMV by city since launch (ranked) | **#1 Bengaluru** ₹32,123,771.74 > **#2 Mumbai** ₹29,164,027.49 > **#3 Gurugram** ₹17,017,372.66 > **#4 Hyderabad** ₹16,815,852.52 |
| 3 | Night order share since launch (%) | **16.89%** (`29,343 / 173,726`) |
| 4 | AOV (GMV) night vs day since launch | **Night ₹475.08** · **Day ₹575.30** |
| 5 | On-time % (`delivered ≤ promised`) | **Night 80.31%** (12.51m vs 15m) · **Day 66.58%** (9.12m vs 10m) |
| 6 | Contribution margin / order (night vs day) | **Night −₹21.52** *(var +₹48.71, ref-adj −₹24.36)* · **Day +₹97.17** |
| 7 | City with most negative night CM / order | **Hyderabad (−₹52.14/order)** |
| 8 | Night repeat rate (2+ among 1+ buyers) | **85.72%** (`7,687 / 8,968`) |
| 9 | Refund rate (refunded GMV % of GMV) | **Night 2.72%** · **Day 1.81%** |
| 10 | Duplicate order rows removed | **3,702** (`3,685` non-test, `17` test) |
| 11 | Raw rows stamped in UTC | **102,224** (`30.04%` of raw `orders.csv`) |
| 12 | Free-delivery experiment orders/user & lift | **`free_delivery` 0.7467** vs **`control` 0.6501** · **+14.85%** *(W9 +36.6% → W16 −0.03% novelty decay!)* |

---

## Run the Dashboard Locally

```powershell
python -m pip install -r requirements.txt
streamlit run dashboard/app.py
```

## Validation Scorecard
- **Original 9 dataset files:** `9/9` SHA-256 unchanged
- **Data Cleaning (`scripts/validate_clean_data.py`):** `18/18 PASSED`
- **Business Analysis (`scripts/business_analysis.py`):** `12/12 PASSED`
- **SQL Verification (`scripts/run_sql_queries.py`):** `12/12 EXACT MATCH`
- **Streamlit Dashboard (`dashboard/validate_dashboard.py`):** `31/31 PASSED`
- **CFO Memo PDF (`scripts/validate_cfo_memo.py`):** `27/27 matched`
