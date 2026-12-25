# Zippto Night Owl — Data Cleaning & Validation Report

**Project:** Zippto Night Owl – Are late-night orders making or losing money?  
**Original Dataset Directory (Read-Only):** `C:\Users\GAYATHRI\Downloads\Zippto_Night_Owl`  
**Cleaned Output Directory:** `C:\Users\GAYATHRI\Documents\Zippto_Night_Owl\data_clean`  
**Scripts Executed:**
- [clean_data.py](file:///c:/Users/GAYATHRI/Documents/Zippto_Night_Owl/scripts/clean_data.py)
- [validate_clean_data.py](file:///c:/Users/GAYATHRI/Documents/Zippto_Night_Owl/scripts/validate_clean_data.py)

**Machine-Readable Logs:**
- [cleaning_audit_log.json](file:///c:/Users/GAYATHRI/Documents/Zippto_Night_Owl/reports/cleaning_audit_log.json)
- [validation_results.json](file:///c:/Users/GAYATHRI/Documents/Zippto_Night_Owl/reports/validation_results.json)
- [removed_test_orders.csv](file:///c:/Users/GAYATHRI/Documents/Zippto_Night_Owl/reports/removed_test_orders.csv) *(900 unique excluded test orders archived for audit)*

> [!IMPORTANT]
> **Original File Integrity Verified**  
> All **9 original files** in `C:\Users\GAYATHRI\Downloads\Zippto_Night_Owl` were SHA-256 hashed before cleaning, after cleaning, and again during independent validation. **0 mismatches** — every original file is byte-for-byte untouched.
>
> **Scope Compliance:** Final answers to the 12 business questions in `questions.md` have **not** been computed, and **no dashboard** has been created yet.

---

## 1. Before-and-After Row Count Reconciliation

### 1.1 `orders.csv` Reconciliation

| Stage / Output File | Rows | Share of Raw | Notes |
| --- | ---: | ---: | --- |
| **Raw input:** `orders.csv` | **340,249** | 100.00% | 336,547 unique `order_id`s + 3,702 duplicate rows |
| → `data_clean/orders_clean.csv` | **316,981** | 93.16% | Deduplicated, non-test, `DELIVERED` orders only |
| → `data_clean/refunds_clean.csv` | **10,005** | 2.94% | Deduplicated, non-test, `REFUNDED` (`-R`) rows linked to parents |
| → `data_clean/orders_cancelled.csv` | **8,661** | 2.55% | Deduplicated, non-test, `CANCELLED` orders (archived separately) |
| → `reports/removed_test_orders.csv` | **900** | 0.26% | Unique test orders excluded (`DELIVERED`: 870, `CANCELLED`: 30) |
| → `data_clean/removed_duplicates.csv` | **3,702** | 1.09% | All duplicate `order_id` rows removed (`False`: 3,685, `True`: 17) |
| **Total Reconciled** | **340,249** | **100.00%** | **Exact match (`PASS`)** |

### 1.2 `experiment_assignment.csv` Reconciliation

| File | Rows | `control` | `free_delivery` | Notes |
| --- | ---: | ---: | ---: | --- |
| Raw `experiment_assignment.csv` | **42,000** | 20,902 | 21,098 | All assigned `2026-09-28` |
| `data_clean/experiment_assignment_clean.csv` | **42,000** | 20,902 | 21,098 | Preserved identically (1:1 with `customers.csv`) |

### 1.3 Raw vs Unique Counts by Original Status

| Status | Raw Rows | Duplicate Rows Removed | Unique Rows | Test Rows Excluded (Unique) | Final Clean Rows | Target File |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `DELIVERED` | 321,328 | 3,477 | 317,851 | 870 | **316,981** | `data_clean/orders_clean.csv` |
| `REFUNDED` | 10,128 | 123 | 10,005 | 0 | **10,005** | `data_clean/refunds_clean.csv` |
| `CANCELLED` | 8,793 | 102 | 8,691 | 30 | **8,661** | `data_clean/orders_cancelled.csv` |
| **Total** | **340,249** | **3,702** | **336,547** | **900** | **335,647** | |

---

## 2. Cleaning Transformations & Audit Decisions Applied

1. **City Name Standardization (Before Deduplication)**
   - **102,359 raw rows** standardized (including **20,665 rows** with trailing spaces).
   - Original value retained in `city_raw` (or `refund_city_raw`); standardized value stored in `city`.
   - Exact mappings applied:

     | Raw City String | Standardized City | Raw Rows Updated |
     | --- | --- | ---: |
     | `'BLR'` | `Bengaluru` | 11,501 |
     | `'Bangalore'` | `Bengaluru` | 11,578 |
     | `'bengaluru '` | `Bengaluru` | 11,624 |
     | `'Bombay'` | `Mumbai` | 15,687 |
     | `'mumbai'` | `Mumbai` | 15,577 |
     | `'Gurgaon'` | `Gurugram` | 9,228 |
     | `'gurugram'` | `Gurugram` | 9,088 |
     | `'Hyd'` | `Hyderabad` | 9,035 |
     | `'hyderabad '` | `Hyderabad` | 9,041 |
     | **Total updated** | | **102,359** |

2. **UTC → IST Timestamp Conversion**
   - **`legacy_pos` (`YYYY-MM-DDTHH:MM:SSZ`):** **102,224 raw rows** parsed as UTC and shifted `+05:30` to IST (`was_utc_converted = True`).
   - **`app` (`YYYY-MM-DD HH:MM:SS`):** **238,025 raw rows** kept directly as IST (`was_utc_converted = False`).
   - Original timestamp string preserved in `created_at_raw` (or `refund_created_at_raw`).
   - Derived helper columns: `order_date_ist`, `order_hour_ist` (`0–23`), `is_night` (`hour in {0,1,2,3}`), `is_since_launch` (`>= 2026-09-28 00:00:00 IST`).

3. **Strict Conflict-Checked Deduplication by `order_id`**
   - Verified **0 conflicts** across all 13 business fields (`customer_id`, `store_id`, `rider_id`, `city`, `created_at_ist`, `status`, `gmv`, `discount`, `delivery_fee`, `promo_code`, `promised_minutes`, `delivered_minutes`, `is_test`) on all **336,547** unique `order_id`s.
   - Deterministic keeper rule: prefer `source_system == 'app'`, then canonical `city_raw == city`, then first seen row.
   - All **3,702** removed duplicate rows logged in `data_clean/removed_duplicates.csv` with `duplicate_reason` and keeper details:
     - `exact_identical`: **1,133**
     - `city_spelling`: **1,022**
     - `source_tz_diff`: **775**
     - `city_spelling+source_tz_diff`: **772**
     - By `status`: `DELIVERED` **3,477** | `REFUNDED` **123** | `CANCELLED` **102**
     - By `is_test`: `False` **3,685** | `True` **17**

4. **Refund Linkage & Parent IST Inheritance**
   - Deduplicated all `-R` refund rows (**10,005** unique).
   - Stripped `-R` suffix to create `parent_order_id`. All **10,005 / 10,005** link cleanly to `DELIVERED`, non-test orders in `orders_clean.csv` (**0 orphans**).
   - Confirmed every refund's raw timestamp is **exactly `+21,600 s` (+6 hrs)** after its parent's IST timestamp.
   - Refunds inherit `parent_created_at_ist`, `order_date_ist`, `order_hour_ist`, `is_night`, `is_since_launch`, `city`, `customer_id`, `store_id`, and `rider_id` from the parent order. Original refund metadata (`refund_created_at_raw`, `refund_created_at_ist`, `refund_city_raw`, `refund_source_system`, `refund_offset_seconds`) is preserved.
   - Breakdown: **66** full refunds, **9,939** partial refunds.

5. **Test Order Removal**
   - Excluded all **900** unique test orders (`is_test = True`, `order_id` prefix `T`, `customer_id = C_TEST_QA`, `gmv = 1.00`): **870** `DELIVERED` and **30** `CANCELLED`. Archived in `reports/removed_test_orders.csv`.
   - Automatically resolved all **171** raw `discount > gmv` anomalies and the only unmatched customer ID (`C_TEST_QA`).

6. **Cancelled Orders & Experiment Table**
   - **8,661** unique non-test `CANCELLED` orders isolated in `data_clean/orders_cancelled.csv`.
   - All **42,000** experiment assignments preserved unchanged in `data_clean/experiment_assignment_clean.csv` (`control`: 20,902 | `free_delivery`: 21,098).
   - Empty `promo_code` values retained as blank strings (NULL-equivalent) representing no promo applied.

---

## 3. Output File Inventory & Sizes

| Location | File | Rows (excl. header) | Columns | Size (bytes) |
| --- | --- | ---: | ---: | ---: |
| `data_clean/` | `orders_clean.csv` | 316,981 | 22 | 54,367,339 |
| `data_clean/` | `refunds_clean.csv` | 10,005 | 28 | 2,227,710 |
| `data_clean/` | `orders_cancelled.csv` | 8,661 | 22 | 1,454,491 |
| `data_clean/` | `removed_duplicates.csv` | 3,702 | 23 | 760,794 |
| `data_clean/` | `experiment_assignment_clean.csv` | 42,000 | 3 | 1,302,630 |
| `reports/` | `removed_test_orders.csv` | 900 | 22 | 153,440 |

---

## 4. Automated Validation Results (**18 / 18 PASSED, 0 FAILED**)

| # | Category | Validation Check | Status | Result Detail |
| --- | --- | --- | :---: | --- |
| 1 | Duplicates | No duplicate `order_id`s in `orders_clean.csv` | **PASS** | 316,981 rows / 316,981 unique |
| 2 | Duplicates | No duplicate `refund_order_id`s in `refunds_clean.csv` | **PASS** | 10,005 rows / 10,005 unique |
| 3 | Duplicates | No duplicate `order_id`s in `orders_cancelled.csv` | **PASS** | 8,661 rows / 8,661 unique |
| 4 | Duplicates | No overlapping `order_id`s across clean, cancelled, refund, test | **PASS** | All pairwise intersections = `0` |
| 5 | Duplicates | At most one refund row per `parent_order_id` | **PASS** | 0 parents with >1 refund row |
| 6 | Refund Linkage | All refunds match a `DELIVERED` non-test parent in `orders_clean.csv` | **PASS** | `orphans=0`, `bad_parent_status=0` |
| 7 | Timestamps | All IST timestamps parse cleanly & match derived flags | **PASS** | `bad_ts=0`, `bad_ref_ts=0`, `bad_night_flag=0`, `bad_launch_flag=0` |
| 8 | Timestamps | Non-refund orders fall in 16-week IST window (`2026-08-03`–`2026-11-22`) | **PASS** | `out_of_range=0` |
| 9 | Timestamps | Zero real orders in `00:00–03:59 IST` pre-launch or at non-night stores | **PASS** | `pre_launch_night=0`, `non_night_store_night=0` |
| 10 | Timestamps | Refunds inherit exact parent IST timestamp/night/launch flags | **PASS** | `bad_ref_inherit=0`, `non_21600s_offset=0` |
| 11 | Cities | Only 4 canonical cities, no whitespace, 100% match across dims & parents | **PASS** | `invalid=0`, `dim_mismatch=0`, `refund_parent_mismatch=0` |
| 12 | Foreign Keys | Zero invalid FKs (`customer`, `experiment`, `store`, `rider`, `hour`) | **PASS** | All invalid FK counts = `0` |
| 13 | Experiment | `experiment_assignment_clean.csv` preserves all 42,000 rows & labels | **PASS** | Exact match to raw file (`control`: 20,902, `free_delivery`: 21,098) |
| 14 | Missing Values | No unexpected missing values across all cleaned tables | **PASS** | All unexpected missing counts = `0` |
| 15 | Refunds & Numerics | Refund amounts negative, `<= parent_gmv`, zero disc/fee, parent match | **PASS** | `bad_ref_amt=0`, `bad_ref_fields=0` |
| 16 | Refunds & Numerics | Order numerics valid (`gmv>0`, `0<=disc<=gmv`, valid fees/min), zero tests | **PASS** | `bad_num_oc=0`, `leaked_test_rows=0` |
| 17 | Reconciliation | Exact row sum equals raw `orders.csv` | **PASS** | `316,981 + 10,005 + 8,661 + 900 + 3,702 = 340,249` |
| 18 | Original Integrity | All 9 original files byte-for-byte unchanged (SHA-256 verified) | **PASS** | `checked=9`, `mismatches=[]` |

---

## 5. Original Files SHA-256 Checksums (Verified Unchanged)

| Original File | Size (bytes) | SHA-256 (first 16 hex chars) | Verified |
| --- | ---: | --- | :---: |
| `orders.csv` | 36,922,116 | `edc4f4fe34450a06` | Unchanged |
| `customers.csv` | 1,172,579 | `27f8a912c8571584` | Unchanged |
| `experiment_assignment.csv` | 1,260,629 | `93f293de82d980d7` | Unchanged |
| `riders.csv` | 4,094 | `08f1467ad0ae74eb` | Unchanged |
| `stores.csv` | 628 | `1cb786716e2d85a6` | Unchanged |
| `cost_rider_by_hour.csv` | 208 | `4f8ba6517b8b0ee5` | Unchanged |
| `cost_sheet.json` | 324 | `fc6edd8559a59e51` | Unchanged |
| `questions.md` | 1,811 | `182127572eda790d` | Unchanged |
| `README.md` | 810 | `a26302af0458a483` | Unchanged |

*(Full 64-character SHA-256 hashes are stored in `reports/cleaning_audit_log.json`.)*
