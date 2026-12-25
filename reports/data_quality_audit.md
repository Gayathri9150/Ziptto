# Zippto Night Owl — Data Quality Audit Report

**Project:** Zippto Night Owl – Are late-night orders making or losing money?  
**Competition:** AccioJob India AI Open Round 2  
**Audit Stage:** Initial Read-Only Dataset Inspection (before data cleaning)  
**Dataset Version:** v1.1 (from `README.md`)  
**Original Dataset Location:** `C:\Users\GAYATHRI\Downloads\Zippto_Night_Owl` *(Note: the active project folder `C:\Users\GAYATHRI\Documents\Zippto_Night_Owl` was empty, so original files were inspected in place without copying, moving, or modifying them.)*  

> [!IMPORTANT]
> **Safety & Scope Compliance**
> - No original CSV, JSON, or Markdown files were modified, moved, overwritten, or deleted.
> - This report **does not** calculate final answers to the 12 business questions in `questions.md`.
> - No dashboard or cleaned dataset has been created yet.
> - All numbers below come directly from read-only Python inspection scripts executed against the raw files.

---

## 1. Context from `README.md` and `questions.md`

### What `README.md` tells us
- This is dataset **v1.1** for India AI Open, Round 2, Data Analyst (Build).
- `orders.csv` contains ~340,000 raw order rows over **16 weeks** starting **3 August 2026**, including promo codes, delivery fees, promised and delivered minutes, refunds (separate negative rows with status `REFUNDED`), and real-world data issues (duplicates, city spelling variations, mixed UTC/IST timestamps tied to `source_system`, and test orders).
- Dimension files: `customers.csv`, `stores.csv`, `riders.csv`.
- Experiment file: `experiment_assignment.csv` (`free_delivery` vs `control`).
- Cost files: `cost_sheet.json` and `cost_rider_by_hour.csv`.
- `v1.1` only added `README.md` and `questions.md`; the data files are unchanged from `v1`.

### Key Definitions from `questions.md`
These definitions will govern the analysis *after* data cleaning is approved:
- **Night order:** Placed between **00:00 and 04:00 IST** (hours `0, 1, 2, 3`). Everything else is **day**.
- **Since launch:** Orders placed on or after **28 September 2026, 00:00 IST** (night delivery launched in Week 9).
- **Cleaned data rules:** Delivered orders only; duplicates removed; test orders removed; city spellings standardized; timestamps converted to IST; refunds kept as separate negative rows linked to their order.
- **Cost inputs:** `cost_sheet.json` and `cost_rider_by_hour.csv`.
- **12 Business Questions:** Cover delivered order volume, net GMV by city, night order share, AOV, on-time delivery %, contribution margin per order (overall and by city, including empty store-nights), night repeat rate, refund rate, duplicate row count, raw UTC row count, and the free-delivery experiment lift. *(No final answers are computed in this audit.)*

---

## 2. File Inventory (Rows, Columns & Sizes)

All 6 CSV files and 1 JSON file were read completely with **0 malformed rows** (every CSV row has the exact expected number of columns).

| File | Format | Size (bytes) | Data Rows (excl. header) | Columns | Purpose |
| --- | --- | ---: | ---: | ---: | --- |
| `orders.csv` | CSV | 36,922,116 | **340,249** | **15** | Raw order & refund transactions (16 weeks) |
| `customers.csv` | CSV | 1,172,579 | **42,000** | **3** | Customer master table |
| `experiment_assignment.csv` | CSV | 1,260,629 | **42,000** | **3** | Free-delivery A/B test group assignments |
| `riders.csv` | CSV | 4,094 | **240** | **2** | Delivery rider master table |
| `stores.csv` | CSV | 628 | **28** | **3** | Store master table & night-enabled flag |
| `cost_rider_by_hour.csv` | CSV | 208 | **24** | **2** | Rider cost per order by hour of day (0–23) |
| `cost_sheet.json` | JSON | 324 | **4 keys** (flat object) | — | Gross margin, packaging & night store cost rules |

---

## 3. Column Names & Data Types

### 3.1 `orders.csv` (340,249 rows × 15 columns)

| Column | Raw Value Type(s) Observed | Recommended Clean Type | Sample Values | Notes |
| --- | --- | --- | --- | --- |
| `order_id` | string | string | `O0070731`, `O0306630-R`, `T0255645` | Three patterns: `O`+7 digits (329,204), `O`+7 digits+`-R` (10,128 refunds), `T`+7 digits (917 tests) |
| `customer_id` | string | string | `C035633`, `C_TEST_QA` | `C`+6 digits (339,332) or `C_TEST_QA` (917 test rows) |
| `store_id` | string | string | `SGUR06`, `SMUM04`, `SBEN04`, `SHYD00` | Matches `stores.csv` |
| `rider_id` | string | string | `RGUR039`, `RMUM037`, `RBEN045` | Matches `riders.csv` |
| `city` | string | string (standardized) | `'Bengaluru'`, `'bengaluru '`, `'BLR'`, `'Bombay'` | **13 raw spellings** incl. trailing spaces (Section 6) |
| `created_at` | string (mixed formats) | datetime (IST) | `'2026-08-24T13:17:47Z'`, `'2026-11-10 18:02:19'` | Mixed UTC (`Z`) and IST (naive) (Section 5) |
| `source_system` | string | categorical | `'app'`, `'legacy_pos'` | 100% aligned with timestamp format |
| `status` | string | categorical | `'DELIVERED'`, `'REFUNDED'`, `'CANCELLED'` | No other statuses present |
| `gmv` | float | float / decimal (INR) | `675.72`, `-369.65`, `1.0` | Positive for orders (`1.00` to `4,088.40`), negative for refunds (`-3,166.67` to `-24.55`), never `0` |
| `discount` | float | float / decimal (INR) | `0.0`, `60.96`, `75.0` | Range `0.00` to `75.00`; never negative |
| `delivery_fee` | float | float / decimal (INR) | `0.0`, `15.0`, `25.0` | Only three values exist: `0.0`, `15.0`, `25.0` |
| `promo_code` | string / empty | categorical / nullable | `''`, `'SAVE15'`, `'NIGHT15'` | Empty on 280,899 rows (no promo applied) |
| `promised_minutes` | int | int | `10`, `15` | Only two values: `10` (307,854 rows) and `15` (32,395 rows) |
| `delivered_minutes` | float / empty | float (nullable) | `8.0`, `13.0`, `''` | Empty on all `CANCELLED` & `REFUNDED` rows; populated `4.0` to `27.0` (p50=9, p95=15, p99=18) |
| `is_test` | boolean string (`True`/`False`) | boolean | `'False'`, `'True'` | Exact 1-to-1 match with `T`-prefix and `C_TEST_QA` |

### 3.2 `customers.csv` (42,000 rows × 3 columns)

| Column | Raw Type | Recommended Type | Range / Unique Values | Notes |
| --- | --- | --- | --- | --- |
| `customer_id` | string | string (PK) | 42,000 unique | All unique, no missing |
| `city` | string | categorical | `Bengaluru` (14,374), `Mumbai` (12,641), `Gurugram` (7,527), `Hyderabad` (7,458) | Clean spelling, no whitespace |
| `signup_date` | string (`YYYY-MM-DD`) | date | `2025-06-30` to `2026-08-03` | All orders occur on or after signup date |

### 3.3 `experiment_assignment.csv` (42,000 rows × 3 columns)

| Column | Raw Type | Recommended Type | Range / Unique Values | Notes |
| --- | --- | --- | --- | --- |
| `customer_id` | string | string (PK / FK) | 42,000 unique | Exact 1-to-1 match with `customers.csv` |
| `experiment_group` | string | categorical | `free_delivery` (21,098), `control` (20,902) | Roughly 50/50 split across all 4 cities |
| `assigned_at` | string (`YYYY-MM-DD`) | date | `'2026-09-28'` (all 42,000 rows) | Matches launch date |

Experiment balance by city:
- **Bengaluru:** `control` 7,119 / `free_delivery` 7,255
- **Mumbai:** `control` 6,254 / `free_delivery` 6,387
- **Gurugram:** `control` 3,798 / `free_delivery` 3,729
- **Hyderabad:** `control` 3,731 / `free_delivery` 3,727

### 3.4 `stores.csv` (28 rows × 3 columns)

| Column | Raw Type | Recommended Type | Values | Notes |
| --- | --- | --- | --- | --- |
| `store_id` | string | string (PK) | 28 unique (`SBEN00–06`, `SMUM00–06`, `SGUR00–06`, `SHYD00–06`) | 7 stores per city |
| `city` | string | categorical | `Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad` | Clean spelling |
| `night_enabled` | boolean string | boolean | `True` (16 stores: 4 per city), `False` (12 stores: 3 per city) | Stores `00–03` in each city are night-enabled; `04–06` are not |

### 3.5 `riders.csv` (240 rows × 2 columns)

| Column | Raw Type | Recommended Type | Values | Notes |
| --- | --- | --- | --- | --- |
| `rider_id` | string | string (PK) | 240 unique (`RBEN000–059`, `RMUM000–059`, `RGUR000–059`, `RHYD000–059`) | 60 riders per city |
| `city` | string | categorical | `Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad` | Clean spelling |

### 3.6 `cost_rider_by_hour.csv` (24 rows × 2 columns)

| Column | Raw Type | Recommended Type | Values | Notes |
| --- | --- | --- | --- | --- |
| `hour` | int | int (PK) | `0` to `23` (complete 24-hour coverage) | Hour of day (IST) |
| `rider_cost_per_order` | float | float (INR) | `34.0`, `42.0`, `58.0` | See Section 8 |

### 3.7 `cost_sheet.json` (4 keys)

| Key | JSON Type | Value |
| --- | --- | --- |
| `gross_margin_on_goods` | float | `0.22` |
| `packaging_cost_per_order` | float | `7.0` |
| `night_store_cost_per_store_per_night_inr` | float | `2300.0` |
| `notes` | string | `"Net revenue = 22% of (GMV - discount) + delivery fee. Night store cost applies to night-enabled stores for every night (00:00-04:00 IST) since launch, spread over that store-night's orders."` |

---

## 4. Missing Values & Duplicate Records

### 4.1 Missing Values Check
We checked for empty strings (`""`), whitespace-only strings, and literal placeholders (`null`, `none`, `nan`, `na`, `n/a`, `-`, `--`).

- **Dimension & cost tables** (`stores.csv`, `riders.csv`, `customers.csv`, `experiment_assignment.csv`, `cost_rider_by_hour.csv`): **0 missing values** and **0 leading/trailing whitespace issues** in any column.
- **`orders.csv`**: Only **2 columns** have missing values, and both are completely expected based on order type/status:
  - `promo_code`: **280,899 empty** (82.6%) — simply means no promo code was used (`discount = 0.0` on all 280,899 rows; the remaining 59,350 rows all have `promo_code` in `{'SAVE15', 'NIGHT15'}` and `discount > 0`).
  - `delivered_minutes`: **18,921 empty** — exact sum of `CANCELLED` (8,793) + `REFUNDED` (10,128). Every single `DELIVERED` row (321,328) has a valid numeric `delivered_minutes` between `4.0` and `27.0`.
  - No other columns in `orders.csv` have empty values or literal missing placeholders.
  - **Whitespace issue:** `orders.csv → city` has **20,665 rows** with trailing spaces (`'bengaluru '` and `'hyderabad '`).

### 4.2 Duplicate Records Check (Very Important Discovery!)
- **Dimension & cost tables:** **0 exact duplicates** and **0 duplicate keys**.
- **`orders.csv`:** Simply calling a standard `drop_duplicates()` across all columns would **miss most of the duplicates**! Here is why:

| Duplicate Check Type | Extra Duplicate Rows | Unique Keys Affected | Notes |
| --- | ---: | ---: | --- |
| **Exact full-row duplicates** (all 15 columns identical) | **1,133** | 1,133 | Only catches ~30.6% of duplicated orders |
| **Duplicate `order_id`s** (same `order_id` appearing twice) | **3,702** | 3,702 | Every duplicate `order_id` appears **at most twice** (never 3+) |

#### Why do the other 2,569 duplicate `order_id` rows look "different"?
Every single one of the **3,702** duplicate `order_id` pairs represents the **exact same order** (same customer, store, rider, status, GMV, discount, delivery fee, promo code, promised minutes, delivered minutes, and `is_test` — **0 numeric or status conflicts!**). They only differ in how city and/or timestamp were written:

| Difference Between the Two Copies | Duplicate Pairs | % of All 3,702 |
| --- | ---: | ---: |
| Identical in every column (`exact_identical`) | **1,133** | 30.6% |
| Differ only in `city` spelling / trailing space | **1,022** | 27.6% |
| Differ only in `created_at` & `source_system` (UTC vs IST representation of same instant) | **775** | 20.9% |
| Differ in both `city` spelling **and** `created_at`/`source_system` | **772** | 20.9% |
| **Total duplicate `order_id` pairs** | **3,702** | **100.0%** |

#### Breakdown of the 3,702 extra duplicate `order_id` rows by status & test flag:
- By `status`: `DELIVERED`: **3,477** | `REFUNDED`: **123** | `CANCELLED`: **102**
- By `is_test`: `False`: **3,685** | `True`: **17**
- Unique `order_id`s in raw file: **336,547** (`336,547 + 3,702 = 340,249` raw rows).

> [!WARNING]
> **Lesson for Cleaning:** You must **first** standardize `city` and convert timestamps to IST — or deduplicate explicitly by `order_id` — otherwise exact-row deduplication leaves **2,569** duplicate orders in the dataset and silently inflates order counts and revenue! Also note that **123** `-R` refund rows are duplicated and must be deduplicated too, otherwise refund amounts will be overstated.

*(Note: The final deduplication rule — and the exact duplicate count reported for Question 10 — will be confirmed after you approve the cleaning plan.)*

---

## 5. Timestamp Format Investigation (UTC vs IST Evidence)

We did **not** assume timezones from file descriptions alone. We tested the data directly using four independent checks.

### 5.1 Two Timestamp Formats — 100% Tied to `source_system`

| `source_system` | Timestamp Format Pattern | Raw Rows | Min Raw Timestamp | Max Raw Timestamp | Min if `Z` → IST (+05:30) | Max if `Z` → IST (+05:30) |
| --- | --- | ---: | --- | --- | --- | --- |
| **`legacy_pos`** | `YYYY-MM-DDTHH:MM:SSZ` | **102,224** | `2026-08-03T00:30:34Z` | `2026-11-22T23:33:47Z` | `2026-08-03 06:00:34` | `2026-11-23 05:03:47` |
| **`app`** | `YYYY-MM-DD HH:MM:SS` | **238,025** | `2026-08-03 06:00:31` | `2026-11-23 04:33:26` | `2026-08-03 06:00:31` | `2026-11-23 04:33:26` |
| **Total** | | **340,249** | | | | |

Every single `legacy_pos` row ends with `Z` (102,224 / 102,224), and every single `app` row has no timezone suffix (238,025 / 238,025).

### 5.2 Empirical Proof that `legacy_pos` = UTC and `app` = IST (+05:30)

1. **Direct Cross-System Duplicate Match (Strongest Proof):**  
   **1,547** duplicate `order_id` pairs (`775 + 772`) have one copy in `legacy_pos` (`Z`) and one copy in `app` (no suffix). In **100% of those 1,547 pairs**, adding **+5 hours 30 minutes** to the `legacy_pos` timestamp matches the `app` timestamp **to the exact second**.  
   - Example 1 (`O0043043`): `legacy_pos` `2026-08-21T11:29:37Z` + `05:30` = `2026-08-21 16:59:37` (`app`).
   - Example 2 (`O0120949`): `legacy_pos` `2026-09-17T03:54:06Z` + `05:30` = `2026-09-17 09:24:06` (`app`).

2. **Pre-Launch & Non-Night-Store Zero-Order Check (Excluding Refunds & Test Rows):**  
   - Before launch (`< 2026-09-28`), **raw** `legacy_pos` timestamps show **3,523** orders between `00:00–03:59` (`1,555` at non-night stores + `1,968` at night-enabled stores) — which looks impossible before night delivery existed!
   - After converting `legacy_pos` by `+05:30` to IST, **both** `app` and `legacy_pos` have **EXACTLY 0** real orders in `00:00–03:59 IST` before launch, and **EXACTLY 0** real orders in `00:00–03:59 IST` at `night_enabled = False` stores after launch!

   | Period & Store Type | Raw `legacy_pos` h00–03 | Converted `legacy_pos` (IST) h00–03 | `app` (IST) h00–03 |
   | --- | ---: | ---: | ---: |
   | Pre-launch, `night_enabled = False` | 1,555 | **0** | **0** |
   | Pre-launch, `night_enabled = True` | 1,968 | **0** | **0** |
   | Post-launch, `night_enabled = False` | 1,478 | **0** | **0** |
   | Post-launch, `night_enabled = True` | 1,953 | **9,209** | **21,387** |

3. **Exact 16-Week Operating Window Alignment:**  
   Once `legacy_pos` is converted to IST, real (non-refund, non-test, deduplicated) orders run from **Monday `2026-08-03 06:00:31 IST`** to **Sunday `2026-11-22 23:59:33 IST`** — **exactly 112 days (16 full Mon–Sun weeks)**, with no missing days. Store operating hours start sharply at `06:00 IST` (matching `cost_rider_by_hour.csv`, where daytime rate starts at hour `6`).
   - On `2026-09-28` (launch day), night orders appear in `00:00–03:59 IST` (**610** unique real orders), drop to **0** during `04:00–05:59 IST`, and resume at `06:00 IST`.

4. **All Rows on `2026-11-23` Are Refund Timestamps:**  
   The **36** rows dated `2026-11-23` (up to `05:03:47 IST`) are **all `-R` refund rows** linked to orders placed on Sunday evening `2026-11-22`.

### 5.3 Crucial Hidden Trap: Refund Timestamp Offset (+6 Hours)
Every single unique `-R` refund row (**10,005 / 10,005**) has its `created_at` stamped **exactly +6 hours (`21,600 seconds`) after** its parent order's `created_at`!
- Example: Parent `O0191471` placed at `2026-10-07 02:55:34 IST` (night) → Refund `O0191471-R` stamped `2026-10-07 08:55:34 IST` (looks like day!).
- Example: Parent `O0243036` placed at `2026-10-26 21:52:17 IST` (day) → Refund `O0243036-R` stamped `2026-10-27 03:52:17 IST` (looks like night!).

> [!CAUTION]
> **Critical Insight:** If you classify refunds as "night" vs "day" (or "since launch") using the **refund row's own `created_at`**, you will misclassify night refunds into daytime and late-evening refunds into nighttime! Refunds must be classified using their **parent order's IST timestamp**.

### 5.4 Other Date Columns
- `customers.csv → signup_date`: `YYYY-MM-DD`, `2025-06-30` to `2026-08-03`. **0 orders** occur before the customer's signup date.
- `experiment_assignment.csv → assigned_at`: `YYYY-MM-DD`, all 42,000 rows are `'2026-09-28'`.

---

## 6. Inconsistent City Names

The dimension tables (`customers.csv`, `stores.csv`, `riders.csv`) are completely clean and use only **4 canonical city names**: `Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad`.

However, `orders.csv` contains **13 distinct raw strings** (mixing capitalization, aliases, abbreviations, and trailing spaces):

| Canonical City | Raw String in `orders.csv` (quotes show spaces) | Raw Row Count | Issue Type |
| --- | --- | ---: | --- |
| **Bengaluru** *(115,003 total)* | `'Bengaluru'` | 80,300 | Standard |
| | `'bengaluru '` | 11,624 | Lowercase + trailing space |
| | `'Bangalore'` | 11,578 | Former city name |
| | `'BLR'` | 11,501 | Abbreviation |
| **Mumbai** *(104,103 total)* | `'Mumbai'` | 72,839 | Standard |
| | `'Bombay'` | 15,687 | Former city name |
| | `'mumbai'` | 15,577 | Lowercase |
| **Gurugram** *(60,956 total)* | `'Gurugram'` | 42,640 | Standard |
| | `'Gurgaon'` | 9,228 | Former city name |
| | `'gurugram'` | 9,088 | Lowercase |
| **Hyderabad** *(60,187 total)* | `'Hyderabad'` | 42,111 | Standard |
| | `'hyderabad '` | 9,041 | Lowercase + trailing space |
| | `'Hyd'` | 9,035 | Abbreviation |

- **Cross-table check:** After mapping those 13 spellings to the 4 canonical names, `orders.city` matches `stores.city`, `riders.city`, and `customers.city` on **100% of rows (0 mismatches)**! *(Test rows also follow the same 13 spellings.)*

---

## 7. Refunds, Cancelled Orders & Test Orders

### 7.1 Raw Status Breakdown (`orders.csv`)

| `status` | Raw Rows | Unique `order_id`s | Duplicate Rows | `is_test = True` | `delivered_minutes` | `gmv` Sign |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| `DELIVERED` | 321,328 | 317,851 | 3,477 | 886 raw | Always populated (`4.0–27.0`) | Positive (`1.00–4,088.40`) |
| `REFUNDED` | 10,128 | 10,005 | 123 | 0 | Always empty | Negative (`-3,166.67` to `-24.55`) |
| `CANCELLED` | 8,793 | 8,691 | 102 | 31 raw | Always empty | Positive (`1.00–3,243.64`) |
| **Total** | **340,249** | **336,547** | **3,702** | **917 raw** | | |

### 7.2 Refunds (`status = 'REFUNDED'`)
- **ID linking catch:** `questions.md` mentions refunds are *"linked by `order_id`"*, but in the actual file every refund row has **`-R` appended to the `order_id`** (e.g., refund `O0306630-R` links to parent order `O0306630`). Stripping `-R` produces **0 orphan refunds** — all **10,005** unique refunds match a parent order!
- **Parent status & test check:** 100% of parent orders (`10,005 / 10,005`) have `status = 'DELIVERED'` and `is_test = 'False'`. Zero refunds belong to `CANCELLED` or test orders.
- **Amount structure:** On every refund row, `discount = 0.0`, `delivery_fee = 0.0`, `promo_code = ''`, and `delivered_minutes = ''`. Only `gmv` is negative:
  - **Full refunds** (100% of parent GMV): **66** unique refunds.
  - **Partial refunds** (<100% of parent GMV): **9,939** unique refunds (`0–25%`: 723 | `25–50%`: 3,059 | `50–75%`: 3,159 | `75–99.9%`: 2,998).
- **Duplicate refunds:** **123** refund `order_id`s appear twice (42 exact, 31 city-only, 26 tz-only, 24 city+tz) and must be deduplicated!
- **Inconsistent copy fields vs parent:** Raw `city` differs from parent on **4,858** refunds (spelling/whitespace only — normalized city always matches) and `source_system` differs on **4,202** refunds.
- **Parent timestamp offset:** Every refund's `created_at` is **exactly +6 hours (`21,600 s`)** after its parent order (Section 5.3).

### 7.3 Cancelled Orders (`status = 'CANCELLED'`)
- **8,793 raw rows** (`8,691` unique `order_id`s, including `102` duplicate rows and `31` test rows).
- Always have positive `gmv` (`1.00–3,243.64`), empty `delivered_minutes`, and **no linked refund rows**.
- Occur across the full 16-week span (`2026-08-03` to `2026-11-22`).
- Per `questions.md`, only `DELIVERED` orders are analyzed — cancelled orders must be excluded.

### 7.4 Test Orders (`is_test = 'True'`)
- **917 raw rows** (**900** unique `order_id`s; **17** duplicate rows).
- **100% consistent signatures** (no hidden/unflagged test orders detected!):
  - `is_test == 'True'`: **917**
  - `order_id` starts with `'T'` (`TDDDDDDD`): **917**
  - `customer_id == 'C_TEST_QA'`: **917** (and this is the **only** `customer_id` missing from `customers.csv` and `experiment_assignment.csv`)
  - `gmv == 1.0`: **917** (no non-test order has `0 < gmv < 10`)
- Breakdown: `886` raw `DELIVERED` + `31` raw `CANCELLED`, `0` `REFUNDED`.
- **Explains `discount > gmv`:** All **171** rows in the entire dataset where `discount > gmv` are test orders (because a promo like `SAVE15` or `NIGHT15` applied a `₹75` discount to a `₹1` test order). Zero real orders have `discount > gmv`!

### 7.5 Promo Codes & Delivery Fees (Quick Audit Note)
- Only two promo codes exist: `SAVE15` (53,726 raw rows; discount up to 15% of GMV, capped at **₹75.00**) and `NIGHT15` (5,624 raw rows; discount up to 15% of GMV, capped at **₹75.00**).
- Delivery fee takes only three values: `₹0.00`, `₹15.00`, and `₹25.00`.

---

## 8. Cost Sheet & Rider Cost Explanation

From `cost_sheet.json` and `cost_rider_by_hour.csv`, here is how unit economics work in simple terms:

### 8.1 Revenue & Cost Rules (`cost_sheet.json`)
- **Gross margin on goods:** `22%` (`0.22`) of `(GMV − discount)`.
  - *In plain words:* For every ₹100 of goods sold after discount, Zippto earns ₹22 in product margin.
- **Delivery fee:** Added directly to Zippto's net revenue.
  - **Net revenue formula:** `0.22 × (GMV − discount) + delivery_fee`
- **Packaging cost:** `₹7.00` per order (variable cost).
- **Night store fixed cost:** `₹2,300.00` per night-enabled store per night (`00:00–04:00 IST`) since launch (`2026-09-28`), spread across that store-night's orders.
  - There are **16 night-enabled stores** (4 in each of the 4 cities) across **56 nights** (`2026-09-28` to `2026-11-22`) = **896 total store-nights**.
  - *Audit check:* Every one of those 896 store-nights has at least 1 delivered night order, so there are no zero-order store-nights missing from the orders table — though we will still build the full 896 store-night grid in cleaning/analysis to verify cleanly.

### 8.2 Rider Cost by Hour (`cost_rider_by_hour.csv`)

| IST Hour Window | Rider Cost per Order (INR) | Notes |
| --- | ---: | --- |
| `00:00 – 03:59` (hours `0, 1, 2, 3`) | **₹58.00** | Night delivery window |
| `04:00 – 05:59` (hours `4, 5`) | **₹42.00** | Early morning (no real orders occur here) |
| `06:00 – 21:59` (hours `6–21`) | **₹34.00** | Daytime operating window |
| `22:00 – 23:59` (hours `22, 23`) | **₹42.00** | Late evening window |

> [!NOTE]
> The hour used to join `cost_rider_by_hour.csv` **must** be the order's **IST hour** (after converting `legacy_pos` UTC timestamps by `+05:30`). Joining on raw UTC hours would apply the wrong rider cost to over 100,000 rows!

---

## 9. How the Datasets Are Related

```mermaid
erDiagram
    CUSTOMERS ||--|| EXPERIMENT_ASSIGNMENT : "customer_id (1:1)"
    CUSTOMERS ||--o{ ORDERS : "customer_id (1:N)"
    STORES ||--o{ ORDERS : "store_id (1:N)"
    RIDERS ||--o{ ORDERS : "rider_id (1:N)"
    ORDERS ||--o| ORDERS : "refund base order_id (strips -R)"
    COST_RIDER_BY_HOUR ||--o{ ORDERS : "IST hour (0-23)"
```

### Referential Integrity Summary

| Join Relationship | Match Status | Exceptions Found |
| --- | --- | --- |
| `customers.customer_id` ↔ `experiment_assignment.customer_id` | **100% exact 1:1** | 0 missing on either side (42,000 each) |
| `orders.customer_id` → `customers.customer_id` | **Clean after removing test rows** | 1 missing ID: `C_TEST_QA` (917 `is_test=True` rows) |
| `orders.customer_id` → `experiment_assignment.customer_id` | **Clean after removing test rows** | 1 missing ID: `C_TEST_QA` (917 `is_test=True` rows) |
| `orders.store_id` → `stores.store_id` | **100% match** | 0 missing |
| `orders.rider_id` → `riders.rider_id` | **100% match** | 0 missing |
| `orders` refund (`order_id` without `-R`) → parent `order_id` | **100% match** | 0 orphan refunds (all 10,005 link to `DELIVERED` non-test orders) |
| `orders.city` (standardized) ↔ `stores/riders/customers.city` | **100% match** | 0 mismatches across all 3 dimension tables |
| `orders` (IST hour) → `cost_rider_by_hour.hour` | **100% match** | All hours 0–23 covered |

---

## 10. Summary of Data Quality Issues & Proposed Cleaning Plan (Awaiting Approval)

| # | Issue Found | Severity | Proposed Fix for Cleaning Stage |
| --- | --- | --- | --- |
| 1 | Mixed UTC (`legacy_pos`, `Z`) and IST (`app`, naive) timestamps | High | Convert `legacy_pos` timestamps from UTC to IST (`+05:30`); keep `app` as IST; preserve raw timestamp column for audit |
| 2 | 3,702 duplicate `order_id` rows (only 1,133 caught by exact-row dedup) | High | Standardize city & timestamp first, then deduplicate strictly by `order_id` (0 numeric/status conflicts exist); keep separate flag for refunds |
| 3 | 13 raw city spellings incl. trailing spaces | Medium | Trim whitespace and map aliases/abbreviations (`BLR`, `Bangalore`, `Bombay`, `Gurgaon`, `Hyd`, lowercase variants) to the 4 canonical cities |
| 4 | 917 raw test rows (`is_test=True`, `T*`, `C_TEST_QA`, `gmv=1.0`) | High | Exclude all `is_test=True` rows from clean analysis tables |
| 5 | 10,128 raw `REFUNDED` rows using `-R` suffix & **+6 hour timestamp shift** | High | Deduplicate `-R` rows, strip `-R` to create `parent_order_id`, join to parent order to inherit parent IST timestamp, night/day flag, and canonical city |
| 6 | 8,793 raw `CANCELLED` rows (missing `delivered_minutes`) | Medium | Exclude from delivered-order analysis tables (keep archived separately if needed) |
| 7 | `promo_code` empty on non-promo rows | Low | Keep as NULL / `'NONE'` cleanly without dropping rows |
| 8 | Night store cost allocation & rider cost join | High | Derive IST hour for `cost_rider_by_hour.csv` join; verify full `16 × 56 = 896` store-night grid for fixed cost allocation |

**Next Step:** Please review these findings and confirm if you approve moving forward to the **data cleaning** step (saving cleaned tables into a separate folder such as `data_clean/` so original files remain untouched).
