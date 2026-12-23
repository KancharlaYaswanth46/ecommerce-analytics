-- Monthly revenue with month-on-month and year-on-year growth (LAG),
-- and a 3-month moving average. December 2011 is left out: it stops on the 9th.
WITH monthly AS (
    SELECT month,
           SUM(revenue)                                              AS revenue,
           COUNT(DISTINCT CASE WHEN NOT is_cancelled THEN invoice END) AS orders,
           COUNT(DISTINCT CASE WHEN NOT is_cancelled THEN customer_id END) AS customers
    FROM lines
    WHERE month < '2011-12'
    GROUP BY month
)
SELECT month, ROUND(revenue, 2) AS revenue, orders, customers,
       ROUND(100.0 * (revenue / LAG(revenue) OVER w - 1), 1)     AS mom_growth_pct,
       ROUND(100.0 * (revenue / LAG(revenue, 12) OVER w - 1), 1) AS yoy_growth_pct,
       ROUND(AVG(revenue) OVER (ORDER BY month ROWS 2 PRECEDING), 2) AS moving_avg_3m
FROM monthly
WINDOW w AS (ORDER BY month)
ORDER BY month;
