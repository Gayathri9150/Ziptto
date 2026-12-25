"""
Zippto Night Owl - Read-only source data cleaning pipeline.

Strictly obeys:
- NEVER modifies, moves, overwrites, or deletes original dataset files.
- Writes cleaned datasets exclusively to data_clean/ inside the project workspace.
- Writes audit logs and removed test orders to reports/.
- Verifies zero business-field conflicts before deduplicating by order_id.
- Preserves raw timestamp and raw city columns for auditability.
- Does NOT compute answers to the 12 business questions.
"""

import csv
import hashlib
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta

RAW_DIR = r"C:\Users\GAYATHRI\Downloads\Zippto_Night_Owl"
PROJECT_DIR = r"C:\Users\GAYATHRI\Documents\Zippto_Night_Owl"
CLEAN_DIR = os.path.join(PROJECT_DIR, "data_clean")
REPORTS_DIR = os.path.join(PROJECT_DIR, "reports")

CITY_MAP = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad",
}

LAUNCH_DT_IST = datetime(2026, 9, 28, 0, 0, 0)

EXPECTED_RAW_FILES = [
    "cost_rider_by_hour.csv",
    "cost_sheet.json",
    "customers.csv",
    "experiment_assignment.csv",
    "orders.csv",
    "questions.md",
    "README.md",
    "riders.csv",
    "stores.csv",
]

BUSINESS_FIELDS_TO_MATCH = [
    "customer_id",
    "store_id",
    "rider_id",
    "city",
    "created_at_ist",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promo_code",
    "promised_minutes",
    "delivered_minutes",
    "is_test",
]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def snapshot_raw_hashes():
    hashes = {}
    for name in EXPECTED_RAW_FILES:
        path = os.path.join(RAW_DIR, name)
        if not os.path.exists(path):
            raise FileNotFoundError(f"Expected raw file missing: {path}")
        hashes[name] = {
            "size_bytes": os.path.getsize(path),
            "sha256": sha256_file(path),
        }
    return hashes


def standardize_city(raw_city):
    key = raw_city.strip().lower()
    if key not in CITY_MAP:
        raise ValueError(f"Unknown city spelling encountered: {repr(raw_city)}")
    return CITY_MAP[key]


def convert_to_ist(raw_ts, source_system):
    if source_system == "legacy_pos":
        if not raw_ts.endswith("Z"):
            raise ValueError(
                f"Expected trailing 'Z' for legacy_pos timestamp, got: {repr(raw_ts)}"
            )
        dt_utc = datetime.strptime(raw_ts, "%Y-%m-%dT%H:%M:%SZ")
        dt_ist = dt_utc + timedelta(hours=5, minutes=30)
        return dt_ist, True
    elif source_system == "app":
        if raw_ts.endswith("Z") or "T" in raw_ts or "+" in raw_ts:
            raise ValueError(
                f"Expected naive IST timestamp for app source_system, got: {repr(raw_ts)}"
            )
        dt_ist = datetime.strptime(raw_ts, "%Y-%m-%d %H:%M:%S")
        return dt_ist, False
    else:
        raise ValueError(f"Unknown source_system: {repr(source_system)}")


def classify_dup_reason(kept, dropped):
    diffs = []
    if kept["city_raw"] != dropped["city_raw"]:
        diffs.append("city_spelling")
    if (
        kept["created_at_raw"] != dropped["created_at_raw"]
        or kept["source_system"] != dropped["source_system"]
    ):
        diffs.append("source_tz_diff")
    if not diffs:
        return "exact_identical"
    return "+".join(diffs)


def choose_keeper_index(rows):
    """Deterministic tie-breaker: prefer source_system == 'app', then canonical city_raw."""
    best_idx = 0
    best_score = None
    for idx, r in enumerate(rows):
        score = (
            1 if r["source_system"] == "app" else 0,
            1 if r["city_raw"] == r["city"] else 0,
            -idx,
        )
        if best_score is None or score > best_score:
            best_score = score
            best_idx = idx
    return best_idx


def main():
    os.makedirs(CLEAN_DIR, exist_ok=True)
    os.makedirs(REPORTS_DIR, exist_ok=True)

    print("1) Snapshotting SHA-256 hashes of original files...")
    hashes_before = snapshot_raw_hashes()

    # Load experiment_assignment.csv (read-only) and copy cleanly
    print("2) Validating and writing experiment_assignment_clean.csv...")
    exp_rows = []
    exp_seen = set()
    with open(
        os.path.join(RAW_DIR, "experiment_assignment.csv"),
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as f:
        reader = csv.DictReader(f)
        exp_fields = reader.fieldnames
        for r in reader:
            cid = r["customer_id"]
            if cid in exp_seen:
                raise ValueError(f"Duplicate customer_id in experiment_assignment.csv: {cid}")
            exp_seen.add(cid)
            exp_rows.append(r)

    if len(exp_rows) != 42000:
        raise ValueError(f"Expected 42,000 experiment rows, got {len(exp_rows)}")

    exp_out_path = os.path.join(CLEAN_DIR, "experiment_assignment_clean.csv")
    with open(exp_out_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=exp_fields)
        w.writeheader()
        w.writerows(exp_rows)

    # Read and normalize orders.csv
    print("3) Reading, normalizing city names, and converting UTC->IST on orders.csv...")
    raw_row_count = 0
    utc_rows_converted = 0
    ist_rows_kept = 0
    city_raw_changes = 0
    city_mapping_counts = Counter()
    groups_by_oid = defaultdict(list)

    with open(
        os.path.join(RAW_DIR, "orders.csv"), "r", encoding="utf-8-sig", newline=""
    ) as f:
        reader = csv.DictReader(f)
        raw_fields = reader.fieldnames
        for raw in reader:
            raw_row_count += 1
            if len(raw) != 15 or None in raw:
                raise ValueError(f"Malformed row at line {raw_row_count + 1}")

            city_raw = raw["city"]
            city_std = standardize_city(city_raw)
            if city_raw != city_std:
                city_raw_changes += 1
                city_mapping_counts[f"{repr(city_raw)} -> {city_std}"] += 1

            ts_raw = raw["created_at"]
            src = raw["source_system"]
            dt_ist, was_utc = convert_to_ist(ts_raw, src)
            if was_utc:
                utc_rows_converted += 1
            else:
                ist_rows_kept += 1

            norm_row = {
                "order_id": raw["order_id"],
                "customer_id": raw["customer_id"],
                "store_id": raw["store_id"],
                "rider_id": raw["rider_id"],
                "city": city_std,
                "city_raw": city_raw,
                "created_at_ist": dt_ist.strftime("%Y-%m-%d %H:%M:%S"),
                "created_at_raw": ts_raw,
                "source_system": src,
                "was_utc_converted": "True" if was_utc else "False",
                "order_date_ist": dt_ist.strftime("%Y-%m-%d"),
                "order_hour_ist": str(dt_ist.hour),
                "is_night": "True" if 0 <= dt_ist.hour < 4 else "False",
                "is_since_launch": "True" if dt_ist >= LAUNCH_DT_IST else "False",
                "status": raw["status"],
                "gmv": f"{float(raw['gmv']):.2f}",
                "discount": f"{float(raw['discount']):.2f}",
                "delivery_fee": f"{float(raw['delivery_fee']):.2f}",
                "promo_code": raw["promo_code"],
                "promised_minutes": raw["promised_minutes"],
                "delivered_minutes": raw["delivered_minutes"],
                "is_test": raw["is_test"],
                "_raw_seq": raw_row_count,
                "_dt_ist": dt_ist,
            }
            groups_by_oid[raw["order_id"]].append(norm_row)

    # Deduplicate strictly by order_id after asserting all business fields match
    print("4) Verifying zero business-field conflicts & deduplicating by order_id...")
    deduped = {}
    removed_duplicates = []
    conflicts = []
    dup_reason_counts = Counter()
    dup_status_counts = Counter()
    dup_test_counts = Counter()

    for oid, rows in groups_by_oid.items():
        if len(rows) == 1:
            deduped[oid] = rows[0]
            continue

        base = rows[0]
        row_conflict = False
        for other in rows[1:]:
            diff_fields = [
                fld for fld in BUSINESS_FIELDS_TO_MATCH if base[fld] != other[fld]
            ]
            if diff_fields:
                conflicts.append((oid, diff_fields))
                row_conflict = True
        if row_conflict:
            continue

        keep_idx = choose_keeper_index(rows)
        kept = rows[keep_idx]
        deduped[oid] = kept

        for idx, r in enumerate(rows):
            if idx == keep_idx:
                continue
            reason = classify_dup_reason(kept, r)
            dup_reason_counts[reason] += 1
            dup_status_counts[r["status"]] += 1
            dup_test_counts[r["is_test"]] += 1
            removed_duplicates.append(
                {
                    "order_id": r["order_id"],
                    "customer_id": r["customer_id"],
                    "store_id": r["store_id"],
                    "rider_id": r["rider_id"],
                    "city": r["city"],
                    "city_raw": r["city_raw"],
                    "created_at_ist": r["created_at_ist"],
                    "created_at_raw": r["created_at_raw"],
                    "source_system": r["source_system"],
                    "was_utc_converted": r["was_utc_converted"],
                    "status": r["status"],
                    "gmv": r["gmv"],
                    "discount": r["discount"],
                    "delivery_fee": r["delivery_fee"],
                    "promo_code": r["promo_code"],
                    "promised_minutes": r["promised_minutes"],
                    "delivered_minutes": r["delivered_minutes"],
                    "is_test": r["is_test"],
                    "duplicate_reason": reason,
                    "kept_source_system": kept["source_system"],
                    "kept_city_raw": kept["city_raw"],
                    "kept_created_at_raw": kept["created_at_raw"],
                    "raw_row_number": r["_raw_seq"],
                }
            )

    if conflicts:
        print(f"CRITICAL ERROR: Found {len(conflicts)} order_id conflict(s)! Stopping.")
        for c in conflicts[:10]:
            print(" ", c)
        sys.exit(1)

    print(f"   0 conflicts found across {len(groups_by_oid):,} unique order_ids.")
    print(f"   Removed duplicate rows: {len(removed_duplicates):,}")

    # Split into delivered, refunded, cancelled, and test orders
    print("5) Splitting delivered, refunded, cancelled, and test orders...")
    orders_clean = {}
    orders_cancelled = []
    refund_candidates = []
    removed_test_orders = []

    for oid, r in deduped.items():
        if r["is_test"] == "True":
            removed_test_orders.append(r)
            continue
        if r["status"] == "DELIVERED":
            if oid.endswith("-R"):
                raise ValueError(f"Unexpected DELIVERED order with -R suffix: {oid}")
            orders_clean[oid] = r
        elif r["status"] == "CANCELLED":
            orders_cancelled.append(r)
        elif r["status"] == "REFUNDED":
            if not oid.endswith("-R"):
                raise ValueError(f"Expected -R suffix on REFUNDED row: {oid}")
            refund_candidates.append(r)
        else:
            raise ValueError(f"Unexpected status {r['status']} for {oid}")

    # Link refunds to parent orders and inherit parent IST timestamp / classification
    print("6) Linking refunds to parent orders using parent_order_id...")
    refunds_clean = []
    orphan_refunds = []
    bad_parent_status = []
    refund_offset_counts = Counter()

    for ref in refund_candidates:
        parent_oid = ref["order_id"][:-2]
        if parent_oid not in orders_clean:
            orphan_refunds.append((ref["order_id"], parent_oid))
            continue
        parent = orders_clean[parent_oid]
        if parent["status"] != "DELIVERED" or parent["is_test"] != "False":
            bad_parent_status.append((ref["order_id"], parent["status"], parent["is_test"]))
            continue

        offset_sec = int((ref["_dt_ist"] - parent["_dt_ist"]).total_seconds())
        refund_offset_counts[offset_sec] += 1

        parent_gmv = float(parent["gmv"])
        refund_gmv = float(ref["gmv"])
        refund_ratio = abs(refund_gmv) / parent_gmv
        is_full = abs(parent_gmv + refund_gmv) < 0.02

        refunds_clean.append(
            {
                "refund_order_id": ref["order_id"],
                "parent_order_id": parent_oid,
                "customer_id": parent["customer_id"],
                "store_id": parent["store_id"],
                "rider_id": parent["rider_id"],
                "city": parent["city"],
                "refund_city_raw": ref["city_raw"],
                "parent_created_at_ist": parent["created_at_ist"],
                "order_date_ist": parent["order_date_ist"],
                "order_hour_ist": parent["order_hour_ist"],
                "is_night": parent["is_night"],
                "is_since_launch": parent["is_since_launch"],
                "refund_created_at_ist": ref["created_at_ist"],
                "refund_created_at_raw": ref["created_at_raw"],
                "refund_source_system": ref["source_system"],
                "refund_was_utc_converted": ref["was_utc_converted"],
                "refund_offset_seconds": str(offset_sec),
                "status": ref["status"],
                "gmv": ref["gmv"],
                "discount": ref["discount"],
                "delivery_fee": ref["delivery_fee"],
                "promo_code": ref["promo_code"],
                "promised_minutes": ref["promised_minutes"],
                "delivered_minutes": ref["delivered_minutes"],
                "parent_gmv": parent["gmv"],
                "refund_ratio": f"{refund_ratio:.4f}",
                "is_full_refund": "True" if is_full else "False",
                "is_test": ref["is_test"],
            }
        )

    if orphan_refunds or bad_parent_status:
        raise ValueError(
            f"Refund linkage error! orphans={len(orphan_refunds)}, bad_parent={len(bad_parent_status)}"
        )

    # Sort deterministically for reproducibility
    orders_clean_list = sorted(
        orders_clean.values(), key=lambda x: (x["created_at_ist"], x["order_id"])
    )
    refunds_clean.sort(key=lambda x: (x["parent_created_at_ist"], x["refund_order_id"]))
    orders_cancelled.sort(key=lambda x: (x["created_at_ist"], x["order_id"]))
    removed_duplicates.sort(key=lambda x: (x["order_id"], x["raw_row_number"]))
    removed_test_orders.sort(key=lambda x: (x["created_at_ist"], x["order_id"]))

    # Write clean outputs
    print("7) Writing cleaned CSV files to data_clean/...")
    orders_cols = [
        "order_id",
        "customer_id",
        "store_id",
        "rider_id",
        "city",
        "city_raw",
        "created_at_ist",
        "created_at_raw",
        "source_system",
        "was_utc_converted",
        "order_date_ist",
        "order_hour_ist",
        "is_night",
        "is_since_launch",
        "status",
        "gmv",
        "discount",
        "delivery_fee",
        "promo_code",
        "promised_minutes",
        "delivered_minutes",
        "is_test",
    ]
    with open(
        os.path.join(CLEAN_DIR, "orders_clean.csv"), "w", encoding="utf-8", newline=""
    ) as f:
        w = csv.DictWriter(f, fieldnames=orders_cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(orders_clean_list)

    refunds_cols = [
        "refund_order_id",
        "parent_order_id",
        "customer_id",
        "store_id",
        "rider_id",
        "city",
        "refund_city_raw",
        "parent_created_at_ist",
        "order_date_ist",
        "order_hour_ist",
        "is_night",
        "is_since_launch",
        "refund_created_at_ist",
        "refund_created_at_raw",
        "refund_source_system",
        "refund_was_utc_converted",
        "refund_offset_seconds",
        "status",
        "gmv",
        "discount",
        "delivery_fee",
        "promo_code",
        "promised_minutes",
        "delivered_minutes",
        "parent_gmv",
        "refund_ratio",
        "is_full_refund",
        "is_test",
    ]
    with open(
        os.path.join(CLEAN_DIR, "refunds_clean.csv"), "w", encoding="utf-8", newline=""
    ) as f:
        w = csv.DictWriter(f, fieldnames=refunds_cols)
        w.writeheader()
        w.writerows(refunds_clean)

    with open(
        os.path.join(CLEAN_DIR, "orders_cancelled.csv"),
        "w",
        encoding="utf-8",
        newline="",
    ) as f:
        w = csv.DictWriter(f, fieldnames=orders_cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(orders_cancelled)

    dup_cols = [
        "order_id",
        "customer_id",
        "store_id",
        "rider_id",
        "city",
        "city_raw",
        "created_at_ist",
        "created_at_raw",
        "source_system",
        "was_utc_converted",
        "status",
        "gmv",
        "discount",
        "delivery_fee",
        "promo_code",
        "promised_minutes",
        "delivered_minutes",
        "is_test",
        "duplicate_reason",
        "kept_source_system",
        "kept_city_raw",
        "kept_created_at_raw",
        "raw_row_number",
    ]
    with open(
        os.path.join(CLEAN_DIR, "removed_duplicates.csv"),
        "w",
        encoding="utf-8",
        newline="",
    ) as f:
        w = csv.DictWriter(f, fieldnames=dup_cols)
        w.writeheader()
        w.writerows(removed_duplicates)

    # Archive removed unique test orders in reports/ for full auditability
    with open(
        os.path.join(REPORTS_DIR, "removed_test_orders.csv"),
        "w",
        encoding="utf-8",
        newline="",
    ) as f:
        w = csv.DictWriter(f, fieldnames=orders_cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(removed_test_orders)

    # Verify raw files untouched
    print("8) Verifying SHA-256 hashes of original files after cleaning...")
    hashes_after = snapshot_raw_hashes()
    if hashes_before != hashes_after:
        raise RuntimeError("CRITICAL: Raw file hash mismatch detected!")

    audit_log = {
        "raw_dir": RAW_DIR,
        "clean_dir": CLEAN_DIR,
        "raw_hashes_verified_identical": True,
        "raw_file_hashes": hashes_after,
        "counts": {
            "raw_orders_rows": raw_row_count,
            "unique_order_ids_raw": len(groups_by_oid),
            "utc_rows_converted_raw": utc_rows_converted,
            "ist_rows_kept_raw": ist_rows_kept,
            "city_raw_rows_standardized": city_raw_changes,
            "removed_duplicates_total": len(removed_duplicates),
            "removed_duplicates_by_reason": dict(sorted(dup_reason_counts.items())),
            "removed_duplicates_by_status": dict(sorted(dup_status_counts.items())),
            "removed_duplicates_by_is_test": dict(sorted(dup_test_counts.items())),
            "removed_test_orders_unique": len(removed_test_orders),
            "removed_test_orders_by_status": dict(
                sorted(Counter(r["status"] for r in removed_test_orders).items())
            ),
            "orders_clean_rows": len(orders_clean_list),
            "refunds_clean_rows": len(refunds_clean),
            "orders_cancelled_rows": len(orders_cancelled),
            "experiment_assignment_clean_rows": len(exp_rows),
            "experiment_groups": dict(
                sorted(Counter(r["experiment_group"] for r in exp_rows).items())
            ),
            "refunds_full_count": sum(1 for r in refunds_clean if r["is_full_refund"] == "True"),
            "refunds_partial_count": sum(1 for r in refunds_clean if r["is_full_refund"] == "False"),
            "refund_timestamp_offsets_seconds": {
                str(k): v for k, v in sorted(refund_offset_counts.items())
            },
            "city_mapping_applied": dict(sorted(city_mapping_counts.items())),
            "reconciliation_check": (
                len(orders_clean_list)
                + len(refunds_clean)
                + len(orders_cancelled)
                + len(removed_test_orders)
                + len(removed_duplicates)
                == raw_row_count
            ),
        },
        "cleaning_decisions": [
            "Standardized city spellings by stripping whitespace and mapping aliases/abbreviations to 4 canonical names before deduplication.",
            "Converted legacy_pos timestamps (ending in 'Z') from UTC to IST (+05:30); kept app timestamps as IST; retained created_at_raw and city_raw.",
            "Verified 0 conflicts across all 13 business fields on every duplicate order_id group before deduplicating strictly by order_id (tie-breaker: prefer source_system='app', then canonical city_raw).",
            "Logged all removed duplicate rows (including duplicate test and duplicate refund rows) to data_clean/removed_duplicates.csv.",
            "Excluded all unique test orders (is_test=True, T-prefix, C_TEST_QA, gmv=1.0) from analysis tables and archived them in reports/removed_test_orders.csv.",
            "Kept cancelled orders separate in data_clean/orders_cancelled.csv.",
            "Kept deduplicated refunds as separate negative rows in data_clean/refunds_clean.csv, linked via parent_order_id (stripping '-R'), inheriting parent IST timestamp, night/day flag, since-launch flag, and canonical city.",
            "Preserved all 42,000 experiment assignments and original group labels unchanged in data_clean/experiment_assignment_clean.csv.",
            "Kept empty promo_code values as blank string (NULL-equivalent) to represent orders with no promo applied.",
        ],
    }

    with open(
        os.path.join(REPORTS_DIR, "cleaning_audit_log.json"), "w", encoding="utf-8"
    ) as f:
        json.dump(audit_log, f, indent=2)

    print("\nCLEANING COMPLETE!")
    print(json.dumps(audit_log["counts"], indent=2))


if __name__ == "__main__":
    main()
