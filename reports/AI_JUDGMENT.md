# AI Judgment Log — Zippto Night Owl (M7)

This document records honestly **where AI helped**, **how every output was independently verified**, and **specific places where AI was wrong or initially missed an important issue** during this project.

---

## 1. Where AI Helped
- **Rapid read-only data profiling:** Wrote pure-Python inspection scripts (`inspect_datasets.py`, `deep_inspect.py`, `verify_edges.py`) covering 340,249 raw rows in seconds without silently coercing strings/missing values via pandas defaults.
- **Root-cause diagnosis of disguised duplicates:** Identified why standard `drop_duplicates()` caught only **1,133** rows while `order_id` deduplication uncovered **3,702** duplicates (1,022 city-spelling differences, 775 UTC/IST differences, 772 both), and proved `legacy_pos + 05:30 = app` to the exact second across all 1,547 cross-system pairs.
- **Reproducible ETL, SQL, and statistical testing:** Built `clean_data.py`, `validate_clean_data.py` (18 checks), `business_analysis.py` (12 checks), `sql/12_questions.sql` (12 SQLite-verified queries), Welch's t-tests, delta-method 95% lift CIs, SRM check, and the weekly novelty-effect regression (`W9–W16`).
- **Interactive dashboard & executive PDFs:** Accelerated building the 8-section dark-navy CFO Streamlit dashboard (`dashboard/app.py`), unit-economics waterfall, and ReportLab PDF generation (`CFO_Memo_1Page.pdf` and 4-page `CFO_Executive_Memo.pdf`).

---

## 2. How AI Outputs Were Verified (Never Trusted Blindly)
1. **Cryptographic immutability:** SHA-256 checksums of all **9 original dataset files** were recorded before cleaning and re-verified after every major phase (`0` mismatches).
2. **Independent validation scripts:**
   - Cleaning: `scripts/validate_clean_data.py` → **18/18 PASSED, 0 FAILED** (exact row reconciliation `316,981 + 10,005 + 8,661 + 900 + 3,702 = 340,249`).
   - Business analysis: `scripts/business_analysis.py` → **12/12 PASSED, 0 FAILED**.
   - Cross-engine verification: Every answer computed in Python was **independently re-run in SQLite** via `sql/12_questions.sql` → **12/12 exact match**.
   - Dashboard: `dashboard/validate_dashboard.py` checks every KPI, filter, zero-order store-night, zero test orders, zero double-counted refunds, and headless Streamlit `AppTest` rendering across all 8 sections.
3. **Visual inspection:** Rendered PDF pages as images (`read_file` page images) rather than assuming ReportLab output looked clean, catching layout, wrapping, font-weight, and pagination issues immediately.
4. **Domain sanity checks:** Checked pre-launch & non-night-store `00:00–03:59 IST` order counts (dropped to exact `0` after UTC→IST conversion) and verified `100%` of `discount > gmv` anomalies belonged to `is_test=True`.

---

## 3. Specific Places Where AI Was Wrong (Real Project Incidents)

### Incident 1 — **Wrong Refund Linkage Reported `9,882` "Orphan Refunds" (Analytical Logic Error)**
- **What AI did wrong:** In the first deep-inspection script, AI joined `REFUNDED` rows directly on raw `order_id`, trusting the summary note *"linked by `order_id`"* in `questions.md` without first inspecting refund ID formatting. That produced **`('orphan_refund_single_row', True): 9882`**, falsely making nearly all refunds look unlinked.
- **How it was caught & fixed:** Checking `order_id` regex patterns revealed **`ODDDDDDD-R: 10,128`**. Stripping the `-R` suffix linked **10,005 / 10,005 unique refunds (0 orphans)** cleanly to `DELIVERED` non-test parents — and uncovered the critical **+21,600 s (+6 hour) refund timestamp shift**.

### Incident 2 — **Missed the Weekly Novelty Effect in the Initial Experiment Readout (Scope Oversight)**
- **What AI did wrong:** The initial Phase 2.5 business analysis reported the pooled 8-week experiment lift (**`+14.85%`**, `p = 1.644×10⁻¹⁰`) without slicing week-by-week over Weeks 9–16. Reading only the pooled average could mislead executives into thinking the `+14.85%` lift is permanent.
- **How it was caught & fixed:** Checking against the official Round 2 rubric (*"check for a novelty effect over the weeks"*) triggered `scripts/extended_analysis.py`, revealing a dramatic decay (**`−4.26 pp/week`**, `t = −5.13`) from **`+36.57%` in W9** down to **`−0.03%` in W16** — reversing the interpretation of the lift entirely.

### Incident 3 — **Hardcoded Local Windows Path in Dashboard (`data_loader.py`)**
- **What AI did wrong:** Initially wrote `RAW_REF_DIR = r"C:\Users\GAYATHRI\Downloads\Zippto_Night_Owl"` inside `dashboard/data_loader.py`. It passed all local tests but **would crash immediately on Streamlit Community Cloud** (Linux, no access to local Downloads).
- **How it was caught & fixed:** Audited cloud deployment readiness; copied the 3 tiny reference files (~1.1 KB) into relative `reference/`, exported compact Parquet files (~9.8 MB total) into `dashboard/data/`, and updated `data_loader.py` to use only relative paths.

### Incident 4 — **PDF & Library Mistakes Caught by Execution and Visual Inspection**
- **4-page memo vs 1-page requirement:** Initially delivered only a 4-page CFO memo (`CFO_Executive_Memo.pdf`); re-checking the official rubric (`M6: CFO memo (1 page)`) led to building a dedicated **1-page** `CFO_Memo_1Page.pdf` while keeping the 4-page PDF as the full report.
- **ReportLab bold font bug & pagination overflow:** Custom `SegoeUI` TTF fonts were registered without `pdfmetrics.registerFontFamily(...)`, so `<b>` tags rendered in regular weight, and tables spilled across 6/5 pages with an orphaned heading and single-character header wraps (`Ord/Store-Nigh\nt`, `Significant\n?`). Fixed via `registerFontFamily`, spacing tweaks, and `KeepTogether`, verified visually page-by-page.
- **Minor runtime bugs:** `min(disc_neg)` threw `ValueError` on an empty list (0 negative discounts existed); Streamlit 1.69 deprecated `use_container_width=True` (updated to `width="stretch"`).

---

## Key Lesson
AI accelerated implementation dramatically, **but human-guided verification and rubric checks caught the highest-stakes errors** — especially the `-R` refund linkage bug, the `+6 hr` refund timestamp offset, the collapsed Week 16 novelty lift, and the cloud-breaking Windows path. Never ship an AI-generated analysis or executive memo without inspecting raw patterns, slicing by time, running independent checks (e.g., SQL vs Python), and visually verifying every deliverable.
