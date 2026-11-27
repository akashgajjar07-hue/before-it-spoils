-- Business purpose: auditable lot-level movement totals; every unit must have exactly one destination.
SELECT policy, store, sku, event, COUNT(*) AS movements, SUM(qty) AS units
FROM lot_events GROUP BY ALL ORDER BY policy, store, sku, event;
