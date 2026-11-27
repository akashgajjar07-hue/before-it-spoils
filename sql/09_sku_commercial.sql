-- Business purpose: SKU-level commercial performance per policy (AED, all holdout seeds, primary target).
SELECT policy, sku, ROUND(SUM(revenue), 2) AS revenue_aed, ROUND(SUM(cogs), 2) AS cogs_aed, ROUND(SUM(write_off), 2) AS write_off_aed,
       ROUND(SUM(holding), 2) AS holding_aed, ROUND(SUM(contribution), 2) AS contribution_aed,
       ROUND(SUM(memo_lost_sales_margin), 2) AS memo_lost_sales_margin_aed
FROM run_records WHERE kind = 'holdout' AND target = 0.95 GROUP BY ALL ORDER BY sku, policy;
