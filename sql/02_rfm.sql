-- RFM: score each customer 1-5 on recency, frequency and monetary value
-- (NTILE), then place them in one of five segments.
WITH customer AS (
    SELECT customer_id,
           CAST(JULIANDAY('2011-12-10')
                - JULIANDAY(MAX(CASE WHEN NOT is_cancelled THEN invoice_date END)) AS INT) AS recency_days,
           COUNT(DISTINCT CASE WHEN NOT is_cancelled THEN invoice END) AS frequency,
           SUM(revenue) AS monetary
    FROM lines
    WHERE customer_id IS NOT NULL
    GROUP BY customer_id
    HAVING frequency > 0 AND ROUND(monetary, 2) > 0
), scored AS (
    SELECT *,
           NTILE(5) OVER (ORDER BY recency_days DESC, customer_id)    AS r,
           NTILE(5) OVER (ORDER BY frequency, monetary, customer_id)  AS f,
           NTILE(5) OVER (ORDER BY monetary, customer_id)             AS m
    FROM customer
)
SELECT customer_id, recency_days, frequency, ROUND(monetary, 2) AS monetary, r, f, m,
       CASE WHEN r >= 4 AND f >= 4 THEN 'Champions'
            WHEN r >= 3 AND f >= 3 THEN 'Loyal'
            WHEN r >= 3            THEN 'New or occasional'
            WHEN f >= 3            THEN 'At risk'
            ELSE                        'Lost' END AS segment
FROM scored
ORDER BY customer_id;
