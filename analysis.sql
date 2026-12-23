-- SQLite-compatible analysis queries.
-- Run after importing data/*.csv as tables:
-- campaigns, sales, products, returns

-- 1. Campaign performance and ROAS
SELECT c.campaign_name, c.channel, c.spend,
       COUNT(DISTINCT s.order_id) AS orders,
       ROUND(SUM(s.revenue), 2) AS revenue,
       ROUND(SUM(s.revenue) / NULLIF(c.spend, 0), 2) AS roas
FROM campaigns c
LEFT JOIN sales s ON c.campaign_id = s.campaign_id
GROUP BY c.campaign_id, c.campaign_name, c.channel, c.spend
ORDER BY roas DESC;

-- 2. Product return rate by order (returns / orders containing product)
WITH product_sales AS (
    SELECT product_id, COUNT(DISTINCT order_id) AS sales_orders,
           SUM(quantity) AS units_sold
    FROM sales
    GROUP BY product_id
),
product_returns AS (
    SELECT product_id, COUNT(DISTINCT return_id) AS return_count
    FROM returns
    GROUP BY product_id
)
SELECT p.product_name, ps.sales_orders, ps.units_sold,
       COALESCE(pr.return_count, 0) AS return_count,
       ROUND(1.0 * COALESCE(pr.return_count, 0) /
             NULLIF(ps.sales_orders, 0), 4) AS return_rate_per_order
FROM products p
LEFT JOIN product_sales ps ON p.product_id = ps.product_id
LEFT JOIN product_returns pr ON p.product_id = pr.product_id
ORDER BY return_rate_per_order DESC;

-- 3. Most common return reasons
SELECT return_reason, COUNT(*) AS returns
FROM returns
GROUP BY return_reason
ORDER BY returns DESC;

-- 4. Monthly revenue trend
SELECT strftime('%Y-%m', order_date) AS sales_month,
       ROUND(SUM(revenue), 2) AS revenue,
       COUNT(DISTINCT order_id) AS orders
FROM sales
GROUP BY strftime('%Y-%m', order_date)
ORDER BY sales_month;
