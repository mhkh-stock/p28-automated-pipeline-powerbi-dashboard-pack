-- t14: the four aggregating marts add up to the fact table (revenue,
-- orders and units; mart_top_products is a top-10 slice, excluded).
SELECT 1 AS violation
WHERE ABS((SELECT COALESCE(SUM(revenue_pkr), 0) FROM mart_sales_by_day)
        - (SELECT COALESCE(SUM(line_total_pkr), 0) FROM fact_orders)) > 0.01
   OR ABS((SELECT COALESCE(SUM(revenue_pkr), 0) FROM mart_sales_by_channel)
        - (SELECT COALESCE(SUM(line_total_pkr), 0) FROM fact_orders)) > 0.01
   OR ABS((SELECT COALESCE(SUM(revenue_pkr), 0) FROM mart_sales_by_category)
        - (SELECT COALESCE(SUM(line_total_pkr), 0) FROM fact_orders)) > 0.01
   OR ABS((SELECT COALESCE(SUM(revenue_pkr), 0) FROM mart_sales_by_month)
        - (SELECT COALESCE(SUM(line_total_pkr), 0) FROM fact_orders)) > 0.01
   OR (SELECT COALESCE(SUM(orders), 0) FROM mart_sales_by_day)
   <> (SELECT COUNT(*) FROM fact_orders)
   OR (SELECT COALESCE(SUM(orders), 0) FROM mart_sales_by_channel)
   <> (SELECT COUNT(*) FROM fact_orders)
   OR (SELECT COALESCE(SUM(orders), 0) FROM mart_sales_by_category)
   <> (SELECT COUNT(*) FROM fact_orders)
   OR (SELECT COALESCE(SUM(orders), 0) FROM mart_sales_by_month)
   <> (SELECT COUNT(*) FROM fact_orders)
   OR (SELECT COALESCE(SUM(units), 0) FROM mart_sales_by_day)
   <> (SELECT COALESCE(SUM(quantity), 0) FROM fact_orders)
   OR (SELECT COALESCE(SUM(units), 0) FROM mart_sales_by_category)
   <> (SELECT COALESCE(SUM(quantity), 0) FROM fact_orders);
