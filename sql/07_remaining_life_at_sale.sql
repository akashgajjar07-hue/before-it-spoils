-- Business purpose: freshness delivered to customers — mean remaining sellable life at the moment of sale.
SELECT policy, sku, SUM(life_num) AS life_days_numerator, SUM(life_den) AS units_sold_denominator,
       ROUND(SUM(life_num) / NULLIF(SUM(life_den), 0), 2) AS mean_remaining_life_at_sale_days
FROM run_records WHERE kind = 'holdout' AND target = 0.95 GROUP BY ALL ORDER BY sku, policy;
