-- P28 — gold dimensions. Rebuilt from silver on every pipeline run
-- (DELETE + INSERT), so a re-run converges on the same dimensions.

DELETE FROM dim_date;
-- A real calendar from the first to the last silver date, including
-- days with no orders: Power BI time intelligence (DATEADD) needs a
-- contiguous date table, and a zero-order day is a real day.
INSERT INTO dim_date (order_date, year, month, month_name, day, weekday, is_weekend)
WITH RECURSIVE cal(d) AS (
    SELECT MIN(order_date) FROM silver_orders
    UNION ALL
    SELECT date(d, '+1 day') FROM cal
    WHERE d < (SELECT MAX(order_date) FROM silver_orders)
)
SELECT
    d,
    CAST(strftime('%Y', d) AS INTEGER),
    CAST(strftime('%m', d) AS INTEGER),
    CASE CAST(strftime('%m', d) AS INTEGER)
        WHEN 1 THEN 'January' WHEN 2 THEN 'February' WHEN 3 THEN 'March'
        WHEN 4 THEN 'April' WHEN 5 THEN 'May' WHEN 6 THEN 'June'
        WHEN 7 THEN 'July' WHEN 8 THEN 'August' WHEN 9 THEN 'September'
        WHEN 10 THEN 'October' WHEN 11 THEN 'November'
        WHEN 12 THEN 'December' END,
    CAST(strftime('%d', d) AS INTEGER),
    CASE CAST(strftime('%w', d) AS INTEGER)
        WHEN 0 THEN 'Sunday' WHEN 1 THEN 'Monday' WHEN 2 THEN 'Tuesday'
        WHEN 3 THEN 'Wednesday' WHEN 4 THEN 'Thursday'
        WHEN 5 THEN 'Friday' WHEN 6 THEN 'Saturday' END,
    -- is_weekend is Friday-Sunday in this market (the shop's busy
    -- days): strftime('%w') 0=Sunday, 5=Friday, 6=Saturday. The
    -- generator gives Fri/Sat/Sun the higher order volume, and the
    -- README states the same definition, so the flag must match it.
    CASE WHEN CAST(strftime('%w', d) AS INTEGER) IN (0, 5, 6) THEN 1 ELSE 0 END
FROM cal
WHERE d IS NOT NULL
ORDER BY d;

DELETE FROM dim_product;
-- Latest silver row per product wins for name/category/price, so a
-- renamed or repriced product shows its current values, not the
-- lexicographic maximum.
INSERT INTO dim_product (product_id, product_name, category, unit_price_pkr)
SELECT s.product_id, s.product_name, s.category, s.unit_price_pkr
FROM silver_orders s
WHERE s.rowid = (SELECT s2.rowid FROM silver_orders s2
                 WHERE s2.product_id = s.product_id
                 ORDER BY s2.order_date DESC, s2.rowid DESC LIMIT 1);

DELETE FROM dim_channel;
INSERT INTO dim_channel (channel)
SELECT DISTINCT channel FROM silver_orders ORDER BY channel;

DELETE FROM dim_customer;
INSERT INTO dim_customer (customer_id, orders, total_spent_pkr)
SELECT customer_id, COUNT(*), ROUND(SUM(line_total_pkr), 2)
FROM silver_orders
GROUP BY customer_id;
