USE amazon_india_analytics;

-- 1. Annual delivered sales and delivered order count
SELECT YEAR(order_date) AS sales_year,
       SUM(CASE WHEN return_status='Delivered' THEN final_amount_inr ELSE 0 END) AS delivered_sales_inr,
       COUNT(DISTINCT CASE WHEN return_status='Delivered' THEN transaction_id END) AS delivered_orders
FROM transactions GROUP BY YEAR(order_date) ORDER BY sales_year;

-- 2. Category performance (delivered sales and delivered orders)
SELECT category,
       COUNT(DISTINCT CASE WHEN return_status='Delivered' THEN transaction_id END) AS delivered_orders,
       SUM(CASE WHEN return_status='Delivered' THEN final_amount_inr ELSE 0 END) AS delivered_sales_inr
FROM transactions GROUP BY category ORDER BY delivered_sales_inr DESC;

-- 3. Top 10 states by delivered sales
SELECT customer_state,
       COUNT(DISTINCT CASE WHEN return_status='Delivered' THEN transaction_id END) AS delivered_orders,
       SUM(CASE WHEN return_status='Delivered' THEN final_amount_inr ELSE 0 END) AS delivered_sales_inr
FROM transactions GROUP BY customer_state ORDER BY delivered_sales_inr DESC LIMIT 10;

-- 4. Delivered payment mix by order count and sales value
SELECT payment_method,
       COUNT(DISTINCT CASE WHEN return_status='Delivered' THEN transaction_id END) AS delivered_orders,
       SUM(CASE WHEN return_status='Delivered' THEN final_amount_inr ELSE 0 END) AS delivered_sales_inr
FROM transactions GROUP BY payment_method ORDER BY delivered_sales_inr DESC;

-- 5. Festival flag/name consistency check
SELECT is_festival_sale, COUNT(*) AS rows_total,
       SUM(CASE WHEN festival_name IS NOT NULL AND TRIM(festival_name)<>'' THEN 1 ELSE 0 END) AS rows_with_festival_name
FROM transactions GROUP BY is_festival_sale;

-- 6. Return rate by category; cancelled orders are excluded
SELECT category,
       SUM(CASE WHEN return_status='Returned' THEN 1 ELSE 0 END) AS returned_orders,
       SUM(CASE WHEN return_status IN ('Delivered','Returned') THEN 1 ELSE 0 END) AS eligible_orders,
       ROUND(100.0*SUM(CASE WHEN return_status='Returned' THEN 1 ELSE 0 END)/NULLIF(SUM(CASE WHEN return_status IN ('Delivered','Returned') THEN 1 ELSE 0 END),0),2) AS return_rate_pct
FROM transactions GROUP BY category ORDER BY return_rate_pct DESC;

-- 7. Average delivery time by delivery type among delivered orders
SELECT delivery_type, AVG(delivery_days) AS avg_delivery_days,
       COUNT(delivery_days) AS orders_with_delivery_days
FROM transactions WHERE return_status='Delivered' GROUP BY delivery_type ORDER BY avg_delivery_days;

-- 8. Top 10 products by delivered sales and delivered orders
SELECT product_id, MAX(product_name) AS product_name,
       SUM(CASE WHEN return_status='Delivered' THEN final_amount_inr ELSE 0 END) AS delivered_sales_inr,
       COUNT(DISTINCT CASE WHEN return_status='Delivered' THEN transaction_id END) AS delivered_orders
FROM transactions GROUP BY product_id ORDER BY delivered_sales_inr DESC LIMIT 10;
