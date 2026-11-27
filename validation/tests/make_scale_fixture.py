"""SYNTHETIC scale fixture (performance test only; not FreshRetailNet data)."""
import sys, json, hashlib, numpy as np, pyarrow as pa, pyarrow.parquet as pq, datetime as dt, os
out, n_series, tr_days, ev_days = sys.argv[1], int(sys.argv[2]), 90, 7
rng = np.random.default_rng(1)
def build(day0, ndays):
    s = np.repeat(np.arange(n_series), ndays); d = np.tile(np.arange(ndays) + day0, n_series)
    n = len(s); flags = (rng.random((n, 24)) < 0.1).astype(np.int8)
    hs = np.round(rng.random((n, 24)) * 0.05 * (1 - flags), 4)
    base = np.datetime64("2024-03-28")
    return pa.table({"city_id": pa.array(s % 18), "store_id": pa.array(s // 60), "product_id": pa.array(s % 60),
        "first_category_id": pa.array(s % 6), "dt": pa.array((base + d).astype("datetime64[D]")),
        "sale_amount": pa.array(hs.sum(axis=1)),
        "hours_sale": pa.FixedSizeListArray.from_arrays(pa.array(hs.ravel()), 24).cast(pa.list_(pa.float64())),
        "stock_hour6_22_cnt": pa.array(flags[:, 6:22].sum(axis=1).astype(np.int64)),
        "hours_stock_status": pa.FixedSizeListArray.from_arrays(pa.array(flags.ravel().astype(np.int64)), 24).cast(pa.list_(pa.int64())),
        "discount": pa.array(np.ones(n))})
os.makedirs(f"{out}/data", exist_ok=True); files = []
for name, d0, nd in (("data/train.parquet", 0, tr_days), ("data/eval.parquet", tr_days, ev_days)):
    pq.write_table(build(d0, nd), f"{out}/{name}", row_group_size=100_000)
    b = open(f"{out}/{name}", "rb").read(); files.append({"path": name, "size": len(b), "sha256": hashlib.sha256(b).hexdigest()})
json.dump({"repo": "SYNTHETIC-SCALE", "revision": "e" * 40, "licence": "fixture", "files": files}, open(f"{out}/manifest.json", "w"))
