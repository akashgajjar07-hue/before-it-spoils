"""Stream only the selected series from the TRAIN split (never the eval split's outcomes)."""
from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.dataset as ds

from .frn import inspector_module


def selected_series(csv_path: Path) -> list:
    with open(csv_path) as f:
        return [(int(r["store_id"]), int(r["product_id"]), r.get("first_category_id", "NA")) for r in csv.DictReader(f)]


def train_files(snapshot: dict) -> list:
    mod = inspector_module()
    files = [snapshot["data_root"] / f["path"] for f in snapshot["manifest"]["files"] if mod.classify_split(f["path"]) == "train"]
    if not files:
        raise RuntimeError("no train split files in the authenticated manifest")
    return files


def read_train_series(snapshot: dict, series: list) -> dict:
    """Return {(store, product): {"dates": int days, "weekday", "hours_sale" [n,24], "flags" [n,24], "sale", "category"}}."""
    mod = inspector_module()
    stores = sorted({s for s, _, _ in series})
    prods = sorted({p for _, p, _ in series})
    wanted = {(s, p): c for s, p, c in series}
    dset = ds.dataset([str(f) for f in train_files(snapshot)], format="parquet")
    flt = ds.field("store_id").isin(stores) & ds.field("product_id").isin(prods)
    cols = ["store_id", "product_id", "dt", "sale_amount", "hours_sale", "hours_stock_status"]
    acc = {}
    for batch in dset.to_batches(columns=cols, filter=flt, batch_size=100_000):
        st = np.asarray(batch.column("store_id").to_numpy(zero_copy_only=False), dtype=np.int64)
        pr = np.asarray(batch.column("product_id").to_numpy(zero_copy_only=False), dtype=np.int64)
        dcol = batch.column("dt")
        dts = dcol if pa.types.is_date(dcol.type) else pc.cast(dcol, pa.date32())
        day = np.asarray(dts.cast(pa.int32()).to_numpy(zero_copy_only=False), dtype=np.int64)
        hs, hs_st = mod.list_matrix(batch.column("hours_sale"))
        fl, fl_st = mod.list_matrix(batch.column("hours_stock_status"))
        sale = np.asarray(batch.column("sale_amount").cast(pa.float64()).to_numpy(zero_copy_only=False))
        for i in range(batch.num_rows):
            key = (int(st[i]), int(pr[i]))
            if key not in wanted or hs_st[i] != 0 or fl_st[i] != 0:
                continue
            acc.setdefault(key, []).append((int(day[i]), hs[i], fl[i], float(sale[i])))
    out = {}
    for key, rows in acc.items():
        rows.sort(key=lambda r: r[0])
        days = np.array([r[0] for r in rows])
        out[key] = {"days": days, "weekday": (days + 3) % 7,        # 1970-01-01 was a Thursday -> Monday = 0
                    "hours_sale": np.vstack([r[1] for r in rows]), "flags": np.vstack([r[2] for r in rows]).astype(int),
                    "sale": np.array([r[3] for r in rows]), "category": wanted[key]}
    return out
