-- Business purpose: pooled unit fill rate (numerator and denominator exposed) by policy at each target, holdout only.
SELECT policy, target, SUM(sold) AS fill_numerator_sold, SUM(demand) AS fill_denominator_demand,
       ROUND(SUM(sold) / NULLIF(SUM(demand), 0), 4) AS unit_fill_rate
FROM run_records WHERE kind = 'holdout' GROUP BY ALL ORDER BY target, policy;
