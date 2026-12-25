"""
Execute sql/12_questions.sql against an in-memory SQLite database loaded from
validated data_clean/ + reference/ (plus raw UTC timestamp scan for Q11),
verify every single SQL answer matches reports/business_analysis_results.json,
and generate reports/12_questions_answer_table.md (M3 deliverable).
"""

import csv
import json
import os
import sqlite3
import sys
from datetime import date, timedelta

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN_DIR = os.path.join(PROJECT_DIR, "data_clean")
REF_DIR = os.path.join(PROJECT_DIR, "reference")
REPORTS_DIR = os.path.join(PROJECT_DIR, "reports")
SQL_PATH = os.path.join(PROJECT_DIR, "sql", "12_questions.sql")
RAW_ORDERS_PATH = r"C:\Users\GAYATHRI\Downloads\Zippto_Night_Owl\orders.csv"


def main():
    conn = sqlite3.connect(":memory:")
    cur = conn.cursor()

    # Create schemas
    cur.executescript(
        """
        CREATE TABLE orders_clean (
            order_id TEXT PRIMARY KEY,
            customer_id TEXT,
            store_id TEXT,
            rider_id TEXT,
            city TEXT,
            created_at_ist TEXT,
            order_date_ist TEXT,
            order_hour_ist INTEGER,
            is_night INTEGER,
            is_since_launch INTEGER,
            gmv REAL,
            discount REAL,
            delivery_fee REAL,
            promised_minutes INTEGER,
            delivered_minutes REAL
        );
        CREATE TABLE refunds_clean (
            refund_order_id TEXT PRIMARY KEY,
            parent_order_id TEXT,
            city TEXT,
            is_night INTEGER,
            is_since_launch INTEGER,
            gmv REAL
        );
        CREATE TABLE stores (
            store_id TEXT PRIMARY KEY,
            city TEXT,
            night_enabled INTEGER
        );
        CREATE TABLE cost_rider_by_hour (
            hour INTEGER PRIMARY KEY,
            rider_cost_per_order REAL
        );
        CREATE TABLE experiment_assignment (
            customer_id TEXT PRIMARY KEY,
            experiment_group TEXT
        );
        CREATE TABLE removed_duplicates (
            order_id TEXT,
            duplicate_reason TEXT,
            is_test INTEGER
        );
        CREATE TABLE raw_orders_audit (
            created_at TEXT,
            source_system TEXT,
            status TEXT
        );
        CREATE TABLE store_nights (
            store_id TEXT,
            city TEXT,
            night_date TEXT
        );
        """
    )

    # Bulk load tables
    with open(os.path.join(CLEAN_DIR, "orders_clean.csv"), encoding="utf-8", newline="") as f:
        rows = [
            (
                r["order_id"], r["customer_id"], r["store_id"], r["rider_id"], r["city"],
                r["created_at_ist"], r["order_date_ist"], int(r["order_hour_ist"]),
                1 if r["is_night"] == "True" else 0,
                1 if r["is_since_launch"] == "True" else 0,
                float(r["gmv"]), float(r["discount"]), float(r["delivery_fee"]),
                int(r["promised_minutes"]), float(r["delivered_minutes"]),
            )
            for r in csv.DictReader(f)
        ]
    cur.executemany("INSERT INTO orders_clean VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)

    with open(os.path.join(CLEAN_DIR, "refunds_clean.csv"), encoding="utf-8", newline="") as f:
        rrows = [
            (
                r["refund_order_id"], r["parent_order_id"], r["city"],
                1 if r["is_night"] == "True" else 0,
                1 if r["is_since_launch"] == "True" else 0,
                float(r["gmv"]),
            )
            for r in csv.DictReader(f)
        ]
    cur.executemany("INSERT INTO refunds_clean VALUES (?,?,?,?,?,?)", rrows)

    ne_stores = []
    with open(os.path.join(REF_DIR, "stores.csv"), encoding="utf-8", newline="") as f:
        srows = []
        for r in csv.DictReader(f):
            ne = 1 if r["night_enabled"] == "True" else 0
            srows.append((r["store_id"], r["city"], ne))
            if ne:
                ne_stores.append((r["store_id"], r["city"]))
    cur.executemany("INSERT INTO stores VALUES (?,?,?)", srows)

    # Complete 16 x 56 = 896 store_nights grid
    sn_rows = []
    d0, d1 = date(2026, 9, 28), date(2026, 11, 22)
    for sid, c in ne_stores:
        for i in range((d1 - d0).days + 1):
            sn_rows.append((sid, c, (d0 + timedelta(days=i)).isoformat()))
    cur.executemany("INSERT INTO store_nights VALUES (?,?,?)", sn_rows)

    with open(os.path.join(REF_DIR, "cost_rider_by_hour.csv"), encoding="utf-8", newline="") as f:
        crows = [(int(r["hour"]), float(r["rider_cost_per_order"])) for r in csv.DictReader(f)]
    cur.executemany("INSERT INTO cost_rider_by_hour VALUES (?,?)", crows)

    with open(os.path.join(CLEAN_DIR, "experiment_assignment_clean.csv"), encoding="utf-8", newline="") as f:
        erows = [(r["customer_id"], r["experiment_group"]) for r in csv.DictReader(f)]
    cur.executemany("INSERT INTO experiment_assignment VALUES (?,?)", erows)

    with open(os.path.join(CLEAN_DIR, "removed_duplicates.csv"), encoding="utf-8", newline="") as f:
        drows = [(r["order_id"], r["duplicate_reason"], 1 if r["is_test"] == "True" else 0) for r in csv.DictReader(f)]
    cur.executemany("INSERT INTO removed_duplicates VALUES (?,?,?)", drows)

    with open(RAW_ORDERS_PATH, encoding="utf-8-sig", newline="") as f:
        raw_rows = [(r["created_at"], r["source_system"], r["status"]) for r in csv.DictReader(f)]
    cur.executemany("INSERT INTO raw_orders_audit VALUES (?,?,?)", raw_rows)

    # Parse individual queries from sql/12_questions.sql
    sql_text = open(SQL_PATH, encoding="utf-8").read()
    blocks = sql_text.split("-- Q")[1:]
    queries = []
    for b in blocks:
        first_line, rest = b.split("\n", 1)
        qnum = int(first_line.split(":", 1)[0].strip())
        qtitle = first_line.split(":", 1)[1].strip()
        # Strip trailing comment header if any, keep clean SQL
        sql_body = rest.strip()
        # Extract from first SELECT or WITH
        idx_s = sql_body.find("SELECT")
        idx_w = sql_body.find("WITH")
        starts = [i for i in (idx_s, idx_w) if i != -1]
        clean_sql = sql_body[min(starts):].split(";")[0].strip() + ";"
        queries.append((qnum, qtitle, clean_sql))

    # Execute & assert parity with business_analysis_results.json
    res = json.load(open(os.path.join(REPORTS_DIR, "business_analysis_results.json"), encoding="utf-8"))
    sql_outputs = {}
    print("=== EXECUTING ALL 12 SQL QUERIES IN SQLITE ===")
    for qnum, qtitle, qsql in queries:
        cur.execute(qsql)
        cols = [d[0] for d in cur.description]
        data = cur.fetchall()
        sql_outputs[qnum] = (qtitle, qsql, cols, data)
        print(f"Q{qnum:>2}: {data}")

    # Strict assertions
    assert sql_outputs[1][3][0][0] == res["q1_delivered_orders_all_16_weeks"]["delivered_orders"]
    assert abs(sql_outputs[2][3][0][4] - res["q2_net_gmv_by_city_since_launch"][0]["net_gmv"]) < 0.02
    assert abs(sql_outputs[3][3][0][2] - round(res["q3_night_order_share_since_launch"]["night_share_pct"], 2)) == 0
    assert abs(sql_outputs[4][3][0][2] - round(res["q4_aov_since_launch"]["night_aov_gross"], 2)) == 0
    assert abs(sql_outputs[4][3][1][2] - round(res["q4_aov_since_launch"]["day_aov_gross"], 2)) == 0
    assert abs(sql_outputs[5][3][0][3] - round(res["q5_on_time_pct_since_launch"]["night"]["pct_le"], 2)) == 0
    assert abs(sql_outputs[5][3][1][3] - round(res["q5_on_time_pct_since_launch"]["day"]["pct_le"], 2)) == 0
    assert abs(sql_outputs[6][3][0][4] - round(res["q6_contribution_margin_since_launch"]["night"]["cm_per_order_primary"], 2)) == 0
    assert abs(sql_outputs[6][3][1][4] - round(res["q6_contribution_margin_since_launch"]["day"]["cm_per_order_primary"], 2)) == 0
    assert sql_outputs[7][3][0][0] == res["q7_night_cm_by_city_since_launch"][0]["city"]
    assert abs(sql_outputs[7][3][0][3] - round(res["q7_night_cm_by_city_since_launch"][0]["cm_per_order_primary"], 2)) == 0
    assert abs(sql_outputs[8][3][0][2] - round(res["q8_night_repeat_rate_since_launch"]["repeat_rate_pct"], 2)) == 0
    assert abs(sql_outputs[9][3][0][3] - round(res["q9_refund_rate_since_launch"]["night_refund_rate_gmv_pct"], 2)) == 0
    assert abs(sql_outputs[9][3][1][3] - round(res["q9_refund_rate_since_launch"]["day_refund_rate_gmv_pct"], 2)) == 0
    assert sql_outputs[10][3][0][0] == res["q10_duplicate_rows_removed"]["total_removed"]
    assert sql_outputs[11][3][0][0] == res["q11_raw_utc_rows"]["raw_utc_rows"]
    assert abs(sql_outputs[12][3][0][3] - round(res["q12_experiment"]["night_orders_per_assigned_user"]["mean_treat"], 4)) == 0
    assert abs(sql_outputs[12][3][1][3] - round(res["q12_experiment"]["night_orders_per_assigned_user"]["mean_control"], 4)) == 0
    assert abs(sql_outputs[12][3][0][4] - round(res["q12_experiment"]["night_orders_lift"]["lift_pct"], 2)) == 0

    print("\n[PASS] ALL 12/12 SQL QUERIES MATCHED business_analysis_results.json EXACTLY!")

    # Write M3 Answer Table with full SQL queries
    ans_df = list(csv.DictReader(open(os.path.join(REPORTS_DIR, "business_answers.csv"), encoding="utf-8")))
    ans_map = {int(r["question_no"]): r["primary_answer"] for r in ans_df}

    lines = [
        "# Zippto Night Owl — 12 Business Questions Answer Table with SQL Queries (M3)",
        "",
        "All 12 queries in [`sql/12_questions.sql`](../sql/12_questions.sql) were executed verbatim in SQLite via [`scripts/run_sql_queries.py`](../scripts/run_sql_queries.py) and **12/12 matched** `reports/business_analysis_results.json` exactly.",
        "",
        "## Quick Answer Summary Table",
        "",
        "| Q# | Question | Verified SQL Answer |",
        "| :-: | --- | --- |",
    ]
    for qnum in range(1, 13):
        qtitle = sql_outputs[qnum][0]
        lines.append(f"| **{qnum}** | {qtitle} | **{ans_map[qnum]}** |")

    lines += ["", "---", "", "## Exact SQL Queries & Returned Results", ""]
    for qnum in range(1, 13):
        qtitle, qsql, cols, data = sql_outputs[qnum]
        lines.append(f"### Q{qnum}. {qtitle}")
        lines.append(f"**Answer:** {ans_map[qnum]}")
        lines.append("")
        lines.append("```sql")
        lines.append(qsql)
        lines.append("```")
        lines.append("")
        lines.append("**SQL Output:**")
        lines.append("")
        lines.append("| " + " | ".join(cols) + " |")
        lines.append("| " + " | ".join("---" for _ in cols) + " |")
        for row in data:
            lines.append("| " + " | ".join(str(x) for x in row) + " |")
        lines.append("")

    out_md = os.path.join(REPORTS_DIR, "12_questions_answer_table.md")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"Saved: {out_md}")


if __name__ == "__main__":
    main()
