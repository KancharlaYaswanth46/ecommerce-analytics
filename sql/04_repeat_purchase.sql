-- How soon do customers come back? LEAD finds each customer's next order date.
WITH orders AS (
    SELECT DISTINCT customer_id, DATE(invoice_date) AS order_date
    FROM lines
    WHERE customer_id IS NOT NULL AND NOT is_cancelled
), next_order AS (
    SELECT customer_id, order_date,
           LEAD(order_date) OVER (PARTITION BY customer_id ORDER BY order_date) AS next_date,
           ROW_NUMBER()     OVER (PARTITION BY customer_id ORDER BY order_date) AS order_number
    FROM orders
)
-- First orders only, and only those with at least 90 days of data after them.
SELECT COUNT(*) AS customers,
       ROUND(100.0 * AVG(COALESCE(JULIANDAY(next_date) - JULIANDAY(order_date) <= 30, 0)), 1) AS back_in_30_days_pct,
       ROUND(100.0 * AVG(COALESCE(JULIANDAY(next_date) - JULIANDAY(order_date) <= 60, 0)), 1) AS back_in_60_days_pct,
       ROUND(100.0 * AVG(COALESCE(JULIANDAY(next_date) - JULIANDAY(order_date) <= 90, 0)), 1) AS back_in_90_days_pct
FROM next_order
WHERE order_number = 1 AND order_date <= DATE('2011-12-09', '-90 days');
