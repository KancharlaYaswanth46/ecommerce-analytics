-- Keep real product lines: product codes start with five digits (this drops
-- postage, fees, manual adjustments and test entries) and have a positive price.
-- Cancelled invoices start with 'C' and have negative quantities, so they are
-- kept as negative revenue. All revenue in this project is net of cancellations.
DROP TABLE IF EXISTS lines;
CREATE TABLE lines AS
SELECT invoice, stock_code, TRIM(description) AS description, quantity, price,
       quantity * price             AS revenue,
       invoice LIKE 'C%'            AS is_cancelled,
       invoice_date,
       SUBSTR(invoice_date, 1, 7)   AS month,
       customer_id, country
FROM raw_lines
WHERE stock_code GLOB '[0-9][0-9][0-9][0-9][0-9]*'
  AND price > 0
  AND (quantity > 0 OR invoice LIKE 'C%');
CREATE INDEX idx_lines_customer ON lines (customer_id);
CREATE INDEX idx_lines_month ON lines (month);
