# Zippto Night Owl — Project Structure & File Guide

## External Read-Only Original Dataset (Never Modified)
Located at `C:\Users\GAYATHRI\Downloads\Zippto_Night_Owl\` (9 files, all SHA-256 verified byte-for-byte unchanged):
- `orders.csv` — 340,249 raw order/refund rows (16 weeks, mixed UTC/IST, city variants, duplicates, tests)
- `customers.csv` — 42,000 customer master records
- `experiment_assignment.csv` — 42,000 free-delivery vs control assignments
- `stores.csv` — 28 stores (16 night-enabled, 12 day-only)
- `riders.csv` — 240 riders (60 per city)
- `cost_rider_by_hour.csv` — Hourly rider cost per order (IST hours 0–23)
- `cost_sheet.json` — Gross margin, packaging, and night store fixed cost rules
- `README.md` & `questions.md` — Competition dataset description and 12 business questions

---

## Project Workspace Tree (`C:\Users\GAYATHRI\Documents\Zippto_Night_Owl\`)

```text
Zippto_Night_Owl/
├── data_clean/                          # Validated, cleaned CSV datasets (Phase 2)
│   ├── orders_clean.csv                 # 316,981 deduplicated, non-test DELIVERED orders (IST)
│   ├── refunds_clean.csv                # 10,005 deduplicated -R refunds linked via parent_order_id
│   ├── orders_cancelled.csv             # 8,661 deduplicated, non-test CANCELLED orders
│   ├── removed_duplicates.csv           # 3,702 removed duplicate order_id rows with reason log
│   └── experiment_assignment_clean.csv  # 42,000 preserved experiment assignments
│
├── scripts/                             # Reproducible Python ETL, analysis, PDF & audit scripts
│   ├── clean_data.py                    # Read-only cleaning pipeline with conflict checks & SHA-256
│   ├── validate_clean_data.py           # 18 automated validation checks on data_clean/
│   ├── business_analysis.py             # Reproducible Q1–Q12 analysis + 12 reconciliation checks
│   ├── generate_cfo_pdf.py              # ReportLab corporate 4-page CFO PDF generator
│   ├── validate_cfo_memo.py             # MD <-> PDF parity, page count & hash verifier
│   └── final_project_audit.py           # Phase 5 project & submission package auditor
│
├── dashboard/                           # Interactive Streamlit + Plotly CFO Dashboard (Phase 3)
│   ├── .streamlit/config.toml           # Dark navy & light slate CFO theme configuration
│   ├── app.py                           # Main 8-section Streamlit app with city & date filters
│   ├── data_loader.py                   # Read-only cached loader, INR formatters, store P&L engine
│   ├── charts.py                        # Reusable CFO-styled Plotly visualizations
│   ├── validate_dashboard.py            # 24 automated KPI, filter, hygiene & AppTest checks
│   ├── requirements.txt                 # streamlit, pandas, plotly, numpy
│   └── README.md                        # Setup, run instructions, definitions & validation guide
│
├── reports/                             # Audit logs, analysis outputs, memos & project docs
│   ├── data_quality_audit.md            # Phase 1 complete raw-data inspection report
│   ├── cleaning_report.md               # Phase 2 before/after reconciliation & 18/18 checks
│   ├── cleaning_audit_log.json          # Machine-readable cleaning decisions & raw SHA-256 hashes
│   ├── removed_test_orders.csv          # 900 excluded unique test orders (audit archive)
│   ├── validation_results.json          # Machine-readable 18/18 cleaning validation output
│   ├── business_analysis.md             # Full Q1–Q12 report, P&L, experiment & 12/12 checks
│   ├── business_answers.csv             # Structured 12-question executive answer table
│   ├── business_analysis_results.json   # Full structured metrics, CIs, p-values & checks
│   ├── CFO_Executive_Memo.md            # Phase 4 executive CFO memo (Markdown)
│   ├── CFO_Executive_Memo.pdf           # Phase 4 corporate 4-page CFO memo (PDF)
│   ├── PROJECT_OVERVIEW.md              # Phase 5 complete project overview & findings
│   ├── PROJECT_STRUCTURE.md             # This file — workspace map & file guide
│   └── FINAL_SUBMISSION_CHECKLIST.md    # Phase 5 submission readiness checklist
│
└── submission/                          # Clean, self-contained submission package (no raw/customer CSVs)
    ├── README.md                        # Quick-start guide for reviewers & judges
    ├── executive_memo/                  # Final CFO memo (PDF + Markdown)
    ├── reports/                         # All final reports, Q1–Q12 answers & audit JSONs
    ├── dashboard/                       # Complete runnable Streamlit dashboard + instructions
    └── scripts/                         # All reproducible cleaning, analysis, PDF & audit scripts
```

## Key File Purposes
- **`scripts/clean_data.py` → `data_clean/`:** Lossless, deterministic cleaning with `created_at_raw` and `city_raw` preserved for auditability.
- **`scripts/business_analysis.py` → `reports/business_answers.csv` & `business_analysis_results.json`:** Single source of truth for all 12 answers, confidence intervals, p-values, and sensitivity analyses.
- **`dashboard/app.py`:** Launches the live interactive CFO dashboard (`streamlit run dashboard\app.py`, default URL `http://localhost:8501`).
- **`reports/CFO_Executive_Memo.pdf`:** Boardroom-ready 4-page executive decision memo ready for competition judging.
- **`submission/`:** Clean packaged copies excluding raw and customer-level order CSVs.
