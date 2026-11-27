#!/usr/bin/env python3
"""
FreshRetailNet-50K — dataset acceptance inspection, v3.
Project 06 "Before It Spoils" — pre-development validation package (closes BIS-U01/U03 once run on real data).

WHAT CHANGED FROM v2 (each item has an automated test in tests/test_frn_inspect_v3.py)
  Leakage
    * temporal gate: every train date must precede every eval date
    * train/eval store–product–date overlap gate
    * eval-only (cold-start) series gate
    * eval horizon uniformity check
    * series selection and all "profile" statistics use the TRAIN split only (v2 used both splits → selection leakage)
  Incomplete snapshots
    * HF mode: remote manifest (file names, sizes, LFS sha256) at a pinned commit; every downloaded file re-hashed
    * local mode: requires a manifest; missing, extra, resized or altered files fail the snapshot gate
    * --max-files runs are labelled PARTIAL and fail the full-scope gate
  Null / non-finite values
    * per-column null / NaN / ±inf counts for every column (required and optional)
    * a single explicit "analysable row" mask; excluded rows counted by reason
  Denominators
    * every rate is emitted as {numerator, denominator, value}; all rates use the analysable-row mask of the split they
      describe (v2 mixed a "both arrays valid" denominator with a "flags binary" numerator)
  Gates
    * 18 mandatory gates with frozen thresholds; exit code 0 only if all pass, 2 if any fails, 1 on crash
  Other
    * schema consistency across files; ID range assertion for the composite key; vectorised list handling (no Python
      per-row loops); per-split statistics; script SHA-256 recorded in the run manifest

USAGE (see README_VALIDATION.md for the full macOS sequence)
    python3 -I frn_inspect_v3.py resolve                                   # print the current dataset commit SHA
    python3 -I frn_inspect_v3.py run --revision <40-hex-sha> --out reports/frn_full
    python3 -I frn_inspect_v3.py run --local-dir <dir> --manifest <dir>/snapshot_manifest.json --out <out>

Nothing in this script fabricates observations. Missing columns make the dependent check NOT RUN and the gate fail.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

REPO = "Dingdong-Inc/FreshRetailNet-50K"
SCRIPT_VERSION = "3.0.0"
HOURS = 24
WIN_A = (6, 22)            # hours 06..21 (16 h)
WIN_B = (6, 23)            # hours 06..22 (17 h)
ABS_TOL = 1e-6
REL_TOL = 1e-4
ID_MAX = 100_000           # store_id, product_id must be in [0, ID_MAX) for the composite key
SELECT_SALT = "before-it-spoils-v1"
REQUIRED = ["store_id", "product_id", "dt", "sale_amount", "hours_sale", "hours_stock_status", "stock_hour6_22_cnt"]
OPTIONAL_NUMERIC = ["discount", "holiday_flag", "activity_flag", "precpt", "avg_temperature", "avg_humidity",
                    "avg_wind_level", "city_id"]

# Frozen acceptance thresholds (ASSUMED values, frozen 2026-11-27; change only with a logged decision).
GATES = {
    "G01_SNAPSHOT_VERIFIED":      "manifest complete; every file present with matching size and sha256; no extra files",
    "G02_REVISION_PINNED":        "revision is a 40-hex commit SHA",
    "G03_FULL_SCOPE":             "all manifest files inspected (no --max-files)",
    "G04_SCHEMA":                 "all required columns present in every file with identical types across files",
    "G05_SPLITS_PRESENT":         "exactly train and eval splits identified; no unclassified parquet files",
    "G06_KEYS_UNIQUE":            "0 duplicate store–product–date keys",
    "G07_NO_SPLIT_KEY_OVERLAP":   "0 store–product–date keys present in both splits",
    "G08_TEMPORAL_ORDER":         "max(train dt) < min(eval dt)",
    "G09_NO_COLD_START":          "eval-only series ≤ 0.1% of eval series",
    "G10_ROW_VALIDITY":           "rows excluded from analysis ≤ 0.1% of rows (per split)",
    "G11_NO_NONFINITE_REQUIRED":  "0 NaN/±inf values in required numeric fields",
    "G12_FLAGS_BINARY":           "0 stock-status cells outside {0,1}",
    "G13_HOURLY_DAILY_RECON":     "hourly-vs-daily sales mismatch ≤ 0.1% of reconcilable rows",
    "G14_STOCKOUT_COUNT_RECON":   "stock_hour6_22_cnt matches flags under one window definition for ≥ 99.9% of rows",
    "G15_FLAG_POLARITY":          "P(sale>0 | flag=1) < 0.5 × P(sale>0 | flag=0)",
    "G16_NONNEGATIVE":            "0 negative daily or hourly sales",
    "G17_COVERAGE":               "series with missing days inside their split's calendar ≤ 1% (each split)",
    "G18_KEY_RANGE":              "store_id and product_id integers in [0, 100000); dt parseable and non-null",
}
LIMITS = {"G09": 0.001, "G10": 0.001, "G13": 0.001, "G14": 0.999, "G15": 0.5, "G17": 0.01}


# =============================================================================== utilities
def sha256_file(path, chunk=1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def rate(num, den):
    num, den = int(num), int(den)
    return {"numerator": num, "denominator": den, "value": (num / den) if den else None}


def classify_split(path: str) -> str:
    p = path.lower().replace("\\", "/")
    if re.search(r"(^|[/_\-.])(eval|test|validation|valid)([/_\-.]|$)", p):
        return "eval"
    if re.search(r"(^|[/_\-.])train([/_\-.]|$)", p):
        return "train"
    return "UNKNOWN"


def is_sha(rev) -> bool:
    return isinstance(rev, str) and re.fullmatch(r"[0-9a-f]{40}", rev) is not None


def _lfs_sha(lfs):
    if lfs is None:
        return None
    return getattr(lfs, "sha256", None) or (lfs.get("sha256") if isinstance(lfs, dict) else None)


# =============================================================================== snapshot
def remote_manifest(api, repo: str, revision: str | None) -> dict:
    """Build the authoritative file manifest from the Hub at a resolved commit."""
    info = api.dataset_info(repo, revision=revision, files_metadata=True)
    files = []
    for s in info.siblings:
        if s.rfilename.endswith(".parquet"):
            files.append({"path": s.rfilename, "size": s.size, "sha256": _lfs_sha(s.lfs)})
    card = getattr(info, "card_data", None)
    lic = None
    if card is not None:
        lic = card.get("license") if hasattr(card, "get") else getattr(card, "license", None)
    return {"repo": repo, "revision": info.sha, "licence": lic or "NOT DECLARED IN CARD METADATA",
            "files": sorted(files, key=lambda f: f["path"])}


def download_snapshot(manifest: dict, out: str) -> str:
    from huggingface_hub import hf_hub_download
    root = os.path.join(out, "data")
    for f in manifest["files"]:
        hf_hub_download(manifest["repo"], f["path"], repo_type="dataset", revision=manifest["revision"],
                        local_dir=root)
    return root


def verify_snapshot(manifest: dict | None, root: str) -> dict:
    """Compare local parquet files against a manifest. Returns details and pass/fail."""
    local = {str(p.relative_to(root)).replace("\\", "/"): p for p in Path(root).rglob("*.parquet")}
    if manifest is None:
        return {"passed": False, "reason": "NO MANIFEST — snapshot completeness cannot be verified",
                "local_files": sorted(local)}
    problems, checked = [], []
    for f in manifest["files"]:
        p = local.get(f["path"])
        if p is None:
            problems.append({"file": f["path"], "problem": "missing"}); continue
        size = p.stat().st_size
        if f.get("size") is not None and size != f["size"]:
            problems.append({"file": f["path"], "problem": f"size {size} != manifest {f['size']}"})
        if f.get("sha256"):
            digest = sha256_file(p)
            if digest != f["sha256"]:
                problems.append({"file": f["path"], "problem": "sha256 mismatch"})
        else:
            problems.append({"file": f["path"], "problem": "manifest has no sha256 (cannot verify content)"})
        checked.append(f["path"])
    extra = sorted(set(local) - {f["path"] for f in manifest["files"]})
    for e in extra:
        problems.append({"file": e, "problem": "extra parquet file not in manifest"})
    return {"passed": not problems and bool(manifest["files"]), "problems": problems, "checked": checked,
            "n_manifest_files": len(manifest["files"])}


# =============================================================================== column helpers
def list_matrix(arr):
    """pa.ListArray / LargeListArray → (float64 matrix [n,24] with NaN where unusable, per-row status codes).
    status: 0 ok, 1 null list, 2 wrong length, 3 contains null element, 4 contains ±inf."""
    if isinstance(arr, pa.ChunkedArray):
        arr = arr.combine_chunks()
    n = len(arr)
    mat = np.full((n, HOURS), np.nan)
    status = np.zeros(n, dtype=np.int8)
    is_null = np.asarray(arr.is_null().to_numpy(zero_copy_only=False), dtype=bool)
    lens = np.asarray(pc.fill_null(pc.list_value_length(arr), -1).to_numpy(zero_copy_only=False), dtype=np.int64)
    status[is_null] = 1
    wrong = (~is_null) & (lens != HOURS)
    status[wrong] = 2
    good = (~is_null) & (lens == HOURS)
    if good.any():
        offsets = np.asarray(arr.offsets.to_numpy(zero_copy_only=False), dtype=np.int64)
        vals = arr.values.cast(pa.float64()).to_numpy(zero_copy_only=False)
        rows = np.where(good)[0]
        idx = offsets[rows][:, None] + np.arange(HOURS)[None, :]
        mat[rows] = vals[idx]
        sub = mat[rows]
        has_nan = np.isnan(sub).any(axis=1)
        has_inf = np.isinf(sub).any(axis=1)
        status[rows[has_nan]] = 3
        status[rows[has_inf & ~has_nan]] = 4
        mat[rows[has_inf]] = np.where(np.isinf(mat[rows[has_inf]]), np.nan, mat[rows[has_inf]])
    return mat, status


def scalar_numeric(arr):
    """→ float array with NaN for nulls, plus counts {null, nan, inf}."""
    if isinstance(arr, pa.ChunkedArray):
        arr = arr.combine_chunks()
    nulls = arr.null_count
    try:
        x = arr.cast(pa.float64()).to_numpy(zero_copy_only=False)
    except (pa.ArrowInvalid, pa.ArrowNotImplementedError):
        return None, {"null": nulls, "nan": None, "inf": None, "note": "non-numeric"}
    nan_total = int(np.isnan(x).sum())
    return x, {"null": int(nulls), "nan": nan_total - int(nulls), "inf": int(np.isinf(x).sum())}


def runs_stats(S01):
    """S01: int matrix [n, w] of 0/1. Returns (episodes_per_row, first_idx (−1 if none), lengths list)."""
    n, w = S01.shape
    pad = np.zeros((n, w + 2), dtype=np.int8)
    pad[:, 1:-1] = S01
    d = np.diff(pad, axis=1)
    starts = d == 1
    ends = d == -1
    episodes = starts.sum(axis=1)
    first = np.where(episodes > 0, starts.argmax(axis=1), -1)
    sr, sc = np.nonzero(starts)
    er, ec = np.nonzero(ends)
    lengths = ec - sc   # nonzero returns row-major order; starts and ends pair up row by row
    return episodes, first, lengths


# =============================================================================== split accumulator
class SplitAcc:
    def __init__(self):
        self.rows = 0
        self.keys = []
        self.series_dates = None
        self.dmin = None
        self.dmax = None
        self.excl = Counter()
        self.excluded_rows = 0
        self.analysable = 0
        self.nonfinite_required = Counter()
        self.flag_nonbinary_cells = 0
        self.neg_daily = 0
        self.neg_hourly = 0
        self.recon_den = 0
        self.recon_num = 0
        self.recon_max = 0.0
        self.recon_examples = []
        self.cnt_den = 0
        self.cnt_A = 0
        self.cnt_B = 0
        self.cnt_examples = []
        self.cells_f1 = 0
        self.cells_f0 = 0
        self.pos_f1 = 0
        self.pos_f0 = 0
        self.pos_f1_by_hour = np.zeros(HOURS, dtype=np.int64)
        self.f1_by_hour = np.zeros(HOURS, dtype=np.int64)
        self.any_so = 0
        self.full_so = 0
        self.first_hour = Counter()
        self.episodes = Counter()
        self.ep_len = Counter()
        self.ep_touch_edge = 0
        self.fully_avail = 0
        self.zero_sale_fully_avail = 0
        self.nonint_num = 0
        self.nonint_den = 0
        self.discount_out_of_range = 0
        self.discount_den = 0
        self.series_any_so = Counter()
        self.series_days = Counter()
        self.series_cat = {}
        self.cat_rows = defaultdict(Counter)


# =============================================================================== core inspection
def inspect_files(entries, batch_rows):
    accs = {"train": SplitAcc(), "eval": SplitAcc()}
    col_quality = defaultdict(lambda: Counter())
    schemas = {}
    for split, path, rpath in entries:
        pf = pq.ParquetFile(path)
        schemas[rpath] = {f.name: str(f.type) for f in pf.schema_arrow}
        names = set(pf.schema_arrow.names)
        if not set(REQUIRED) <= names:
            continue                                        # G04 will fail; nothing reliable to compute
        cat_cols = sorted(c for c in names if "category" in c)
        cols = list(dict.fromkeys(REQUIRED + [c for c in OPTIONAL_NUMERIC if c in names] + cat_cols))
        A = accs[split]
        for batch in pf.iter_batches(batch_size=batch_rows, columns=cols):
            d = {nm: batch.column(i) for i, nm in enumerate(batch.schema.names)}
            n = batch.num_rows
            A.rows += n
            # ---- per-column quality (all columns, required and optional)
            for c in cols:
                if c in ("hours_sale", "hours_stock_status", "dt"):
                    col_quality[c]["null"] += d[c].null_count
                    continue
                _, q = scalar_numeric(d[c])
                for k, v in q.items():
                    if isinstance(v, int):
                        col_quality[c][k] += v
            # ---- keys and IDs
            store, sq = scalar_numeric(d["store_id"])
            prod, pqq = scalar_numeric(d["product_id"])
            dts = pc.cast(d["dt"], pa.date32()) if not pa.types.is_date(d["dt"].type) else d["dt"]
            dnull = np.asarray(dts.is_null().to_numpy(zero_copy_only=False), dtype=bool)
            dday = np.asarray(pc.fill_null(dts.cast(pa.int32()), -1).to_numpy(zero_copy_only=False), dtype=np.int64)
            id_ok = (np.isfinite(store) & np.isfinite(prod) & (store >= 0) & (prod >= 0)
                     & (store < ID_MAX) & (prod < ID_MAX) & (store == np.round(store)) & (prod == np.round(prod))
                     & ~dnull & (dday >= 0))
            A.excl["bad_key_or_date"] += int((~id_ok).sum())
            si = np.where(id_ok, store, 0).astype(np.int64)
            pi = np.where(id_ok, prod, 0).astype(np.int64)
            sid = si * ID_MAX + pi
            key = sid * 100_000 + dday
            A.keys.append(key[id_ok])
            if id_ok.any():
                lo, hi = dday[id_ok].min(), dday[id_ok].max()
                A.dmin = lo if A.dmin is None else min(A.dmin, lo)
                A.dmax = hi if A.dmax is None else max(A.dmax, hi)
            # ---- required numeric fields
            sale, _ = scalar_numeric(d["sale_amount"])
            cnt, _ = scalar_numeric(d["stock_hour6_22_cnt"])
            hs, hs_st = list_matrix(d["hours_sale"])
            st, st_st = list_matrix(d["hours_stock_status"])
            A.nonfinite_required["sale_amount"] += int((~np.isfinite(sale)).sum())
            A.nonfinite_required["stock_hour6_22_cnt"] += int((~np.isfinite(cnt)).sum())
            A.nonfinite_required["hours_sale_rows"] += int(np.isin(hs_st, [1, 3, 4]).sum())
            A.nonfinite_required["hours_stock_status_rows"] += int(np.isin(st_st, [1, 3, 4]).sum())
            for code, lab in ((1, "null_list"), (2, "wrong_length"), (3, "null_element"), (4, "inf_element")):
                A.excl[f"hours_sale_{lab}"] += int((hs_st == code).sum())
                A.excl[f"hours_stock_status_{lab}"] += int((st_st == code).sum())
            sale_ok = np.isfinite(sale)
            A.excl["sale_amount_nonfinite"] += int((~sale_ok).sum())
            A.excl["stock_cnt_nonfinite"] += int((~np.isfinite(cnt)).sum())
            neg_d = sale_ok & (sale < 0)
            A.neg_daily += int(neg_d.sum())
            hs_ok = hs_st == 0
            A.neg_hourly += int((hs[hs_ok] < 0).sum())
            neg_h_row = hs_ok & np.any(np.where(np.isnan(hs), 0, hs) < 0, axis=1)
            A.excl["negative_sales"] += int((neg_d | neg_h_row).sum())
            st_ok = st_st == 0
            binary = st_ok & np.all((st == 0) | (st == 1), axis=1)
            A.flag_nonbinary_cells += int((st_ok[:, None] & ~((st == 0) | (st == 1))).sum())
            A.excl["flags_nonbinary"] += int((st_ok & ~binary).sum())
            # ---- reconciliation over rows where both sides are finite
            rec = sale_ok & hs_ok
            diff = np.abs(np.where(rec[:, None], hs, 0).sum(axis=1) - np.where(sale_ok, sale, 0))
            tol = np.maximum(ABS_TOL, REL_TOL * np.abs(np.where(sale_ok, sale, 0)))
            mism = rec & (diff > tol)
            A.recon_den += int(rec.sum())
            A.recon_num += int(mism.sum())
            if rec.any():
                A.recon_max = max(A.recon_max, float(diff[rec].max()))
            for i in np.where(mism)[0][: max(0, 10 - len(A.recon_examples))]:
                A.recon_examples.append({"store_id": int(si[i]), "product_id": int(pi[i]), "day_ordinal": int(dday[i]),
                                         "daily": float(sale[i]), "sum_hourly": float(hs[i].sum())})
            # ---- analysable mask: the ONE denominator for every analytical rate
            ok = id_ok & sale_ok & ~neg_d & hs_ok & ~neg_h_row & binary & np.isfinite(cnt)
            A.analysable += int(ok.sum())
            A.excluded_rows += int((~ok).sum())
            if not ok.any():
                continue
            S = st[ok].astype(np.int8)
            H = hs[ok]
            s_ok = sale[ok]
            c_ok = cnt[ok]
            sid_ok = sid[ok]
            a = S[:, WIN_A[0]:WIN_A[1]].sum(axis=1)
            b = S[:, WIN_B[0]:WIN_B[1]].sum(axis=1)
            A.cnt_den += len(c_ok)
            A.cnt_A += int((a == c_ok).sum())
            A.cnt_B += int((b == c_ok).sum())
            for i in np.where((a != c_ok) & (b != c_ok))[0][: max(0, 10 - len(A.cnt_examples))]:
                A.cnt_examples.append({"reported": float(c_ok[i]), "flags_06_21": int(a[i]), "flags_06_22": int(b[i])})
            A.cells_f1 += int((S == 1).sum())
            A.cells_f0 += int((S == 0).sum())
            A.pos_f1 += int(((S == 1) & (H > 0)).sum())
            A.pos_f0 += int(((S == 0) & (H > 0)).sum())
            A.pos_f1_by_hour += ((S == 1) & (H > 0)).sum(axis=0)
            A.f1_by_hour += (S == 1).sum(axis=0)
            Sw = S[:, WIN_A[0]:WIN_A[1]]
            anyso = Sw.max(axis=1) == 1
            fullso = Sw.min(axis=1) == 1
            A.any_so += int(anyso.sum())
            A.full_so += int(fullso.sum())
            eps, first, lengths = runs_stats(Sw[anyso])
            A.episodes.update(Counter(eps.tolist()))
            A.first_hour.update(Counter((first + WIN_A[0]).tolist()))
            A.ep_len.update(Counter(lengths.tolist()))
            A.ep_touch_edge += int(((Sw[anyso][:, 0] == 1) | (Sw[anyso][:, -1] == 1)).sum())
            fa = ~anyso
            A.fully_avail += int(fa.sum())
            A.zero_sale_fully_avail += int((fa & (np.abs(s_ok) <= ABS_TOL)).sum())
            A.nonint_num += int((np.abs(s_ok - np.round(s_ok)) > 1e-9).sum())
            A.nonint_den += len(s_ok)
            if "discount" in d:
                disc, _ = scalar_numeric(d["discount"])
                disc = disc[ok]
                fin = np.isfinite(disc)
                A.discount_den += int(fin.sum())
                A.discount_out_of_range += int((fin & ((disc <= 0) | (disc > 1))).sum())
            u, inv = np.unique(sid_ok, return_inverse=True)
            so_counts = np.bincount(inv, weights=anyso.astype(float))
            day_counts = np.bincount(inv)
            for s_, a_, n_ in zip(u.tolist(), so_counts.tolist(), day_counts.tolist()):
                A.series_any_so[s_] += int(a_)
                A.series_days[s_] += int(n_)
            if "first_category_id" in d:
                cats = np.asarray(d["first_category_id"].to_pylist(), dtype=object)[ok]
                for s_, c_ in zip(sid_ok.tolist(), cats.tolist()):
                    A.series_cat.setdefault(s_, c_)
            for c in cat_cols:
                A.cat_rows[c].update(Counter(np.asarray(d[c].to_pylist(), dtype=object)[ok].tolist()))
    return accs, dict(col_quality), schemas


# =============================================================================== summary + gates
def split_summary(A: SplitAcc):
    keys = np.concatenate(A.keys) if A.keys else np.array([], dtype=np.int64)
    uniq, counts = np.unique(keys, return_counts=True)
    series_of_key = uniq // 100_000
    sids, days_per_series = np.unique(series_of_key, return_counts=True)
    span = int(A.dmax - A.dmin + 1) if A.dmin is not None else 0
    so_rates = np.array([A.series_any_so[s] / A.series_days[s] for s in A.series_days if A.series_days[s]])
    return {
        "rows": A.rows,
        "analysable_rows": A.analysable,
        "excluded_rows": rate(A.excluded_rows, A.rows),
        "exclusion_reasons_row_counts": {k: v for k, v in A.excl.items() if v},
        "date_range": [str(np.datetime64(int(A.dmin), "D")), str(np.datetime64(int(A.dmax), "D"))] if A.dmin is not None else None,
        "calendar_span_days": span,
        "keys": {"distinct": int(uniq.size), "duplicate_keys": int((counts > 1).sum()),
                 "max_rows_per_key": int(counts.max()) if counts.size else 0},
        "series": int(sids.size),
        "coverage": {"days_per_series_min": int(days_per_series.min()) if sids.size else None,
                     "days_per_series_max": int(days_per_series.max()) if sids.size else None,
                     "series_with_missing_days": rate(int((days_per_series < span).sum()), sids.size)},
        "nonfinite_required": dict(A.nonfinite_required),
        "flag_nonbinary_cells": A.flag_nonbinary_cells,
        "negative_values": {"daily_rows": A.neg_daily, "hourly_cells": A.neg_hourly},
        "hourly_vs_daily_mismatch": {**rate(A.recon_num, A.recon_den), "max_abs_diff": A.recon_max,
                                     "examples": A.recon_examples},
        "stockout_count_recon": {"match_06_21": rate(A.cnt_A, A.cnt_den), "match_06_22": rate(A.cnt_B, A.cnt_den),
                                 "examples_matching_neither": A.cnt_examples},
        "polarity": {"p_sale_pos_given_flag1": rate(A.pos_f1, A.cells_f1),
                     "p_sale_pos_given_flag0": rate(A.pos_f0, A.cells_f0)},
        "positive_sales_in_flagged_hours_by_hour": [rate(n_, d_)["value"] for n_, d_ in zip(A.pos_f1_by_hour, A.f1_by_hour)],
        "stockouts_window_06_21": {
            "days_any_stockout": rate(A.any_so, A.analysable),
            "days_fully_out_of_stock": rate(A.full_so, A.analysable),
            "hourly_stockout_share_by_hour": [rate(x, A.analysable)["value"] for x in A.f1_by_hour],
            "first_stockout_hour_distribution": dict(sorted(A.first_hour.items())),
            "episodes_per_stockout_day": dict(sorted(A.episodes.items())),
            "episode_length_hours": dict(sorted(A.ep_len.items())),
            "stockout_days_with_episode_touching_window_edge": rate(A.ep_touch_edge, A.any_so),
            "series_stockout_day_rate_quantiles": dict(zip(["p10", "p25", "p50", "p75", "p90"],
                                                            np.quantile(so_rates, [.1, .25, .5, .75, .9]).round(4).tolist()))
                                                  if so_rates.size else None},
        "zero_sales_while_fully_available": rate(A.zero_sale_fully_avail, A.fully_avail),
        "noninteger_daily_sales": rate(A.nonint_num, A.nonint_den),
        "discount_outside_(0,1]": rate(A.discount_out_of_range, A.discount_den),
        "category_rows": {c: dict(v.most_common(15)) for c, v in A.cat_rows.items()},
        "_series_ids": sids,
        "_uniq_keys": uniq,
        "_eval_days_per_series": days_per_series,
    }


def evaluate_gates(ctx):
    g = {}
    tr, ev = ctx["splits"].get("train"), ctx["splits"].get("eval")

    def put(name, passed, detail):
        g[name] = {"passed": bool(passed), "criterion": GATES[name], "detail": detail}

    put("G01_SNAPSHOT_VERIFIED", ctx["snapshot"]["passed"], ctx["snapshot"])
    put("G02_REVISION_PINNED", is_sha(ctx["revision"]), ctx["revision"])
    put("G03_FULL_SCOPE", ctx["scope_full"], ctx["scope"])
    put("G04_SCHEMA", ctx["schema_ok"], ctx["schema_detail"])
    put("G05_SPLITS_PRESENT", ctx["splits_ok"], ctx["splits_detail"])
    if not (tr and ev):
        for name in list(GATES)[5:]:
            put(name, False, "NOT RUN — train and eval splits are both required")
        return g
    dup = tr["keys"]["duplicate_keys"] + ev["keys"]["duplicate_keys"]
    put("G06_KEYS_UNIQUE", dup == 0, {"train": tr["keys"], "eval": ev["keys"]})
    overlap = int(np.intersect1d(tr["_uniq_keys"], ev["_uniq_keys"], assume_unique=True).size)
    put("G07_NO_SPLIT_KEY_OVERLAP", overlap == 0, {"overlapping_keys": overlap})
    order_ok = tr["date_range"] is not None and ev["date_range"] is not None and tr["date_range"][1] < ev["date_range"][0]
    put("G08_TEMPORAL_ORDER", order_ok, {"train": tr["date_range"], "eval": ev["date_range"]})
    cold = int(np.setdiff1d(ev["_series_ids"], tr["_series_ids"], assume_unique=True).size)
    cr = rate(cold, ev["series"])
    put("G09_NO_COLD_START", (cr["value"] or 0) <= LIMITS["G09"], cr)
    v10 = {s: ctx["splits"][s]["excluded_rows"] for s in ("train", "eval")}
    put("G10_ROW_VALIDITY", all((v["value"] or 0) <= LIMITS["G10"] for v in v10.values()) and tr["rows"] > 0 and ev["rows"] > 0, v10)
    nf = {s: ctx["splits"][s]["nonfinite_required"] for s in ("train", "eval")}
    put("G11_NO_NONFINITE_REQUIRED", all(sum(v.values()) == 0 for v in nf.values()), nf)
    nb = tr["flag_nonbinary_cells"] + ev["flag_nonbinary_cells"]
    put("G12_FLAGS_BINARY", nb == 0, {"nonbinary_cells": nb})
    rec = {s: ctx["splits"][s]["hourly_vs_daily_mismatch"] for s in ("train", "eval")}
    put("G13_HOURLY_DAILY_RECON", all(v["denominator"] > 0 and (v["value"] or 0) <= LIMITS["G13"] for v in rec.values()),
        {s: {k: v[k] for k in ("numerator", "denominator", "value", "max_abs_diff")} for s, v in rec.items()})
    best = {}
    for s in ("train", "eval"):
        r_ = ctx["splits"][s]["stockout_count_recon"]
        a, b = r_["match_06_21"]["value"] or 0, r_["match_06_22"]["value"] or 0
        best[s] = {"best_definition": "06:00–21:59" if a >= b else "06:00–22:59", "match_share": max(a, b)}
    same_def = best["train"]["best_definition"] == best["eval"]["best_definition"]
    put("G14_STOCKOUT_COUNT_RECON", same_def and all(v["match_share"] >= LIMITS["G14"] for v in best.values()), best)
    pol = {}
    pol_ok = True
    for s in ("train", "eval"):
        p1 = ctx["splits"][s]["polarity"]["p_sale_pos_given_flag1"]["value"]
        p0 = ctx["splits"][s]["polarity"]["p_sale_pos_given_flag0"]["value"]
        ok = p1 is not None and p0 is not None and p0 > 0 and p1 < LIMITS["G15"] * p0
        pol[s] = {"p1": p1, "p0": p0, "passed": ok}
        pol_ok &= ok
    put("G15_FLAG_POLARITY", pol_ok, pol)
    neg = {s: ctx["splits"][s]["negative_values"] for s in ("train", "eval")}
    put("G16_NONNEGATIVE", all(v["daily_rows"] == 0 and v["hourly_cells"] == 0 for v in neg.values()), neg)
    cov = {s: ctx["splits"][s]["coverage"]["series_with_missing_days"] for s in ("train", "eval")}
    put("G17_COVERAGE", all((v["value"] or 0) <= LIMITS["G17"] for v in cov.values()), cov)
    kr = {s: ctx["splits"][s]["exclusion_reasons_row_counts"].get("bad_key_or_date", 0) for s in ("train", "eval")}
    put("G18_KEY_RANGE", sum(kr.values()) == 0, {"rows_with_bad_key_or_date": kr})
    return g


# =============================================================================== series selection (TRAIN ONLY)
def stable_hash(*parts) -> int:
    return int(hashlib.sha256("|".join(map(str, (SELECT_SALT,) + parts)).encode()).hexdigest()[:15], 16)


def select_series(train_acc: SplitAcc, eval_series_ids, n, out):
    """Stratify by first_category_id × tercile of TRAIN stockout-day rate; within each stratum take the series with the
    smallest salted hash. Eval data are used only to require that a series exists in eval (no eval outcomes)."""
    eval_set = set(int(x) for x in eval_series_ids)
    rates = {s: train_acc.series_any_so[s] / d for s, d in train_acc.series_days.items() if d and s in eval_set}
    if not rates:
        return {"status": "NOT RUN — no train series with eval coverage"}
    q = np.quantile(list(rates.values()), [1 / 3, 2 / 3])
    strata = defaultdict(list)
    for s, r in rates.items():
        t = 0 if r <= q[0] else (1 if r <= q[1] else 2)
        strata[(str(train_acc.series_cat.get(s, "NA")), t)].append(s)
    per = max(1, n // max(1, len(strata)))
    chosen = []
    for k in sorted(strata):
        chosen += sorted(strata[k], key=stable_hash)[:per]
    with open(os.path.join(out, "selected_series.csv"), "w") as f:
        f.write("store_id,product_id,first_category_id,train_stockout_day_rate,tercile\n")
        for s in sorted(chosen):
            r = rates[s]
            t = 0 if r <= q[0] else (1 if r <= q[1] else 2)
            f.write(f"{s // ID_MAX},{s % ID_MAX},{train_acc.series_cat.get(s, 'NA')},{r:.6f},{t}\n")
    return {"rule": "TRAIN split only: first_category_id × tercile of share of train days with any stockout (06–21); "
                    f"smallest sha256('{SELECT_SALT}|series') per stratum; series must exist in eval.",
            "n_selected": len(chosen), "per_stratum": per, "strata": len(strata), "tercile_cutpoints": q.round(6).tolist()}


# =============================================================================== reporting
def strip_private(x):
    if isinstance(x, dict):
        return {(str(k) if not isinstance(k, str) else k): strip_private(v) for k, v in x.items()
                if not (isinstance(k, str) and k.startswith("_"))}
    if isinstance(x, list):
        return [strip_private(v) for v in x]
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.floating,)):
        return float(x)
    return x


def write_reports(res, out):
    res = strip_private(res)
    with open(os.path.join(out, "frn_acceptance.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    lines = ["# FreshRetailNet-50K acceptance report (frn_inspect_v3)", "",
             f"- **Overall: {'PASS' if res['acceptance']['passed'] else 'FAIL'}**  ·  scope: {res['run']['scope']}",
             f"- Revision: `{res['run']['revision']}`  ·  licence: {res['run']['licence']}",
             f"- Generated (UTC): {res['run']['utc']}  ·  script v{SCRIPT_VERSION} sha256 `{res['run']['script_sha256'][:16]}…`", "",
             "## Mandatory gates", "", "| Gate | Criterion | Result |", "|---|---|---|"]
    for k, v in res["gates"].items():
        lines.append(f"| {k} | {v['criterion']} | {'PASS' if v['passed'] else '**FAIL**'} |")
    lines += ["", "## Key rates (numerator / denominator)", ""]
    for s in ("train", "eval"):
        sp = res["splits"].get(s)
        if not sp:
            continue
        so = sp["stockouts_window_06_21"]
        lines += [f"### {s}", "",
                  f"- rows {sp['rows']:,}; analysable {sp['analysable_rows']:,}; excluded {sp['excluded_rows']['numerator']:,}",
                  f"- days with any stockout 06–21: {so['days_any_stockout']}",
                  f"- days fully out of stock 06–21: {so['days_fully_out_of_stock']}",
                  f"- positive sales | flagged hour: {sp['polarity']['p_sale_pos_given_flag1']}",
                  f"- zero sales | fully available day: {sp['zero_sales_while_fully_available']}",
                  f"- non-integer daily sales: {sp['noninteger_daily_sales']}", ""]
    lines += ["Full machine-readable output: `frn_acceptance.json`."]
    Path(out, "frn_acceptance.md").write_text("\n".join(lines))


# =============================================================================== entry points
def discover_entries(root, manifest, max_files):
    names = [f["path"] for f in manifest["files"]] if manifest else \
        sorted(str(p.relative_to(root)).replace("\\", "/") for p in Path(root).rglob("*.parquet"))
    entries, unknown = [], []
    for nm in names:
        sp = classify_split(nm)
        p = os.path.join(root, nm)
        if sp == "UNKNOWN":
            unknown.append(nm)
        elif os.path.exists(p):
            entries.append((sp, p, nm))
    total = len(entries)
    if max_files:
        entries = entries[:max_files]
    return entries, unknown, total


def run(args) -> int:
    os.makedirs(args.out, exist_ok=True)
    t0 = time.time()
    if args.local_dir:
        root = args.local_dir
        manifest = json.load(open(args.manifest)) if args.manifest else None
        revision = manifest.get("revision") if manifest else "UNPINNED (no manifest)"
        licence = manifest.get("licence", "UNKNOWN") if manifest else "UNKNOWN"
    else:
        from huggingface_hub import HfApi
        manifest = remote_manifest(HfApi(), REPO, args.revision)
        revision, licence = manifest["revision"], manifest["licence"]
        if args.revision is None:
            print("WARNING: no --revision given; resolved latest commit. G02 requires an explicit pinned SHA.",
                  file=sys.stderr)
            revision = f"UNPINNED (resolved {manifest['revision']})"
        root = download_snapshot(manifest, args.out)
        with open(os.path.join(args.out, "snapshot_manifest.json"), "w") as f:
            json.dump(manifest, f, indent=1)
    snapshot = verify_snapshot(manifest, root)
    entries, unknown, total = discover_entries(root, manifest, args.max_files)
    scope_full = (not args.max_files) and len(entries) == total and total > 0
    scope = "FULL" if scope_full else f"PARTIAL ({len(entries)} of {total} classified files)"
    splits_present = {e[0] for e in entries}
    accs, col_quality, schemas = inspect_files(entries, args.batch_rows)
    missing = {f: sorted(set(REQUIRED) - set(s)) for f, s in schemas.items() if set(REQUIRED) - set(s)}
    type_conflicts = {}
    for c in REQUIRED:
        types = {s[c] for s in schemas.values() if c in s}
        if len(types) > 1:
            type_conflicts[c] = sorted(types)
    splits = {s: split_summary(accs[s]) for s in ("train", "eval") if accs[s].rows}
    ctx = {"snapshot": snapshot, "revision": revision, "scope_full": scope_full, "scope": scope,
           "schema_ok": bool(schemas) and not missing and not type_conflicts,
           "schema_detail": {"missing_required": missing, "type_conflicts": type_conflicts},
           "splits_ok": splits_present == {"train", "eval"} and not unknown,
           "splits_detail": {"present": sorted(splits_present), "unclassified_files": unknown},
           "splits": splits}
    gates = evaluate_gates(ctx)
    selection = select_series(accs["train"], splits["eval"]["_series_ids"], args.select_n, args.out) \
        if "train" in splits and "eval" in splits else {"status": "NOT RUN"}
    passed = all(v["passed"] for v in gates.values())
    res = {
        "acceptance": {"passed": passed, "failed_gates": [k for k, v in gates.items() if not v["passed"]]},
        "run": {"scope": scope, "revision": revision, "licence": licence,
                "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "seconds": round(time.time() - t0, 1),
                "python": platform.python_version(), "pyarrow": pa.__version__, "numpy": np.__version__,
                "script_version": SCRIPT_VERSION, "script_sha256": sha256_file(__file__),
                "thresholds": LIMITS, "tolerances": {"abs": ABS_TOL, "rel": REL_TOL}},
        "gates": gates,
        "files": [{"split": s, "path": r} for s, _, r in entries],
        "schema_by_file": schemas,
        "column_quality_all_rows": {k: dict(v) for k, v in col_quality.items()},
        "splits": splits,
        "eval_horizon_days_per_series": {"min": int(splits["eval"]["_eval_days_per_series"].min()),
                                         "max": int(splits["eval"]["_eval_days_per_series"].max())}
                                        if "eval" in splits and splits["eval"]["series"] else None,
        "series_selection": selection,
    }
    write_reports(res, args.out)
    with open(os.path.join(args.out, "run_manifest.json"), "w") as f:
        json.dump({"args": {k: v for k, v in vars(args).items() if k != "func"}, "revision": revision,
                   "scope": scope, "script_sha256": res["run"]["script_sha256"]}, f, indent=1)
    print(f"{'PASS' if passed else 'FAIL'} — {args.out}/frn_acceptance.md (scope: {scope}; failed: "
          f"{res['acceptance']['failed_gates'] or 'none'})")
    return 0 if passed else 2


def resolve(_args) -> int:
    from huggingface_hub import HfApi
    print(HfApi().dataset_info(REPO).sha)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="FreshRetailNet-50K acceptance inspection v3")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("resolve", help="print the current dataset commit SHA")
    r.set_defaults(func=resolve)
    p = sub.add_parser("run", help="inspect and gate the dataset")
    p.add_argument("--out", required=True)
    p.add_argument("--revision", default=None, help="40-hex Hugging Face commit SHA (required to pass G02)")
    p.add_argument("--local-dir", default=None)
    p.add_argument("--manifest", default=None, help="snapshot_manifest.json for --local-dir runs")
    p.add_argument("--max-files", type=int, default=0)
    p.add_argument("--select-n", type=int, default=60)
    p.add_argument("--batch-rows", type=int, default=50_000)
    p.set_defaults(func=run)
    args = ap.parse_args(argv)
    if args.cmd == "run" and args.local_dir and args.revision:
        print("NOTE: --revision is ignored in --local-dir mode; the manifest's revision is used.", file=sys.stderr)
    return args.func(args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as exc:  # crash ≠ gate failure
        print(f"CRASH: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(1)
