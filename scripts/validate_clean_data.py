"""
Zippto Night Owl - Automated validation suite for cleaned datasets.

Reads the written CSVs in data_clean/ and the read-only raw/dimension files,
checks every required data-quality invariant, writes reports/validation_results.json,
and exits with code 1 if ANY critical validation fails.
"""

import csv
import hashlib
import json
import os
import sys
from collections import Counter
from datetime import datetime

RAW_DIR = r"C:\Users\GAYATHRI\Downloads\Zippto_Night_Owl"
PROJECT_DIR = r"C:\Users\GAYATHRI\Documents\Zippto_Night_Owl"
CLEAN_DIR = os.path.join(PROJECT_DIR, "data_clean")
REPORTS_DIR = os.path.join(PROJECT_DIR, "reports")

CANONICAL_CITIES = {"Bengaluru", "Mumbai", "Gurugram", "Hyderabad"}
LAUNCH_DT = datetime(2026, 9, 28, 0, 0, 0)
MISSING_LITERALS = {"null", "none", "nan", "na", "n/a", "-", "--"}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_csv(path):
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main():
    with open(
        os.path.join(REPORTS_DIR, "cleaning_audit_log.json"), "r", encoding="utf-8"
    ) as f:
        audit_log = json.load(f)

    # Load reference tables (read-only)
    customers = {r["customer_id"]: r for r in load_csv(os.path.join(RAW_DIR, "customers.csv"))}
    stores = {r["store_id"]: r for r in load_csv(os.path.join(RAW_DIR, "stores.csv"))}
    riders = {r["rider_id"]: r for r in load_csv(os.path.join(RAW_DIR, "riders.csv"))}
    rider_costs = {
        int(r["hour"]): float(r["rider_cost_per_order"])
        for r in load_csv(os.path.join(RAW_DIR, "cost_rider_by_hour.csv"))
    }
    raw_exp = load_csv(os.path.join(RAW_DIR, "experiment_assignment.csv"))

    # Load cleaned tables
    orders_clean = load_csv(os.path.join(CLEAN_DIR, "orders_clean.csv"))
    refunds_clean = load_csv(os.path.join(CLEAN_DIR, "refunds_clean.csv"))
    orders_cancelled = load_csv(os.path.join(CLEAN_DIR, "orders_cancelled.csv"))
    removed_dups = load_csv(os.path.join(CLEAN_DIR, "removed_duplicates.csv"))
    exp_clean = load_csv(os.path.join(CLEAN_DIR, "experiment_assignment_clean.csv"))
    removed_test = load_csv(os.path.join(REPORTS_DIR, "removed_test_orders.csv"))

    checks = []

    def record(name, category, passed, detail):
        checks.append(
            {
                "category": category,
                "check": name,
                "status": "PASS" if passed else "FAIL",
                "detail": detail,
            }
        )
        icon = "PASS" if passed else "FAIL"
        print(f"[{icon}] {category} | {name}: {detail}")

    # 1. Duplicate order IDs after cleaning
    oc_ids = [r["order_id"] for r in orders_clean]
    rc_ids = [r["refund_order_id"] for r in refunds_clean]
    cc_ids = [r["order_id"] for r in orders_cancelled]
    tc_ids = [r["order_id"] for r in removed_test]
    exp_ids = [r["customer_id"] for r in exp_clean]

    record(
        "No duplicate order_ids in orders_clean.csv",
        "Duplicates",
        len(oc_ids) == len(set(oc_ids)),
        f"{len(oc_ids):,} rows / {len(set(oc_ids)):,} unique",
    )
    record(
        "No duplicate refund_order_ids in refunds_clean.csv",
        "Duplicates",
        len(rc_ids) == len(set(rc_ids)),
        f"{len(rc_ids):,} rows / {len(set(rc_ids)):,} unique",
    )
    record(
        "No duplicate order_ids in orders_cancelled.csv",
        "Duplicates",
        len(cc_ids) == len(set(cc_ids)),
        f"{len(cc_ids):,} rows / {len(set(cc_ids)):,} unique",
    )
    overlap_oc_cc = len(set(oc_ids) & set(cc_ids))
    overlap_oc_rc = len(set(oc_ids) & set(rc_ids))
    overlap_oc_tc = len(set(oc_ids) & set(tc_ids))
    record(
        "No overlapping order_ids across clean, cancelled, refund, and test sets",
        "Duplicates",
        overlap_oc_cc == 0 and overlap_oc_rc == 0 and overlap_oc_tc == 0,
        f"clean∩cancelled={overlap_oc_cc}, clean∩refund={overlap_oc_rc}, clean∩test={overlap_oc_tc}",
    )
    dup_parent_refunds = sum(
        1 for _, c in Counter(r["parent_order_id"] for r in refunds_clean).items() if c > 1
    )
    record(
        "At most one refund row per parent_order_id",
        "Duplicates",
        dup_parent_refunds == 0,
        f"{dup_parent_refunds} parents with >1 refund row",
    )

    # 2. Unmatched refund parent IDs
    oc_map = {r["order_id"]: r for r in orders_clean}
    orphan_refs = [r["refund_order_id"] for r in refunds_clean if r["parent_order_id"] not in oc_map]
    bad_parent_refs = [
        r["refund_order_id"]
        for r in refunds_clean
        if r["parent_order_id"] in oc_map
        and (
            oc_map[r["parent_order_id"]]["status"] != "DELIVERED"
            or oc_map[r["parent_order_id"]]["is_test"] != "False"
        )
    ]
    record(
        "All refunds match a DELIVERED non-test parent_order_id in orders_clean.csv",
        "Refund Linkage",
        len(orphan_refs) == 0 and len(bad_parent_refs) == 0,
        f"orphans={len(orphan_refs)}, bad_parent_status={len(bad_parent_refs)}",
    )

    # 3. Invalid timestamps & timezone/night-window integrity
    bad_ts = 0
    pre_launch_night = 0
    non_night_store_night = 0
    bad_night_flag = 0
    bad_launch_flag = 0
    bad_date_range = 0
    for dataset_name, rows, ts_col in [
        ("orders_clean", orders_clean, "created_at_ist"),
        ("orders_cancelled", orders_cancelled, "created_at_ist"),
    ]:
        for r in rows:
            try:
                dt = datetime.strptime(r[ts_col], "%Y-%m-%d %H:%M:%S")
            except ValueError:
                bad_ts += 1
                continue
            if dt.strftime("%Y-%m-%d") != r["order_date_ist"] or dt.hour != int(r["order_hour_ist"]):
                bad_ts += 1
            if (0 <= dt.hour < 4) != (r["is_night"] == "True"):
                bad_night_flag += 1
            if (dt >= LAUNCH_DT) != (r["is_since_launch"] == "True"):
                bad_launch_flag += 1
            if dt < datetime(2026, 8, 3, 0, 0, 0) or dt >= datetime(2026, 11, 23, 0, 0, 0):
                bad_date_range += 1
            if dt < LAUNCH_DT and 0 <= dt.hour < 4:
                pre_launch_night += 1
            if stores[r["store_id"]]["night_enabled"] == "False" and 0 <= dt.hour < 4:
                non_night_store_night += 1

    bad_ref_ts = 0
    bad_ref_inherit = 0
    bad_ref_offset = 0
    for r in refunds_clean:
        try:
            dt_p = datetime.strptime(r["parent_created_at_ist"], "%Y-%m-%d %H:%M:%S")
            dt_r = datetime.strptime(r["refund_created_at_ist"], "%Y-%m-%d %H:%M:%S")
        except ValueError:
            bad_ref_ts += 1
            continue
        p = oc_map[r["parent_order_id"]]
        if (
            r["parent_created_at_ist"] != p["created_at_ist"]
            or r["order_date_ist"] != p["order_date_ist"]
            or r["order_hour_ist"] != p["order_hour_ist"]
            or r["is_night"] != p["is_night"]
            or r["is_since_launch"] != p["is_since_launch"]
        ):
            bad_ref_inherit += 1
        if int((dt_r - dt_p).total_seconds()) != 21600:
            bad_ref_offset += 1

    record(
        "All IST timestamps parse validly and match derived date/hour/night/launch flags",
        "Timestamps",
        bad_ts == 0 and bad_ref_ts == 0 and bad_night_flag == 0 and bad_launch_flag == 0,
        f"bad_ts={bad_ts}, bad_ref_ts={bad_ref_ts}, bad_night_flag={bad_night_flag}, bad_launch_flag={bad_launch_flag}",
    )
    record(
        "All non-refund orders fall inside 16-week IST window (2026-08-03 to 2026-11-22)",
        "Timestamps",
        bad_date_range == 0,
        f"out_of_range={bad_date_range}",
    )
    record(
        "Zero real orders in 00:00-03:59 IST before launch or at non-night-enabled stores",
        "Timestamps",
        pre_launch_night == 0 and non_night_store_night == 0,
        f"pre_launch_night={pre_launch_night}, non_night_store_night={non_night_store_night}",
    )
    record(
        "All refunds inherit exact parent IST timestamp/night/launch flags (verified +21600s offset)",
        "Timestamps",
        bad_ref_inherit == 0 and bad_ref_offset == 0,
        f"bad_ref_inherit={bad_ref_inherit}, non_21600s_offset={bad_ref_offset}",
    )

    # 4. City mismatches
    city_invalid = 0
    city_mismatch_dim = 0
    city_mismatch_parent = 0
    for rows in (orders_clean, orders_cancelled):
        for r in rows:
            c = r["city"]
            if c not in CANONICAL_CITIES or c != c.strip():
                city_invalid += 1
            if (
                c != stores[r["store_id"]]["city"]
                or c != riders[r["rider_id"]]["city"]
                or c != customers[r["customer_id"]]["city"]
            ):
                city_mismatch_dim += 1
    for r in refunds_clean:
        p = oc_map[r["parent_order_id"]]
        if r["city"] not in CANONICAL_CITIES or r["city"] != p["city"]:
            city_mismatch_parent += 1

    record(
        "Only 4 canonical cities with zero whitespace and 100% match across dims & parents",
        "Cities",
        city_invalid == 0 and city_mismatch_dim == 0 and city_mismatch_parent == 0,
        f"invalid={city_invalid}, dim_mismatch={city_mismatch_dim}, refund_parent_mismatch={city_mismatch_parent}",
    )

    # 5. Invalid foreign keys & experiment assignment preservation
    exp_map = {r["customer_id"]: r for r in exp_clean}
    bad_fk_cust = 0
    bad_fk_exp = 0
    bad_fk_store = 0
    bad_fk_rider = 0
    bad_fk_hour = 0
    for rows in (orders_clean, refunds_clean, orders_cancelled):
        for r in rows:
            if r["customer_id"] not in customers:
                bad_fk_cust += 1
            if r["customer_id"] not in exp_map:
                bad_fk_exp += 1
            if r["store_id"] not in stores:
                bad_fk_store += 1
            if r["rider_id"] not in riders:
                bad_fk_rider += 1
            if int(r["order_hour_ist"]) not in rider_costs:
                bad_fk_hour += 1

    record(
        "Zero invalid foreign keys across orders_clean, refunds_clean, and orders_cancelled",
        "Foreign Keys",
        bad_fk_cust == 0 and bad_fk_exp == 0 and bad_fk_store == 0 and bad_fk_rider == 0 and bad_fk_hour == 0,
        f"cust={bad_fk_cust}, exp={bad_fk_exp}, store={bad_fk_store}, rider={bad_fk_rider}, hour={bad_fk_hour}",
    )

    exp_exact_match = (
        len(exp_clean) == 42000
        and len(exp_ids) == len(set(exp_ids))
        and set(exp_ids) == set(customers.keys())
        and exp_clean == raw_exp
    )
    record(
        "experiment_assignment_clean.csv preserves all 42,000 rows & original labels identically",
        "Experiment",
        exp_exact_match,
        f"rows={len(exp_clean):,}, groups={dict(sorted(Counter(r['experiment_group'] for r in exp_clean).items()))}",
    )

    # 6. Unexpected missing values
    required_orders_cols = [
        "order_id", "customer_id", "store_id", "rider_id", "city", "city_raw",
        "created_at_ist", "created_at_raw", "source_system", "was_utc_converted",
        "order_date_ist", "order_hour_ist", "is_night", "is_since_launch",
        "status", "gmv", "discount", "delivery_fee", "promised_minutes",
        "delivered_minutes", "is_test",
    ]
    missing_oc = 0
    bad_promo_oc = 0
    for r in orders_clean:
        for c in required_orders_cols:
            v = r[c]
            if v == "" or v.strip() == "" or v.strip().lower() in MISSING_LITERALS:
                missing_oc += 1
        disc = float(r["discount"])
        if (r["promo_code"] == "" and disc != 0.0) or (r["promo_code"] != "" and disc <= 0.0):
            bad_promo_oc += 1

    bad_missing_cc = sum(
        1 for r in orders_cancelled if r["delivered_minutes"] != "" or r["gmv"] == ""
    )
    bad_missing_rc = sum(
        1 for r in refunds_clean if r["delivered_minutes"] != "" or r["gmv"] == "" or r["parent_order_id"] == ""
    )
    record(
        "No unexpected missing values in orders_clean, refunds_clean, or orders_cancelled",
        "Missing Values",
        missing_oc == 0 and bad_promo_oc == 0 and bad_missing_cc == 0 and bad_missing_rc == 0,
        f"orders_clean_missing={missing_oc}, bad_promo_disc_pair={bad_promo_oc}, cancelled_err={bad_missing_cc}, refund_err={bad_missing_rc}",
    )

    # 7. Refund amounts & business numeric integrity
    bad_ref_amt = 0
    bad_ref_fields = 0
    for r in refunds_clean:
        rgmv = float(r["gmv"])
        pgmv = float(r["parent_gmv"])
        p = oc_map[r["parent_order_id"]]
        if not (rgmv < 0 and abs(rgmv) <= pgmv + 0.01):
            bad_ref_amt += 1
        if float(r["discount"]) != 0.0 or float(r["delivery_fee"]) != 0.0:
            bad_ref_fields += 1
        if r["customer_id"] != p["customer_id"] or r["store_id"] != p["store_id"] or r["rider_id"] != p["rider_id"] or r["parent_gmv"] != p["gmv"]:
            bad_ref_fields += 1

    bad_num_oc = 0
    bad_test_flag = 0
    for r in orders_clean:
        gmv = float(r["gmv"])
        disc = float(r["discount"])
        fee = float(r["delivery_fee"])
        pm = int(r["promised_minutes"])
        dm = float(r["delivered_minutes"])
        if not (gmv > 0 and 0 <= disc <= gmv and fee in (0.0, 15.0, 25.0) and pm in (10, 15) and dm > 0):
            bad_num_oc += 1
        if r["is_test"] != "False" or r["customer_id"] == "C_TEST_QA" or r["order_id"].startswith("T"):
            bad_test_flag += 1
    bad_test_flag += sum(1 for r in refunds_clean if r["is_test"] != "False")
    bad_test_flag += sum(1 for r in orders_cancelled if r["is_test"] != "False" or r["customer_id"] == "C_TEST_QA")

    record(
        "All refund amounts negative, <= parent GMV, zero disc/fee, and exact parent field match",
        "Refunds & Numerics",
        bad_ref_amt == 0 and bad_ref_fields == 0,
        f"bad_ref_amt={bad_ref_amt}, bad_ref_fields={bad_ref_fields}",
    )
    record(
        "All cleaned order numerics valid (gmv>0, 0<=discount<=gmv, valid fees/minutes) & zero test rows",
        "Refunds & Numerics",
        bad_num_oc == 0 and bad_test_flag == 0,
        f"bad_num_oc={bad_num_oc}, leaked_test_rows={bad_test_flag}",
    )

    # 8. Row count reconciliation before and after cleaning
    with open(os.path.join(RAW_DIR, "orders.csv"), "r", encoding="utf-8-sig", newline="") as f:
        raw_orders_count = sum(1 for _ in f) - 1
    reconciled_sum = (
        len(orders_clean)
        + len(refunds_clean)
        + len(orders_cancelled)
        + len(removed_test)
        + len(removed_dups)
    )
    record(
        "Exact row-count reconciliation equals raw orders.csv rows",
        "Reconciliation",
        reconciled_sum == raw_orders_count,
        f"{len(orders_clean):,} + {len(refunds_clean):,} + {len(orders_cancelled):,} + {len(removed_test):,} + {len(removed_dups):,} = {reconciled_sum:,} (raw={raw_orders_count:,})",
    )

    # 9. Verify original files remain completely untouched via SHA-256
    hash_mismatches = []
    for fname, meta in audit_log["raw_file_hashes"].items():
        path = os.path.join(RAW_DIR, fname)
        if not os.path.exists(path) or os.path.getsize(path) != meta["size_bytes"] or sha256_file(path) != meta["sha256"]:
            hash_mismatches.append(fname)
    record(
        "All 9 original files remain byte-for-byte untouched (SHA-256 verified)",
        "Original Integrity",
        len(hash_mismatches) == 0,
        f"checked={len(audit_log['raw_file_hashes'])}, mismatches={hash_mismatches}",
    )

    # Summary
    passed_count = sum(1 for c in checks if c["status"] == "PASS")
    failed_count = sum(1 for c in checks if c["status"] == "FAIL")
    result = {
        "total_checks": len(checks),
        "passed": passed_count,
        "failed": failed_count,
        "all_passed": failed_count == 0,
        "checks": checks,
    }
    with open(os.path.join(REPORTS_DIR, "validation_results.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)

    print(f"\nVALIDATION SUMMARY: {passed_count}/{len(checks)} PASSED, {failed_count} FAILED")
    if failed_count > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
