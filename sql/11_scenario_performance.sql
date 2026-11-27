-- Business purpose: stress and sensitivity scenarios — where do the advanced policies fail?
SELECT scenario, policy, ROUND(SUM(sold) / NULLIF(SUM(demand), 0), 4) AS fill,
       ROUND(SUM(wasted_expiry + wasted_in_hold) / NULLIF(SUM(opening_sellable + received), 0), 4) AS waste_rate,
       ROUND(SUM(contribution) / COUNT(DISTINCT seed), 2) AS contribution_per_seed_aed,
       SUM(rcp_CAP_OVERRIDE_FOR_AVAILABILITY) AS cap_overrides, SUM(rcp_DEFERRED_BY_CAP) AS deferred_orders
FROM run_records WHERE kind = 'stress' GROUP BY ALL ORDER BY scenario, policy;
