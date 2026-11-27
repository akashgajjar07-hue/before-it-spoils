-- Business purpose: how old is stock when it leaves? Units leaving each lot by remaining life bucket.
SELECT policy, sku,
       CASE WHEN last_sellable_day - receipt_day + 1 <= 2 THEN '1-2 days life at receipt'
            WHEN last_sellable_day - receipt_day + 1 <= 5 THEN '3-5 days'
            WHEN last_sellable_day - receipt_day + 1 <= 10 THEN '6-10 days' ELSE '11+ days' END AS life_bucket,
       COUNT(*) AS lots, SUM(qty_received) AS units_received, SUM(flow_SOLD) AS units_sold, SUM(flow_W + flow_WH) AS units_expired
FROM lots GROUP BY ALL ORDER BY policy, sku, life_bucket;
