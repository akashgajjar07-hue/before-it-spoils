-- Business purpose: how often each policy orders, and why (R-CP reason codes) in the measurement window.
SELECT policy, sku, SUM(CASE WHEN final_qty > 0 THEN 1 ELSE 0 END) AS orders_placed, COUNT(*) AS decisions,
       reason, COUNT(*) FILTER (WHERE requires_human_review) AS needs_review
FROM decisions WHERE day > 42 GROUP BY policy, sku, reason ORDER BY policy, sku, reason;
