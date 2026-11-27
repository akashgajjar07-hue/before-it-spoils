"""Real-data observatory (Stage C, research mode only). TRAIN split of the train-only-selected series.
Selection dependency disclosed: frn_inspect_v3 requires a selected series to exist in the eval split (presence only;
no eval sales or stockout outcomes are read anywhere in this module)."""
from __future__ import annotations

import hashlib
import json

import numpy as np

from ..demand import censoring
from ..demand.profiles import dow_index, hourly_profile, flat_profile

WIN = (6, 22)


def fully_available(flags: np.ndarray) -> np.ndarray:
    return flags[:, WIN[0]:WIN[1]].max(axis=1) == 0


def build_profiles(series: dict, revision: str, selection_sha: str) -> dict:
    hs_all, fa_all, tot_all, wd_all = [], [], [], []
    for d in series.values():
        fa = fully_available(d["flags"])
        hs_all.append(d["hours_sale"]); fa_all.append(fa)
        tot = d["hours_sale"].sum(axis=1)
        m = tot[fa].mean() if fa.any() and tot[fa].mean() > 0 else None
        tot_all.append(tot / m if m else np.full_like(tot, np.nan)); wd_all.append(d["weekday"])
    hs = np.vstack(hs_all); fa = np.concatenate(fa_all)
    tot = np.concatenate(tot_all); wd = np.concatenate(wd_all)
    ok = ~np.isnan(tot)
    w, n = hourly_profile(hs, fa)
    dow = dow_index(tot[ok], wd[ok], fa[ok])
    out = {"pooled": {"hourly": np.round(w, 6).tolist(), "dow": np.round(dow, 6).tolist(), "provenance": "DERIVED",
                      "source": f"FreshRetailNet-50K train split, revision {revision}, {len(series)} selected series, "
                                f"{int(fa.sum())} fully-available days (06:00-21:59), ratio of sums; normalised (dimensionless)"},
           "flat": {"hourly": flat_profile().round(6).tolist(), "dow": [1.0] * 7, "provenance": "ASSUMED"},
           "_provenance": "DERIVED", "_revision": revision, "_selection_sha256": selection_sha}
    out["_hash"] = hashlib.sha256(json.dumps(out, sort_keys=True).encode()).hexdigest()
    return out


def observatory(series: dict) -> dict:
    heat_num = np.zeros((7, 24)); heat_den = np.zeros((7, 24))
    first_hours, episodes, durations = [], [], []
    zero_avail = [0, 0]; pos_flag = [0, 0]
    cats = {}
    dow_tot = {d: [] for d in range(7)}
    for d in series.values():
        fl, hs, wd = d["flags"], d["hours_sale"], d["weekday"]
        for i in range(fl.shape[0]):
            heat_num[wd[i]] += fl[i]; heat_den[wd[i]] += 1
            w = fl[i, WIN[0]:WIN[1]]
            if w.max() == 1:
                first_hours.append(int(np.argmax(w)) + WIN[0])
                pad = np.concatenate([[0], w, [0]]); dd = np.diff(pad)
                st, en = np.where(dd == 1)[0], np.where(dd == -1)[0]
                episodes.append(len(st)); durations.extend((en - st).tolist())
            else:
                zero_avail[1] += 1; zero_avail[0] += int(hs[i].sum() <= 1e-9)
            pos_flag[0] += int(((fl[i] == 1) & (hs[i] > 0)).sum()); pos_flag[1] += int((fl[i] == 1).sum())
        fa = fully_available(fl)
        c = str(d["category"])
        cats.setdefault(c, {"series": 0, "days": 0, "stockout_days": 0})
        cats[c]["series"] += 1; cats[c]["days"] += fl.shape[0]; cats[c]["stockout_days"] += int((~fa).sum())
        tot = hs.sum(axis=1)
        if fa.any() and tot[fa].mean() > 0:
            for k in range(7):
                sel = fa & (wd == k)
                if sel.any():
                    dow_tot[k].append(tot[sel].mean() / tot[fa].mean())
    r = lambda a, b: {"numerator": a, "denominator": b, "value": a / b if b else None}
    return {
        "provenance": "REAL (observed normalised values) / DERIVED (rates)",
        "units_note": "FreshRetailNet sales are globally normalised — never physical units",
        "stockout_heatmap_weekday_by_hour": {"numerator": heat_num.tolist(), "denominator": heat_den.tolist(),
                                             "value": np.where(heat_den > 0, heat_num / np.maximum(heat_den, 1), np.nan).round(4).tolist()},
        "first_stockout_hour": {str(h): first_hours.count(h) for h in range(24) if first_hours.count(h)},
        "episodes_per_stockout_day": {str(k): episodes.count(k) for k in sorted(set(episodes))},
        "episode_length_hours": {str(k): durations.count(k) for k in sorted(set(durations))},
        "zero_sales_while_fully_available": r(*zero_avail),
        "positive_sales_in_flagged_hours": r(*pos_flag),
        "category_stockout_day_share": {c: {**v, "share": v["stockout_days"] / v["days"] if v["days"] else None} for c, v in cats.items()},
        "dow_relative_demand": {str(k): (float(np.mean(v)) if v else None) for k, v in dow_tot.items()},
        "n_series": len(series),
    }


def censoring_experiment(series: dict, seed: int = 20261127) -> dict:
    rng = np.random.default_rng(seed)
    res = {}
    for design in ("random", "demand_dependent"):
        rows = []
        for d in series.values():
            fl, hs = d["flags"], d["hours_sale"]
            fa = fully_available(fl)
            cut = (2 * fl.shape[0]) // 3
            fit_first = [int(np.argmax(fl[i, WIN[0]:WIN[1]])) + WIN[0] for i in range(cut) if not fa[i]]
            rows += censoring.run_series(hs, fa, d["weekday"], fit_first, rng, design)
        res[design] = censoring.summarise(rows)
    res["method"] = "DEC-016 option A; eval split never read; dimensionless relative errors"
    return res
