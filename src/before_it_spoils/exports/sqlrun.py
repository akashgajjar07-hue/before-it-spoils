"""Materialise simulation outputs as Parquet tables and run the DuckDB SQL deliverables (sql/*.sql)."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq

from .. import paths
from ..experiments import records, runner
from ..experiments.stages import out_root


def materialise(mode: str) -> Path:
    root = out_root(mode)
    tdir = root / "tables"
    tdir.mkdir(parents=True, exist_ok=True)
    rows = []
    for kind in ("calibration", "holdout", "stress"):
        if (root / kind / "tasks").exists():
            for r in runner.load_results(root / kind):
                t = r["task"]
                for rec in r["records"]:
                    rows.append({"kind": kind, "scenario": t["scenario"], "policy": t["policy"], "store": t["store"],
                                 "sku": t["sku"], "alpha": float(t["alpha"]), "target": float(t.get("target") or -1), **rec})
    if rows:
        pq.write_table(pa.Table.from_pylist(rows), tdir / "run_records.parquet")
    lots, events, daily, decisions = [], [], [], []
    for p in sorted((root / "traces").glob("*.json")) if (root / "traces").exists() else []:
        d = json.loads(p.read_text())
        k = d["key"]
        base = {"policy": k["policy"], "store": k["store"], "sku": k["sku"], "seed": k["seed"]}
        for l in d["trace"]["lots"]:
            lots.append({**base, "lot_id": l["lot_id"], "receipt_day": l["receipt_day"], "last_sellable_day": l["last_sellable_day"],
                         "qty_received": l["qty_received"], "unit_cost": l["unit_cost"], "expiry_verified": l["expiry_verified"],
                         "synthetic": l["synthetic"], **{f"flow_{a}": b for a, b in l["flows"].items()}})
            for e in l["events"]:
                events.append({**base, "lot_id": l["lot_id"], "day": e[0], "hour": e[1] if e[1] is not None else -1,
                               "event": e[2], "qty": e[3]})
        for x in d["trace"]["days"]:
            daily.append({**base, "day": x["day"], "latent_demand": x["latent_demand"], "observed_sales": x["observed_sales"],
                          "lost": x["lost"], "m2_estimate": x["m2_estimate"], "m2_method": x["m2_method"],
                          "unavailable_hours": sum(1 for a, dmd in zip(x["hourly_available"], range(24)) if not a and 7 <= dmd < 23)})
        for x in d["trace"]["decisions"]:
            decisions.append({**base, **{k2: (json.dumps(v) if isinstance(v, (dict, list)) else v) for k2, v in x.items()
                                         if k2 not in ("policy", "store", "sku")}})
    for name, data in (("lots", lots), ("lot_events", events), ("daily", daily), ("decisions", decisions)):
        if data:
            pq.write_table(pa.Table.from_pylist(data), tdir / f"{name}.parquet")
    return tdir


def run_sql(mode: str) -> Path:
    tdir = materialise(mode)
    out = paths.REPORTS / "sql" / mode
    out.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    views = (paths.SQL / "00_views.sql").read_text().replace("${TABLES}", str(tdir).replace("\\", "/"))
    for stmt in [s for s in views.split(";") if s.strip()]:
        try:
            con.execute(stmt)
        except duckdb.IOException:
            pass                                   # table not produced in this mode
    for f in sorted(paths.SQL.glob("[0-9][0-9]_*.sql")):
        if f.name.startswith("00_"):
            continue
        try:
            cur = con.execute(f.read_text())
            with open(out / f"{f.stem}.csv", "w", newline="") as fh:
                w = csv.writer(fh)
                w.writerow([c[0] for c in cur.description])
                w.writerows(cur.fetchall())
        except duckdb.CatalogException as e:
            (out / f"{f.stem}.SKIPPED.txt").write_text(f"Skipped: required table not available in this mode ({e})\n")
    return out
