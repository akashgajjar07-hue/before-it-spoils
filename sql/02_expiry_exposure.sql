-- Business purpose: expiry exposure — sellable units on hand at decision time with 1 day of life left.
SELECT policy, store, sku, day, on_hand,
       COALESCE(TRY_CAST(json_extract(age_distribution, '$."1"') AS INTEGER), 0) AS units_expiring_tomorrow,
       ROUND(COALESCE(TRY_CAST(json_extract(age_distribution, '$."1"') AS DOUBLE), 0) / NULLIF(on_hand, 0), 3) AS exposure_share
FROM decisions WHERE on_hand > 0 ORDER BY exposure_share DESC NULLS LAST LIMIT 200;
