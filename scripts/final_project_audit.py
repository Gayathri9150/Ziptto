"""
Zippto Night Owl - Phase 5 Final Project Audit & Verification Script.

Read-only verifier checking:
- All 11 required deliverables exist (including CFO memo MD & PDF).
- All 9 original dataset files remain byte-for-byte unchanged (SHA-256).
- Cleaning validation results (reports/validation_results.json).
- Business analysis validation results (reports/business_analysis_results.json).
- All 12 business answers populated in reports/business_answers.csv.
- CFO memo Markdown <-> PDF metric parity & PDF opens cleanly.
- No unexpected customer-level raw data copied into submission/.
"""

import csv
import hashlib
import json
import os
import sys
import pypdf

PROJECT_DIR = r"C:\Users\GAYATHRI\Documents\Zippto_Night_Owl"
REPORTS_DIR = os.path.join(PROJECT_DIR, "reports")
SUBMISSION_DIR = os.path.join(PROJECT_DIR, "submission")

REQUIRED_DELIVERABLES = [
    "data_clean",
    "scripts/clean_data.py",
    "scripts/business_analysis.py",
    "reports/cleaning_report.md",
    "reports/business_analysis.md",
    "reports/business_answers.csv",
    "reports/business_analysis_results.json",
    "dashboard/app.py",
    "dashboard/README.md",
    "reports/CFO_Executive_Memo.md",
    "reports/CFO_Executive_Memo.pdf",
]


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "audit"
    failures = []

    print("=== 1. REQUIRED DELIVERABLES CHECK ===")
    present = 0
    missing = []
    for rel in REQUIRED_DELIVERABLES:
        p = os.path.join(PROJECT_DIR, rel.replace("/", os.sep))
        if os.path.exists(p):
            present += 1
            if os.path.isdir(p):
                info = f"DIR ({len(os.listdir(p))} items)"
            else:
                info = f"FILE ({os.path.getsize(p):,} bytes)"
            print(f"[PASS] {rel} -> {info}")
        else:
            missing.append(rel)
            failures.append(f"Missing deliverable: {rel}")
            print(f"[FAIL] {rel} -> MISSING")
    print(f"Summary: {present}/{len(REQUIRED_DELIVERABLES)} present, {len(missing)} missing")

    print("\n=== 2. ORIGINAL INPUT FILES SHA-256 INTEGRITY ===")
    log = json.load(open(os.path.join(REPORTS_DIR, "cleaning_audit_log.json"), encoding="utf-8"))
    hashes = log["raw_file_hashes"]
    h_bad = []
    for fname, meta in hashes.items():
        path = os.path.join(log["raw_dir"], fname)
        if not os.path.exists(path):
            h_bad.append((fname, "MISSING"))
            continue
        h = hashlib.sha256(open(path, "rb").read()).hexdigest()
        if h != meta["sha256"] or os.path.getsize(path) != meta["size_bytes"]:
            h_bad.append((fname, "HASH_MISMATCH"))
    if h_bad:
        failures.append(f"Original file integrity failed: {h_bad}")
        print(f"[FAIL] Mismatches: {h_bad}")
    else:
        print(f"[PASS] {len(hashes)}/{len(hashes)} original files byte-for-byte unchanged (SHA-256 verified)")

    print("\n=== 3. SAVED VALIDATION RESULTS ===")
    vr = json.load(open(os.path.join(REPORTS_DIR, "validation_results.json"), encoding="utf-8"))
    vr_ok = vr["failed"] == 0 and vr["all_passed"]
    print(f"[{'PASS' if vr_ok else 'FAIL'}] Cleaning validation: {vr['passed']}/{vr['total_checks']} PASSED, {vr['failed']} FAILED")
    if not vr_ok:
        failures.append("Cleaning validation has failures")

    ba = json.load(open(os.path.join(REPORTS_DIR, "business_analysis_results.json"), encoding="utf-8"))
    bv = ba["validations"]
    bpass = sum(1 for x in bv if x["status"] == "PASS")
    bfail = len(bv) - bpass
    print(f"[{'PASS' if bfail == 0 else 'FAIL'}] Business analysis validation: {bpass}/{len(bv)} PASSED, {bfail} FAILED")
    if bfail:
        failures.append("Business analysis validation has failures")

    print("\n=== 4. BUSINESS ANSWERS (Q1-Q12) ===")
    with open(os.path.join(REPORTS_DIR, "business_answers.csv"), encoding="utf-8") as f:
        ans = list(csv.DictReader(f))
    pop = sum(1 for r in ans if r["primary_answer"].strip())
    ans_ok = len(ans) == 12 and pop == 12
    print(f"[{'PASS' if ans_ok else 'FAIL'}] business_answers.csv: {pop}/12 answers populated")
    if not ans_ok:
        failures.append("Not all 12 business answers populated")

    print("\n=== 5. CFO MEMO MD <-> PDF RECONCILIATION ===")
    pdf_path = os.path.join(REPORTS_DIR, "CFO_Executive_Memo.pdf")
    md_path = os.path.join(REPORTS_DIR, "CFO_Executive_Memo.md")
    reader = pypdf.PdfReader(pdf_path)
    pdf_text = "\n".join(p.extract_text() or "" for p in reader.pages)
    md_text = open(md_path, encoding="utf-8").read()
    key_terms = [
        "316,981", "95,121,024.41", "16.89%", "21.52", "97.17",
        "Hyderabad", "52.14", "85.72%", "2.72%", "14.85%", "12.48",
        "0.3773", "48.71", "70.23", "24.36", "2,060,800.00",
        "631,513.43", "714,893.05", "263,247.90", "SBEN01", "42,000",
        "3,702", "102,224",
    ]
    bad_terms = [t for t in key_terms if (t not in pdf_text or t not in md_text)]
    memo_ok = len(bad_terms) == 0 and len(reader.pages) == 4
    print(f"[{'PASS' if memo_ok else 'FAIL'}] CFO Memo: {len(reader.pages)} pages, missing_terms={bad_terms}")
    if not memo_ok:
        failures.append(f"CFO Memo mismatch: pages={len(reader.pages)}, missing={bad_terms}")

    print("\n=== 6. NO UNVERIFIED / FABRICATED PROJECTIONS CHECK ===")
    # Ensure CFO memo explicitly states no speculative/invented projections
    guard_ok = (
        "no unverified future revenue or savings forecasts" in md_text.lower()
        or "no speculative future savings or projected revenue" in md_text.lower()
    )
    print(f"[{'PASS' if guard_ok else 'FAIL'}] Explicit no-speculative-projections disclosure present in CFO memo")
    if not guard_ok:
        failures.append("Missing no-speculative-projections disclosure")

    if mode == "verify_submission":
        print("\n=== 7. SUBMISSION PACKAGE CHECK ===")
        if not os.path.isdir(SUBMISSION_DIR):
            failures.append("submission/ folder does not exist")
            print("[FAIL] submission/ folder missing")
        else:
            raw_customer_files = []
            all_files = []
            for root, _, files in os.walk(SUBMISSION_DIR):
                for fn in files:
                    rel = os.path.relpath(os.path.join(root, fn), SUBMISSION_DIR)
                    all_files.append((rel, os.path.getsize(os.path.join(root, fn))))
                    # Flag large raw/customer-level order CSVs
                    if fn.lower() in (
                        "orders.csv",
                        "orders_clean.csv",
                        "customers.csv",
                        "experiment_assignment.csv",
                        "experiment_assignment_clean.csv",
                        "orders_cancelled.csv",
                        "refunds_clean.csv",
                        "removed_duplicates.csv",
                        "removed_test_orders.csv",
                    ):
                        raw_customer_files.append(rel)
            print(f"Submission files ({len(all_files)} total):")
            for rel, sz in sorted(all_files):
                print(f"  - {rel} ({sz:,} bytes)")
            no_raw_ok = len(raw_customer_files) == 0
            print(f"[{'PASS' if no_raw_ok else 'FAIL'}] Zero raw/customer-level datasets inside submission/: flagged={raw_customer_files}")
            if not no_raw_ok:
                failures.append(f"Unexpected customer-level data in submission/: {raw_customer_files}")

            # Verify submission CFO PDF and business_answers.csv match source bytes
            for src_rel, dst_rel in [
                ("reports/CFO_Executive_Memo.pdf", "executive_memo/CFO_Executive_Memo.pdf"),
                ("reports/CFO_Executive_Memo.md", "executive_memo/CFO_Executive_Memo.md"),
                ("reports/business_answers.csv", "reports/business_answers.csv"),
                ("reports/business_analysis.md", "reports/business_analysis.md"),
                ("scripts/clean_data.py", "scripts/clean_data.py"),
                ("scripts/business_analysis.py", "scripts/business_analysis.py"),
                ("dashboard/app.py", "dashboard/app.py"),
            ]:
                sh = hashlib.sha256(open(os.path.join(PROJECT_DIR, src_rel.replace("/", os.sep)), "rb").read()).hexdigest()
                dh = hashlib.sha256(open(os.path.join(SUBMISSION_DIR, dst_rel.replace("/", os.sep)), "rb").read()).hexdigest()
                if sh != dh:
                    failures.append(f"Submission copy hash mismatch: {dst_rel}")
            print(f"[{'PASS' if not any('hash mismatch' in f for f in failures) else 'FAIL'}] Submission copies match source files byte-for-byte")

    print("\n=== OVERALL AUDIT RESULT ===")
    if failures:
        print(f"STATUS: NOT READY FOR SUBMISSION ({len(failures)} issue(s)):")
        for f in failures:
            print("  -", f)
        sys.exit(1)
    else:
        print("STATUS: ALL AUTOMATED AUDIT CHECKS PASSED")


if __name__ == "__main__":
    main()
