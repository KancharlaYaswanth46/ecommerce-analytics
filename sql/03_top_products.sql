-- Top 5 products by net revenue in each full year (RANK within each year).
WITH product AS (
    SELECT CASE WHEN month < '2010-12' THEN 'Dec 2009 - Nov 2010'
                ELSE 'Dec 2010 - Nov 2011' END AS period,
           stock_code, MAX(description) AS description,
           SUM(quantity) AS units, SUM(revenue) AS revenue
    FROM lines
    WHERE month < '2011-12'
    GROUP BY 1, 2
), ranked AS (
    SELECT *, RANK() OVER (PARTITION BY period ORDER BY revenue DESC) AS position
    FROM product
)
SELECT period, position, stock_code, description, units, ROUND(revenue, 2) AS revenue
FROM ranked WHERE position <= 5
ORDER BY period, position;
