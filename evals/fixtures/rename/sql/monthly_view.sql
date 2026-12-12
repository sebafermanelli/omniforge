CREATE VIEW monthly_orders AS
SELECT id, customer_name, total
FROM orders
WHERE created_at >= date_trunc('month', now());
