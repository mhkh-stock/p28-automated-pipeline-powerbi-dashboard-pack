-- t12: dim_date is a contiguous calendar from the first to the last
-- silver date (zero-order days included), covering every fact date.
SELECT 1 AS violation
WHERE (SELECT COUNT(*) FROM dim_date)
      <> COALESCE((SELECT CAST(julianday(MAX(order_date))
                                - julianday(MIN(order_date)) + 1 AS INTEGER)
                   FROM silver_orders), 0)
   OR EXISTS (SELECT 1 FROM fact_orders f
              WHERE f.order_date NOT IN (SELECT order_date FROM dim_date));
