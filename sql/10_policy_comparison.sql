-- Business purpose: per-seed paired network comparison of each policy against P0 (holdout, primary target).
WITH net AS (
  SELECT policy, seed, SUM(sold) / NULLIF(SUM(demand), 0) AS fill,
         SUM(wasted_expiry + wasted_in_hold) / NULLIF(SUM(opening_sellable + received), 0) AS waste_rate, SUM(contribution) AS contribution
  FROM run_records WHERE kind = 'holdout' AND target = 0.95 GROUP BY policy, seed)
SELECT n.policy, COUNT(*) AS seeds, ROUND(AVG(n.fill - b.fill) * 100, 3) AS mean_fill_diff_pp,
       ROUND(AVG(n.waste_rate - b.waste_rate) * 100, 3) AS mean_waste_diff_pp, ROUND(AVG(n.contribution - b.contribution), 2) AS mean_contribution_diff_aed
FROM net n JOIN net b ON b.policy = 'P0' AND b.seed = n.seed GROUP BY n.policy ORDER BY n.policy;
