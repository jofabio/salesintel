-- Indicadores por mês: valores em reais.
SELECT substr(sold_on, 1, 7) AS month,
       SUM(gross_cents - discount_cents) / 100.0 AS net_revenue,
       SUM(gross_cents - discount_cents - cost_cents) / 100.0 AS gross_profit,
       COUNT(*) AS sales
FROM sales GROUP BY month ORDER BY month;

-- Ranking de produtos, com JOIN e margem ponderada.
SELECT p.name, p.category, SUM(s.quantity) AS units,
       SUM(s.gross_cents-s.discount_cents)/100.0 AS revenue,
       ROUND(100.0 * SUM(s.gross_cents-s.discount_cents-s.cost_cents)
             / NULLIF(SUM(s.gross_cents-s.discount_cents), 0),2) AS margin_pct
FROM sales s JOIN products p ON p.id=s.product_id
GROUP BY p.id ORDER BY revenue DESC;

-- Participação por região usando CTE e window function.
WITH regional AS (
  SELECT region, SUM(gross_cents-discount_cents) AS revenue FROM sales GROUP BY region
)
SELECT region, revenue / 100.0 AS revenue_brl,
       ROUND(100.0*revenue/NULLIF(SUM(revenue) OVER (),0),2) AS share_pct
FROM regional ORDER BY revenue DESC;
