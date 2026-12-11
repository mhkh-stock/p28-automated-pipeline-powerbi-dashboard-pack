-- t08: every silver date is a real calendar date. There is no fixed
-- window: tomorrow's daily file must load, so any valid date passes.
SELECT order_id, order_date FROM silver_orders
WHERE date(order_date) IS NULL OR order_date <> date(order_date);
