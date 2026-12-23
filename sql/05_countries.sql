-- Net revenue by country, with each country's share of the total.
SELECT country, COUNT(DISTINCT customer_id) AS customers, ROUND(SUM(revenue), 2) AS revenue,
       ROUND(100.0 * SUM(revenue) / SUM(SUM(revenue)) OVER (), 1) AS share_pct
FROM lines
GROUP BY country
ORDER BY revenue DESC
LIMIT 10;
