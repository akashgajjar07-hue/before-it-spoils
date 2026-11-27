"""
Automated acceptance tests for frn_inspect_v3.py.

ALL DATA HERE IS SYNTHETIC. The fixture mimics the documented FreshRetailNet-50K schema only so that every check can be
exercised. Nothing in these tests describes, estimates or stands in for the real dataset.

Run:  python3 -m pytest -q tests/
"""
from __future__ import annotations

import copy
import datetime as dt
import hashlib
import importlib.util
import json
import os
import types
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("frn_inspect_v3", HERE.parent / "frn_inspect_v3.py")
frn = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(frn)

FAKE_SHA = "f" * 40          # fixture revision label (synthetic, not a real commit)
STORES, PRODUCTS = 3, 4      # 12 series
TRAIN_DAYS, EVAL_DAYS = 20, 5
D0 = dt.date(2024, 3, 28)


# ----------------------------------------------------------------------------- fixture builders
def clean_rows(seed=0):
    """Internally consistent synthetic rows: flags binary, no sales in flagged hours, daily = sum(hourly),
    stock_hour6_22_cnt = flags in hours 06..21."""
    rng = np.random.default_rng(seed)
    rows = {"train": [], "eval": []}
    for split, offset, ndays in (("train", 0, TRAIN_DAYS), ("eval", TRAIN_DAYS, EVAL_DAYS)):
        for s in range(STORES):
            for p in range(PRODUCTS):
                for k in range(ndays):
                    flags = np.zeros(24, dtype=int)
                    if rng.random() < 0.4:                       # some days stock out from a random hour
                        start = int(rng.integers(12, 22))
                        flags[start:] = 1
                    hs = np.round(rng.uniform(0, 0.05, 24) * (flags == 0), 4)
                    hs[8] = 0.03                                 # guarantee positive in-stock sales every day
                    rows[split].append(dict(
                        city_id=s % 2, store_id=s, management_group_id=0, first_category_id=p % 2,
                        second_category_id=p, third_category_id=p, product_id=p,
                        dt=(D0 + dt.timedelta(days=offset + k)).isoformat(),
                        sale_amount=float(np.sum(hs)), hours_sale=hs.tolist(),
                        stock_hour6_22_cnt=int(flags[6:22].sum()), hours_stock_status=flags.tolist(),
                        discount=1.0, holiday_flag=0, activity_flag=0, precpt=0.0, avg_temperature=25.0,
                        avg_humidity=50.0, avg_wind_level=1.0))
    return rows


def write_dataset(tmp: Path, rows, manifest=True, revision=FAKE_SHA, names=("data/train.parquet", "data/eval.parquet"),
                  schema_override=None):
    root = tmp / "snapshot"
    root.mkdir(parents=True, exist_ok=True)
    files = []
    for split, name in zip(("train", "eval"), names):
        p = root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        table = pa.Table.from_pylist(rows[split])
        if schema_override and split in schema_override:
            table = schema_override[split](table)
        pq.write_table(table, p)
        files.append({"path": name, "size": p.stat().st_size,
                      "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
    mpath = None
    if manifest:
        mpath = tmp / "snapshot_manifest.json"
        mpath.write_text(json.dumps({"repo": "SYNTHETIC-FIXTURE", "revision": revision, "licence": "fixture",
                                     "files": files}))
    return root, mpath


def run_inspect(tmp: Path, root, mpath, extra=()):
    out = tmp / "out"
    argv = ["run", "--local-dir", str(root), "--out", str(out)] + ([] if "--select-n" in extra else ["--select-n", "6"])
    if mpath:
        argv += ["--manifest", str(mpath)]
    code = frn.main(argv + list(extra))
    res = json.loads((out / "frn_acceptance.json").read_text()) if (out / "frn_acceptance.json").exists() else None
    return code, res


def failed(res):
    return set(res["acceptance"]["failed_gates"])


@pytest.fixture
def rows():
    return clean_rows()


# ----------------------------------------------------------------------------- baseline
def test_clean_fixture_passes_all_gates(tmp_path, rows):
    root, m = write_dataset(tmp_path, rows)
    code, res = run_inspect(tmp_path, root, m)
    assert res["acceptance"]["failed_gates"] == []
    assert code == 0
    assert res["run"]["scope"] == "FULL"
    assert len(res["gates"]) == 18
    assert (tmp_path / "out" / "frn_acceptance.md").read_text().count("PASS") >= 18


# ----------------------------------------------------------------------------- snapshot completeness (G01–G03)
def test_no_manifest_fails_snapshot_and_pin(tmp_path, rows):
    root, _ = write_dataset(tmp_path, rows, manifest=False)
    code, res = run_inspect(tmp_path, root, None)
    assert code == 2 and {"G01_SNAPSHOT_VERIFIED", "G02_REVISION_PINNED"} <= failed(res)


def test_missing_file_fails_snapshot(tmp_path, rows):
    root, m = write_dataset(tmp_path, rows)
    os.remove(root / "data/eval.parquet")
    code, res = run_inspect(tmp_path, root, m)
    assert code == 2 and "G01_SNAPSHOT_VERIFIED" in failed(res)
    assert "G05_SPLITS_PRESENT" in failed(res)


def test_altered_file_fails_sha_check(tmp_path, rows):
    root, m = write_dataset(tmp_path, rows)
    rows2 = copy.deepcopy(rows)
    rows2["eval"][0]["discount"] = 0.9                      # same schema, different bytes
    pq.write_table(pa.Table.from_pylist(rows2["eval"]), root / "data/eval.parquet")
    code, res = run_inspect(tmp_path, root, m)
    probs = res["gates"]["G01_SNAPSHOT_VERIFIED"]["detail"]["problems"]
    assert code == 2 and any("sha256" in p["problem"] or "size" in p["problem"] for p in probs)


def test_extra_unlisted_file_fails_snapshot(tmp_path, rows):
    root, m = write_dataset(tmp_path, rows)
    pq.write_table(pa.Table.from_pylist(rows["eval"][:3]), root / "data/eval_extra.parquet")
    code, res = run_inspect(tmp_path, root, m)
    probs = res["gates"]["G01_SNAPSHOT_VERIFIED"]["detail"]["problems"]
    assert code == 2 and any("extra" in p["problem"] for p in probs)


def test_manifest_without_sha_fails(tmp_path, rows):
    root, m = write_dataset(tmp_path, rows)
    man = json.loads(m.read_text())
    for f in man["files"]:
        f["sha256"] = None
    m.write_text(json.dumps(man))
    code, res = run_inspect(tmp_path, root, m)
    assert code == 2 and "G01_SNAPSHOT_VERIFIED" in failed(res)


def test_unpinned_revision_fails_g02(tmp_path, rows):
    root, m = write_dataset(tmp_path, rows, revision="main")
    code, res = run_inspect(tmp_path, root, m)
    assert failed(res) == {"G02_REVISION_PINNED"}


def test_partial_scope_fails_g03(tmp_path, rows):
    root, m = write_dataset(tmp_path, rows)
    code, res = run_inspect(tmp_path, root, m, extra=["--max-files", "1"])
    assert code == 2 and "G03_FULL_SCOPE" in failed(res)
    assert res["run"]["scope"].startswith("PARTIAL")


def test_remote_manifest_builder_with_fake_api():
    lfs = types.SimpleNamespace(sha256="a" * 64)
    info = types.SimpleNamespace(
        sha="b" * 40, card_data={"license": "cc-by-4.0"},
        siblings=[types.SimpleNamespace(rfilename="data/train.parquet", size=10, lfs=lfs),
                  types.SimpleNamespace(rfilename="README.md", size=1, lfs=None),
                  types.SimpleNamespace(rfilename="data/eval.parquet", size=5, lfs={"sha256": "c" * 64})])
    api = types.SimpleNamespace(dataset_info=lambda repo, revision=None, files_metadata=False: info)
    m = frn.remote_manifest(api, "x/y", None)
    assert m["revision"] == "b" * 40 and m["licence"] == "cc-by-4.0"
    assert [f["path"] for f in m["files"]] == ["data/eval.parquet", "data/train.parquet"]
    assert m["files"][0]["sha256"] == "c" * 64 and m["files"][1]["sha256"] == "a" * 64


# ----------------------------------------------------------------------------- schema and splits (G04, G05)
def test_missing_required_column_fails_schema(tmp_path, rows):
    for r in rows["eval"]:
        del r["stock_hour6_22_cnt"]
    root, m = write_dataset(tmp_path, rows)
    code, res = run_inspect(tmp_path, root, m)
    assert code == 2 and "G04_SCHEMA" in failed(res)


def test_type_conflict_across_files_fails_schema(tmp_path, rows):
    cast = {"eval": lambda t: t.set_column(t.schema.get_field_index("store_id"), "store_id",
                                           t.column("store_id").cast(pa.float64()))}
    root, m = write_dataset(tmp_path, rows, schema_override=cast)
    code, res = run_inspect(tmp_path, root, m)
    assert "G04_SCHEMA" in failed(res)
    assert "store_id" in res["gates"]["G04_SCHEMA"]["detail"]["type_conflicts"]


def test_unclassifiable_file_fails_splits(tmp_path, rows):
    root, m = write_dataset(tmp_path, rows, names=("data/train.parquet", "data/part-0001.parquet"))
    code, res = run_inspect(tmp_path, root, m)
    assert code == 2 and "G05_SPLITS_PRESENT" in failed(res)
    assert "data/part-0001.parquet" in res["gates"]["G05_SPLITS_PRESENT"]["detail"]["unclassified_files"]


def test_split_classifier():
    assert frn.classify_split("data/train-00000-of-00002.parquet") == "train"
    assert frn.classify_split("data/eval.parquet") == "eval"
    assert frn.classify_split("data/test/x.parquet") == "eval"
    assert frn.classify_split("data/trainer.parquet") == "UNKNOWN"


# ----------------------------------------------------------------------------- keys and leakage (G06–G09)
def test_duplicate_key_fails(tmp_path, rows):
    rows["train"].append(copy.deepcopy(rows["train"][3]))
    root, m = write_dataset(tmp_path, rows)
    code, res = run_inspect(tmp_path, root, m)
    assert "G06_KEYS_UNIQUE" in failed(res)


def test_eval_row_on_train_date_fails_overlap_and_temporal(tmp_path, rows):
    leak = copy.deepcopy(rows["eval"][0])
    leak["dt"] = rows["train"][-1]["dt"]
    leak["store_id"], leak["product_id"] = rows["train"][-1]["store_id"], rows["train"][-1]["product_id"]
    rows["eval"].append(leak)
    root, m = write_dataset(tmp_path, rows)
    code, res = run_inspect(tmp_path, root, m)
    assert {"G07_NO_SPLIT_KEY_OVERLAP", "G08_TEMPORAL_ORDER"} <= failed(res)


def test_temporal_order_fails_without_key_overlap(tmp_path, rows):
    rows["eval"][0]["dt"] = D0.isoformat()            # eval row before train end, new series-date key
    rows["eval"][0]["store_id"] = 2
    rows["eval"][0]["product_id"] = 3
    # remove the matching train row so the key is not duplicated across splits
    rows["train"] = [r for r in rows["train"] if not (r["store_id"] == 2 and r["product_id"] == 3 and r["dt"] == D0.isoformat())]
    root, m = write_dataset(tmp_path, rows)
    code, res = run_inspect(tmp_path, root, m)
    assert "G08_TEMPORAL_ORDER" in failed(res)
    assert "G07_NO_SPLIT_KEY_OVERLAP" not in failed(res)


def test_cold_start_series_fails(tmp_path, rows):
    for k in range(EVAL_DAYS):
        r = copy.deepcopy(rows["eval"][k])
        r["store_id"] = 9                                  # series absent from train
        rows["eval"].append(r)
    root, m = write_dataset(tmp_path, rows)
    code, res = run_inspect(tmp_path, root, m)
    assert "G09_NO_COLD_START" in failed(res)


def test_series_selection_ignores_eval_outcomes(tmp_path, rows):
    root, m = write_dataset(tmp_path, rows)
    run_inspect(tmp_path, root, m)
    sel1 = (tmp_path / "out" / "selected_series.csv").read_text()
    rows2 = copy.deepcopy(rows)
    for r in rows2["eval"]:                               # radically change eval stockouts, keep consistency
        flags = [1] * 24
        r["hours_stock_status"] = flags
        r["hours_sale"] = [0.0] * 24
        r["sale_amount"] = 0.0
        r["stock_hour6_22_cnt"] = 16
    t2 = tmp_path / "second"
    t2.mkdir()
    root2, m2 = write_dataset(t2, rows2)
    run_inspect(t2, root2, m2)
    sel2 = (t2 / "out" / "selected_series.csv").read_text()
    assert sel1 == sel2


# ----------------------------------------------------------------------------- validity and non-finite (G10, G11, G18)
def test_nan_sale_amount_fails_validity_and_nonfinite(tmp_path, rows):
    rows["train"][0]["sale_amount"] = float("nan")
    root, m = write_dataset(tmp_path, rows)
    code, res = run_inspect(tmp_path, root, m)
    assert {"G10_ROW_VALIDITY", "G11_NO_NONFINITE_REQUIRED"} <= failed(res)


def test_inf_in_hourly_sales_fails_nonfinite(tmp_path, rows):
    rows["train"][1]["hours_sale"][5] = float("inf")
    root, m = write_dataset(tmp_path, rows)
    code, res = run_inspect(tmp_path, root, m)
    assert "G11_NO_NONFINITE_REQUIRED" in failed(res)
    assert res["splits"]["train"]["exclusion_reasons_row_counts"].get("hours_sale_inf_element") == 1


def test_null_hourly_list_and_wrong_length_counted(tmp_path, rows):
    rows["train"][2]["hours_sale"] = None
    rows["train"][3]["hours_stock_status"] = rows["train"][3]["hours_stock_status"][:23]
    root, m = write_dataset(tmp_path, rows)
    code, res = run_inspect(tmp_path, root, m)
    reasons = res["splits"]["train"]["exclusion_reasons_row_counts"]
    assert reasons.get("hours_sale_null_list") == 1 and reasons.get("hours_stock_status_wrong_length") == 1
    assert "G10_ROW_VALIDITY" in failed(res)


def test_null_element_in_flags_counted(tmp_path, rows):
    rows["train"][4]["hours_stock_status"][3] = None
    root, m = write_dataset(tmp_path, rows)
    code, res = run_inspect(tmp_path, root, m)
    assert res["splits"]["train"]["exclusion_reasons_row_counts"].get("hours_stock_status_null_element") == 1
    assert "G11_NO_NONFINITE_REQUIRED" in failed(res)


def test_id_out_of_range_fails_key_range(tmp_path, rows):
    rows["train"][0]["store_id"] = 250_000
    root, m = write_dataset(tmp_path, rows)
    code, res = run_inspect(tmp_path, root, m)
    assert "G18_KEY_RANGE" in failed(res)


def test_null_date_fails_key_range(tmp_path, rows):
    rows["train"][0]["dt"] = None
    root, m = write_dataset(tmp_path, rows)
    code, res = run_inspect(tmp_path, root, m)
    assert "G18_KEY_RANGE" in failed(res)


def test_optional_column_nulls_reported_not_gated(tmp_path, rows):
    rows["train"][0]["avg_temperature"] = None
    rows["train"][1]["precpt"] = float("inf")
    root, m = write_dataset(tmp_path, rows)
    code, res = run_inspect(tmp_path, root, m)
    q = res["column_quality_all_rows"]
    assert q["avg_temperature"]["null"] == 1 and q["precpt"]["inf"] == 1
    assert code == 0


# ----------------------------------------------------------------------------- content checks (G12–G17)
def test_nonbinary_flag_fails(tmp_path, rows):
    rows["train"][0]["hours_stock_status"][7] = 2
    root, m = write_dataset(tmp_path, rows)
    code, res = run_inspect(tmp_path, root, m)
    assert "G12_FLAGS_BINARY" in failed(res)


def test_hourly_daily_mismatch_fails(tmp_path, rows):
    rows["train"][0]["sale_amount"] += 0.5
    root, m = write_dataset(tmp_path, rows)
    code, res = run_inspect(tmp_path, root, m)
    assert "G13_HOURLY_DAILY_RECON" in failed(res)
    assert res["splits"]["train"]["hourly_vs_daily_mismatch"]["numerator"] == 1


def test_float_tolerance_does_not_false_alarm(tmp_path, rows):
    rows["train"][0]["sale_amount"] += 1e-9
    root, m = write_dataset(tmp_path, rows)
    code, res = run_inspect(tmp_path, root, m)
    assert res["splits"]["train"]["hourly_vs_daily_mismatch"]["numerator"] == 0


def test_stockout_count_mismatch_fails(tmp_path, rows):
    rows["train"][0]["stock_hour6_22_cnt"] += 3
    root, m = write_dataset(tmp_path, rows)
    code, res = run_inspect(tmp_path, root, m)
    assert "G14_STOCKOUT_COUNT_RECON" in failed(res)


def test_reversed_polarity_fails(tmp_path, rows):
    for split in rows:
        for r in rows[split]:
            r["hours_stock_status"] = [1 - f for f in r["hours_stock_status"]]
            r["stock_hour6_22_cnt"] = sum(r["hours_stock_status"][6:22])
    root, m = write_dataset(tmp_path, rows)
    code, res = run_inspect(tmp_path, root, m)
    assert "G15_FLAG_POLARITY" in failed(res)


def test_negative_sales_fail(tmp_path, rows):
    r = rows["train"][0]
    r["hours_sale"][8] = -0.01
    r["sale_amount"] = float(sum(r["hours_sale"]))
    root, m = write_dataset(tmp_path, rows)
    code, res = run_inspect(tmp_path, root, m)
    assert "G16_NONNEGATIVE" in failed(res)


def test_missing_day_fails_coverage(tmp_path, rows):
    rows["train"] = [r for r in rows["train"] if not (r["store_id"] == 0 and r["product_id"] == 0 and r["dt"] == (D0 + dt.timedelta(5)).isoformat())]
    root, m = write_dataset(tmp_path, rows)
    code, res = run_inspect(tmp_path, root, m)
    assert "G17_COVERAGE" in failed(res)


def test_duplicate_cannot_mask_missing_day(tmp_path, rows):
    target = (D0 + dt.timedelta(5)).isoformat()
    rows["train"] = [r for r in rows["train"] if not (r["store_id"] == 0 and r["product_id"] == 0 and r["dt"] == target)]
    rows["train"].append(copy.deepcopy(rows["train"][0]))  # duplicate of series (0,0) day 0
    root, m = write_dataset(tmp_path, rows)
    code, res = run_inspect(tmp_path, root, m)
    assert {"G06_KEYS_UNIQUE", "G17_COVERAGE"} <= failed(res)


# ----------------------------------------------------------------------------- denominators (hand-computed)
def tiny_rows():
    """Two series × 2 train days + 1 eval day, values chosen so every rate is hand-checkable."""
    def row(s, day, flags, sales):
        return dict(store_id=s, product_id=0, first_category_id=0, dt=(D0 + dt.timedelta(day)).isoformat(),
                    sale_amount=float(sum(sales)), hours_sale=[float(x) for x in sales],
                    stock_hour6_22_cnt=int(sum(flags[6:22])), hours_stock_status=flags, discount=1.0)
    z = [0] * 24
    late = [0] * 18 + [1] * 6            # out of stock 18:00–23:59 → 4 flagged hours inside 06–21
    full = [1] * 24
    sale_some = [0.0] * 24
    sale_some[9] = 0.2
    train = [row(0, 0, z, sale_some), row(0, 1, late, sale_some), row(1, 0, z, [0.0] * 24), row(1, 1, full, [0.0] * 24)]
    ev = [row(0, 2, z, sale_some), row(1, 2, z, sale_some)]
    return {"train": train, "eval": ev}


def test_denominators_are_explicit_and_correct(tmp_path):
    rows = tiny_rows()
    invalid = copy.deepcopy(rows["train"][0])
    invalid["dt"] = (D0 + dt.timedelta(-1)).isoformat()   # extra (valid key) row that is NOT analysable
    invalid["sale_amount"] = float("nan")
    rows["train"].append(invalid)
    root, m = write_dataset(tmp_path, rows)
    code, res = run_inspect(tmp_path, root, m)
    tr = res["splits"]["train"]
    assert tr["rows"] == 5 and tr["analysable_rows"] == 4 and tr["excluded_rows"]["numerator"] == 1
    so = tr["stockouts_window_06_21"]
    assert so["days_any_stockout"] == {"numerator": 2, "denominator": 4, "value": 0.5}
    assert so["days_fully_out_of_stock"] == {"numerator": 1, "denominator": 4, "value": 0.25}
    assert tr["zero_sales_while_fully_available"] == {"numerator": 1, "denominator": 2, "value": 0.5}
    # flagged cells: late day 6 + full day 24 = 30; positive sales in flagged hours: 0
    assert tr["polarity"]["p_sale_pos_given_flag1"] == {"numerator": 0, "denominator": 30, "value": 0.0}
    # unflagged cells: 24 + 18 + 24 = 66; positive sales among them: day0 s0 (1) + day1 s0 (1) = 2
    assert tr["polarity"]["p_sale_pos_given_flag0"] == {"numerator": 2, "denominator": 66, "value": 2 / 66}
    assert so["first_stockout_hour_distribution"] == {"6": 1, "18": 1} or so["first_stockout_hour_distribution"] == {6: 1, 18: 1}
    assert so["episode_length_hours"] in ({"4": 1, "16": 1}, {4: 1, 16: 1})
    # hourly share at 20:00: flagged on late day and full day → 2/4
    assert so["hourly_stockout_share_by_hour"][20] == 0.5
    assert so["hourly_stockout_share_by_hour"][7] == 0.25
    assert tr["noninteger_daily_sales"]["denominator"] == 4


def test_runs_stats_multiple_episodes():
    S = np.array([[0, 1, 1, 0, 1, 0], [1, 1, 1, 1, 1, 1], [0, 0, 0, 0, 0, 0]], dtype=np.int8)
    eps, first, lengths = frn.runs_stats(S)
    assert eps.tolist() == [2, 1, 0]
    assert first.tolist() == [1, 0, -1]
    assert lengths.tolist() == [2, 1, 6]


def test_exit_code_on_crash_is_not_gate_failure(tmp_path):
    with pytest.raises(FileNotFoundError):
        frn.main(["run", "--local-dir", str(tmp_path / "nope"), "--manifest", str(tmp_path / "missing.json"),
                  "--out", str(tmp_path / "o")])


def test_selection_requires_eval_presence(tmp_path, rows):
    # series (2,3) has train history but no eval rows → must never be selected
    rows["eval"] = [r for r in rows["eval"] if not (r["store_id"] == 2 and r["product_id"] == 3)]
    root, m = write_dataset(tmp_path, rows)
    run_inspect(tmp_path, root, m, extra=["--select-n", "100"])
    sel = (tmp_path / "out" / "selected_series.csv").read_text().splitlines()[1:]
    assert sel and not any(line.startswith("2,3,") for line in sel)
