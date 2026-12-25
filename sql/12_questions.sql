-- ============================================================================
-- Zippto Night Owl — Verified SQL Queries for All 12 Business Questions (M3)
-- Dialect: Standard SQL (SQLite-compatible, executed via scripts/run_sql_queries.py)
--
-- Definitions:
--   Night        = order_hour_ist BETWEEN 0 AND 3  (00:00–03:59 IST)
--   Since launch = is_since_launch = 1             (>= 2026-09-28 00:00:00 IST)
--   Tables:
--     orders_clean(order_id, customer_id, store_id, rider_id, city,
--                  created_at_ist, order_date_ist, order_hour_ist,
--                  is_night, is_since_launch, gmv, discount, delivery_fee,
--                  promised_minutes, delivered_minutes)
--     refunds_clean(refund_order_id, parent_order_id, city, is_night,
--                   is_since_launch, gmv)   -- gmv is negative
--     stores(store_id, city, night_enabled)
--     cost_rider_by_hour(hour, rider_cost_per_order)
--     experiment_assignment(customer_id, experiment_group)
--     removed_duplicates(order_id, duplicate_reason, is_test)
--     raw_orders_audit(created_at, source_system, status)
--     store_nights(store_id, city, night_date)  -- complete 16 x 56 = 896 grid
-- ============================================================================

-- Q1: How many delivered orders are there after cleaning (all 16 weeks)?
SELECT COUNT(*) AS delivered_orders
FROM orders_clean;

-- Q2: Net GMV (GMV minus refunds) by city since launch, ranked.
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

-- Q3: What share of orders since launch are night orders (%)?
SELECT
    SUM(CASE WHEN is_night = 1 THEN 1 ELSE 0 END) AS night_orders,
    COUNT(*) AS total_orders,
    ROUND(100.0 * SUM(CASE WHEN is_night = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_share_pct
FROM orders_clean
WHERE is_since_launch = 1;

-- Q4: Average order value (GMV) of night and day orders since launch.
SELECT
    CASE WHEN is_night = 1 THEN 'Night' ELSE 'Day' END AS segment,
    COUNT(*) AS orders,
    ROUND(AVG(gmv), 2) AS avg_order_value_gmv
FROM orders_clean
WHERE is_since_launch = 1
GROUP BY is_night
ORDER BY is_night DESC;

-- Q5: On-time % (delivered within promised minutes) for night and day since launch.
SELECT
    CASE WHEN is_night = 1 THEN 'Night' ELSE 'Day' END AS segment,
    SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) AS on_time_orders,
    COUNT(*) AS total_orders,
    ROUND(100.0 * SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) / COUNT(*), 2) AS on_time_pct
FROM orders_clean
WHERE is_since_launch = 1
GROUP BY is_night
ORDER BY is_night DESC;

-- Q6: Contribution margin per order for night and day since launch
--     (including ALL 896 night-enabled store-nights, even if 0 orders).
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

-- Q7: Which city has the most negative contribution margin per night order?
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

-- Q8: Night repeat rate (% with 2+ night orders among customers with 1+ since launch).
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

-- Q9: Refund rate (refunded GMV as % of GMV) for night and day since launch.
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

-- Q10: How many duplicate order rows did you remove?
SELECT COUNT(*) AS duplicate_rows_removed
FROM removed_duplicates;

-- Q11: How many raw rows have timestamps stamped in UTC?
SELECT COUNT(*) AS raw_utc_rows
FROM raw_orders_audit
WHERE created_at LIKE '%Z';

-- Q12: Experiment: night orders per assigned user (free_delivery vs control) & % lift.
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
