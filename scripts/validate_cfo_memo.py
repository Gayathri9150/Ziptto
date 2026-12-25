import hashlib
import json
import os
import pypdf

PDF_PATH = r"C:\Users\GAYATHRI\Documents\Zippto_Night_Owl\reports\CFO_Executive_Memo.pdf"
MD_PATH = r"C:\Users\GAYATHRI\Documents\Zippto_Night_Owl\reports\CFO_Executive_Memo.md"
AUDIT_LOG = r"C:\Users\GAYATHRI\Documents\Zippto_Night_Owl\reports\cleaning_audit_log.json"

reader = pypdf.PdfReader(PDF_PATH)
num_pages = len(reader.pages)
print(f"PDF opens cleanly: {num_pages} pages ({os.path.getsize(PDF_PATH):,} bytes)")

pdf_text = "\n".join(p.extract_text() or "" for p in reader.pages)
md_text = open(MD_PATH, "r", encoding="utf-8").read()

must_match = [
    "316,981",
    "95,121,024.41",
    "16.89%",
    "21.52",
    "97.17",
    "Hyderabad",
    "52.14",
    "85.72%",
    "2.72%",
    "14.85%",
    "12.48",
    "0.3773",
    "48.71",
    "70.23",
    "24.36",
    "2,060,800.00",
    "631,513.43",
    "714,893.05",
    "263,247.90",
    "SBEN01",
    "42,000",
    "3,702",
    "102,224",
    "47.2",
    "37.1",
    "Page 1 of " + str(num_pages),
    f"Page {num_pages} of {num_pages}",
]

missing = []
for term in must_match:
    in_pdf = term in pdf_text
    in_md = (term in md_text) if not term.startswith("Page ") else True
    if not (in_pdf and in_md):
        missing.append((term, in_pdf, in_md))

if missing:
    print("[FAIL] Missing terms:", missing)
else:
    print(f"[PASS] MD <-> PDF metric & pagination parity: {len(must_match)}/{len(must_match)} matched")

log = json.load(open(AUDIT_LOG, "r", encoding="utf-8"))
hashes = log["raw_file_hashes"]
mismatches = [
    n
    for n, m in hashes.items()
    if hashlib.sha256(open(os.path.join(log["raw_dir"], n), "rb").read()).hexdigest() != m["sha256"]
]
print(f"[{'PASS' if not mismatches else 'FAIL'}] Original files SHA-256 unchanged: {len(hashes)} checked, mismatches={mismatches}")

# Verify business_answers.csv untouched (12 rows)
import csv
with open(r"C:\Users\GAYATHRI\Documents\Zippto_Night_Owl\reports\business_answers.csv", "r", encoding="utf-8") as f:
    ans_rows = list(csv.DictReader(f))
print(f"[{'PASS' if len(ans_rows) == 12 else 'FAIL'}] business_answers.csv intact: {len(ans_rows)} rows")
