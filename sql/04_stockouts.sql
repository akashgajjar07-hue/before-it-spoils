-- Business purpose: stockout frequency and duration (operating hours 07:00-22:59 with no sellable stock at start of hour).
SELECT policy, store, sku, COUNT(*) AS days, SUM(CASE WHEN unavailable_hours > 0 THEN 1 ELSE 0 END) AS stockout_days,
       ROUND(AVG(unavailable_hours), 2) AS mean_unavailable_hours, SUM(lost) AS lost_units
FROM daily WHERE day > 42 GROUP BY ALL ORDER BY stockout_days DESC;
