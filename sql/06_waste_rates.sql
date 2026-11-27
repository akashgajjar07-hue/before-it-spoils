-- Business purpose: waste rate = expired units (incl. expired in Hold) / (opening sellable + received), holdout.
SELECT policy, sku, target, SUM(wasted_expiry + wasted_in_hold) AS waste_numerator, SUM(opening_sellable + received) AS waste_denominator,
       ROUND(SUM(wasted_expiry + wasted_in_hold) / NULLIF(SUM(opening_sellable + received), 0), 4) AS waste_rate
FROM run_records WHERE kind = 'holdout' GROUP BY ALL ORDER BY sku, target, policy;
