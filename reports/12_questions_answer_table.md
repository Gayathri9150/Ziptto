# Zippto Night Owl — 12 Business Questions Answer Table with SQL Queries (M3)

All 12 queries in [`sql/12_questions.sql`](../sql/12_questions.sql) were executed verbatim in SQLite via [`scripts/run_sql_queries.py`](../scripts/run_sql_queries.py) and **12/12 matched** `reports/business_analysis_results.json` exactly.

## Quick Answer Summary Table

| Q# | Question | Verified SQL Answer |
| :-: | --- | --- |
| **1** | How many delivered orders are there after cleaning (all 16 weeks)? | **316,981** |
| **2** | Net GMV (GMV minus refunds) by city since launch, ranked. | **#1 Bengaluru (INR 32,123,771.74) > #2 Mumbai (INR 29,164,027.49) > #3 Gurugram (INR 17,017,372.66) > #4 Hyderabad (INR 16,815,852.52)** |
| **3** | What share of orders since launch are night orders (%)? | **16.89%** |
| **4** | Average order value (GMV) of night and day orders since launch. | **Night: INR 475.08 | Day: INR 575.30** |
| **5** | On-time % (delivered within promised minutes) for night and day since launch. | **Night: 80.31% | Day: 66.58%** |
| **6** | Contribution margin per order for night and day since launch | **Night: INR -21.52 | Day: INR 97.17** |
| **7** | Which city has the most negative contribution margin per night order? | **Hyderabad (INR -52.14/order)** |
| **8** | Night repeat rate (% with 2+ night orders among customers with 1+ since launch). | **85.72%** |
| **9** | Refund rate (refunded GMV as % of GMV) for night and day since launch. | **Night: 2.72% | Day: 1.81%** |
| **10** | How many duplicate order rows did you remove? | **3,702** |
| **11** | How many raw rows have timestamps stamped in UTC? | **102,224** |
| **12** | Experiment: night orders per assigned user (free_delivery vs control) & % lift. | **free_delivery: 0.7467 | control: 0.6501 | Lift: +14.85%** |

---

## Exact SQL Queries & Returned Results

### Q1. How many delivered orders are there after cleaning (all 16 weeks)?
**Answer:** 316,981

```sql
SELECT COUNT(*) AS delivered_orders
FROM orders_clean;
```

**SQL Output:**

| delivered_orders |
| --- |
| 316981 |

### Q2. Net GMV (GMV minus refunds) by city since launch, ranked.
**Answer:** #1 Bengaluru (INR 32,123,771.74) > #2 Mumbai (INR 29,164,027.49) > #3 Gurugram (INR 17,017,372.66) > #4 Hyderabad (INR 16,815,852.52)

```sql
WITH city_gross AS (
    SELECT city, SUM(gmv) AS gross_gmv
    FROM orders_clean
    WHERE is_since_launch = 1
    GROUP BY city
),
city_refunds AS (
    SELECT city, SUM(ABS(gmv)) AS refunded_gmv
    FROM refunds_clean
    WHERE is_since_launch = 1
    GROUP BY city
)
SELECT
    ROW_NUMBER() OVER (ORDER BY (g.gross_gmv - COALESCE(r.refunded_gmv, 0)) DESC) AS rank_num,
    g.city,
    ROUND(g.gross_gmv, 2) AS gross_gmv,
    ROUND(COALESCE(r.refunded_gmv, 0), 2) AS refunded_gmv,
    ROUND(g.gross_gmv - COALESCE(r.refunded_gmv, 0), 2) AS net_gmv
FROM city_gross g
LEFT JOIN city_refunds r ON g.city = r.city
ORDER BY net_gmv DESC;
```

**SQL Output:**

| rank_num | city | gross_gmv | refunded_gmv | net_gmv |
| --- | --- | --- | --- | --- |
| 1 | Bengaluru | 32768928.7 | 645156.96 | 32123771.74 |
| 2 | Mumbai | 29750190.0 | 586162.51 | 29164027.49 |
| 3 | Gurugram | 17351666.92 | 334294.26 | 17017372.66 |
| 4 | Hyderabad | 17133019.82 | 317167.3 | 16815852.52 |

### Q3. What share of orders since launch are night orders (%)?
**Answer:** 16.89%

```sql
SELECT
    SUM(CASE WHEN is_night = 1 THEN 1 ELSE 0 END) AS night_orders,
    COUNT(*) AS total_orders,
    ROUND(100.0 * SUM(CASE WHEN is_night = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_share_pct
FROM orders_clean
WHERE is_since_launch = 1;
```

**SQL Output:**

| night_orders | total_orders | night_share_pct |
| --- | --- | --- |
| 29343 | 173726 | 16.89 |

### Q4. Average order value (GMV) of night and day orders since launch.
**Answer:** Night: INR 475.08 | Day: INR 575.30

```sql
SELECT
    CASE WHEN is_night = 1 THEN 'Night' ELSE 'Day' END AS segment,
    COUNT(*) AS orders,
    ROUND(AVG(gmv), 2) AS avg_order_value_gmv
FROM orders_clean
WHERE is_since_launch = 1
GROUP BY is_night
ORDER BY is_night DESC;
```

**SQL Output:**

| segment | orders | avg_order_value_gmv |
| --- | --- | --- |
| Night | 29343 | 475.08 |
| Day | 144383 | 575.3 |

### Q5. On-time % (delivered within promised minutes) for night and day since launch.
**Answer:** Night: 80.31% | Day: 66.58%

```sql
SELECT
    CASE WHEN is_night = 1 THEN 'Night' ELSE 'Day' END AS segment,
    SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) AS on_time_orders,
    COUNT(*) AS total_orders,
    ROUND(100.0 * SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) / COUNT(*), 2) AS on_time_pct
FROM orders_clean
WHERE is_since_launch = 1
GROUP BY is_night
ORDER BY is_night DESC;
```

**SQL Output:**

| segment | on_time_orders | total_orders | on_time_pct |
| --- | --- | --- | --- |
| Night | 23566 | 29343 | 80.31 |
| Day | 96136 | 144383 | 66.58 |

### Q6. Contribution margin per order for night and day since launch
**Answer:** Night: INR -21.52 | Day: INR 97.17

```sql
WITH order_econ AS (
    SELECT
        o.is_night,
        0.22 * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
        c.rider_cost_per_order AS rider_cost,
        7.0 AS packaging_cost
    FROM orders_clean o
    JOIN cost_rider_by_hour c ON o.order_hour_ist = c.hour
    WHERE o.is_since_launch = 1
),
fixed_night AS (
    SELECT COUNT(*) * 2300.0 AS total_night_store_cost
    FROM store_nights
)
SELECT
    CASE WHEN e.is_night = 1 THEN 'Night' ELSE 'Day' END AS segment,
    COUNT(*) AS orders,
    ROUND(SUM(e.net_revenue - e.rider_cost - e.packaging_cost), 2) AS variable_cm_total,
    ROUND(CASE WHEN e.is_night = 1 THEN (SELECT total_night_store_cost FROM fixed_night) ELSE 0.0 END, 2) AS fixed_store_cost,
    ROUND(
        (SUM(e.net_revenue - e.rider_cost - e.packaging_cost)
         - CASE WHEN e.is_night = 1 THEN (SELECT total_night_store_cost FROM fixed_night) ELSE 0.0 END) / COUNT(*),
        2
    ) AS cm_per_order
FROM order_econ e
GROUP BY e.is_night
ORDER BY e.is_night DESC;
```

**SQL Output:**

| segment | orders | variable_cm_total | fixed_store_cost | cm_per_order |
| --- | --- | --- | --- | --- |
| Night | 29343 | 1429286.57 | 2060800.0 | -21.52 |
| Day | 144383 | 14030313.76 | 0.0 | 97.17 |

### Q7. Which city has the most negative contribution margin per night order?
**Answer:** Hyderabad (INR -52.14/order)

```sql
WITH city_var AS (
    SELECT
        o.city,
        COUNT(*) AS night_orders,
        SUM(0.22 * (o.gmv - o.discount) + o.delivery_fee - c.rider_cost_per_order - 7.0) AS var_cm
    FROM orders_clean o
    JOIN cost_rider_by_hour c ON o.order_hour_ist = c.hour
    WHERE o.is_since_launch = 1 AND o.is_night = 1
    GROUP BY o.city
),
city_fixed AS (
    SELECT city, COUNT(*) * 2300.0 AS fixed_cost
    FROM store_nights
    GROUP BY city
)
SELECT
    f.city,
    COALESCE(v.night_orders, 0) AS night_orders,
    ROUND(COALESCE(v.var_cm, 0) - f.fixed_cost, 2) AS total_night_cm,
    ROUND((COALESCE(v.var_cm, 0) - f.fixed_cost) / NULLIF(v.night_orders, 0), 2) AS cm_per_night_order
FROM city_fixed f
LEFT JOIN city_var v ON f.city = v.city
ORDER BY cm_per_night_order ASC;
```

**SQL Output:**

| city | night_orders | total_night_cm | cm_per_night_order |
| --- | --- | --- | --- |
| Hyderabad | 5061 | -263896.17 | -52.14 |
| Gurugram | 5239 | -265379.95 | -50.65 |
| Mumbai | 8973 | -84421.58 | -9.41 |
| Bengaluru | 10070 | -17815.72 | -1.77 |

### Q8. Night repeat rate (% with 2+ night orders among customers with 1+ since launch).
**Answer:** 85.72%

```sql
WITH per_cust AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM orders_clean
    WHERE is_since_launch = 1 AND is_night = 1
    GROUP BY customer_id
)
SELECT
    SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
    COUNT(*) AS total_night_customers,
    ROUND(100.0 * SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS repeat_rate_pct
FROM per_cust;
```

**SQL Output:**

| repeat_customers | total_night_customers | repeat_rate_pct |
| --- | --- | --- |
| 7687 | 8968 | 85.72 |

### Q9. Refund rate (refunded GMV as % of GMV) for night and day since launch.
**Answer:** Night: 2.72% | Day: 1.81%

```sql
WITH gross AS (
    SELECT is_night, SUM(gmv) AS gross_gmv
    FROM orders_clean
    WHERE is_since_launch = 1
    GROUP BY is_night
),
refs AS (
    SELECT is_night, SUM(ABS(gmv)) AS refunded_gmv
    FROM refunds_clean
    WHERE is_since_launch = 1
    GROUP BY is_night
)
SELECT
    CASE WHEN g.is_night = 1 THEN 'Night' ELSE 'Day' END AS segment,
    ROUND(COALESCE(r.refunded_gmv, 0), 2) AS refunded_gmv,
    ROUND(g.gross_gmv, 2) AS gross_gmv,
    ROUND(100.0 * COALESCE(r.refunded_gmv, 0) / g.gross_gmv, 2) AS refund_rate_gmv_pct
FROM gross g
LEFT JOIN refs r ON g.is_night = r.is_night
ORDER BY g.is_night DESC;
```

**SQL Output:**

| segment | refunded_gmv | gross_gmv | refund_rate_gmv_pct |
| --- | --- | --- | --- |
| Night | 378998.28 | 13940154.26 | 2.72 |
| Day | 1503782.75 | 83063651.18 | 1.81 |

### Q10. How many duplicate order rows did you remove?
**Answer:** 3,702

```sql
SELECT COUNT(*) AS duplicate_rows_removed
FROM removed_duplicates;
```

**SQL Output:**

| duplicate_rows_removed |
| --- |
| 3702 |

### Q11. How many raw rows have timestamps stamped in UTC?
**Answer:** 102,224

```sql
SELECT COUNT(*) AS raw_utc_rows
FROM raw_orders_audit
WHERE created_at LIKE '%Z';
```

**SQL Output:**

| raw_utc_rows |
| --- |
| 102224 |

### Q12. Experiment: night orders per assigned user (free_delivery vs control) & % lift.
**Answer:** free_delivery: 0.7467 | control: 0.6501 | Lift: +14.85%

```sql
WITH user_orders AS (
    SELECT
        e.customer_id,
        e.experiment_group,
        COUNT(o.order_id) AS night_orders
    FROM experiment_assignment e
    LEFT JOIN orders_clean o
      ON e.customer_id = o.customer_id
     AND o.is_since_launch = 1
     AND o.is_night = 1
    GROUP BY e.customer_id, e.experiment_group
),
grp AS (
    SELECT
        experiment_group,
        COUNT(*) AS assigned_users,
        SUM(night_orders) AS total_night_orders,
        1.0 * SUM(night_orders) / COUNT(*) AS orders_per_user
    FROM user_orders
    GROUP BY experiment_group
)
SELECT
    experiment_group,
    assigned_users,
    total_night_orders,
    ROUND(orders_per_user, 4) AS orders_per_assigned_user,
    ROUND(
        100.0 * (
            (SELECT orders_per_user FROM grp WHERE experiment_group = 'free_delivery')
            / (SELECT orders_per_user FROM grp WHERE experiment_group = 'control') - 1.0
        ),
        2
    ) AS pct_lift_free_vs_control
FROM grp
ORDER BY experiment_group DESC;
```

**SQL Output:**

| experiment_group | assigned_users | total_night_orders | orders_per_assigned_user | pct_lift_free_vs_control |
| --- | --- | --- | --- | --- |
| free_delivery | 21098 | 15754 | 0.7467 | 14.85 |
| control | 20902 | 13589 | 0.6501 | 14.85 |
