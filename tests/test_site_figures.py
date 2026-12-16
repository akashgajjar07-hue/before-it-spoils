"""Regression tests for the figures the Before It Spoils site shows (16 Dec 2026 refinement).
They read the site's own data files, so a rebuild that silently changes a headline number, mixes
experiments, or loses a field the page depends on fails here before anyone sees it."""
import json
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site_fresh"
SKUS = ["daily_bread", "strawberries_250g", "bagged_salad_150g", "tomatoes_kg", "milk_1l", "yoghurt_500g"]


@pytest.fixture(scope="module")
def D():
    return json.loads((SITE / "data/fresh.json").read_text())


@pytest.fixture(scope="module")
def T():
    return json.loads((SITE / "data/bread_trace.json").read_text())


def test_headline_is_same_runs_comparison(D):
    h = D["recon"]["headline"]
    assert h["best"]["alpha"] == 0.505
    assert round(h["best"]["fill"] * 100, 1) == 81.3 and h["best"]["profit"] == 16270
    assert round(h["ref"]["fill"] * 100, 1) == 95.1 and h["ref"]["profit"] == 11141
    assert h["ref"]["seeds"] == 30  # sweep runs only: never mixed with the 100-run held-out test
    assert h["gain_pct"] == 46.0
    assert h["gain_pct"] == round((h["best"]["profit"] / h["ref"]["profit"] - 1) * 100, 1)


def test_holdout_and_v2_and_band_figures(D):
    h = D["recon"]["headline"]
    assert h["holdout90_vs_95_pct"] == 33.8 and h["h90"]["seeds"] == h["h95"]["seeds"] == 100
    assert h["v2_gain_pct"] == 52.0 and h["v2_best"]["alpha"] == 0.5
    assert h["band_min_gain_v1"] == 39.2  # why "79-87% gives >40% in both versions" was corrected
    assert h["band_min_gain_v2"] == 46.8


def test_retired_figures_are_kept_and_labelled(D):
    rows = {r["figure"]: r for r in D["recon"]["rows"]}
    for f in ["+56%", "+48%", "+58%", "83% of demand met, +42%", "84% of demand met", "82% of demand met"]:
        assert rows[f]["status"] == "retired"
    assert rows["81% of demand met, +46%"]["status"] == "authoritative"
    assert rows["79% of demand met, +52%"]["status"] == "diagnostic"
    assert not any("served" in r["figure"] for r in D["recon"]["rows"])


def test_store_95pct_reference_and_six_product_waste(D):
    ref = D["cal_ref95"]["daily_bread"]["P0"]
    assert round(ref["fill"] * 100, 2) == 95.14 and round(ref["profit"]) == 11141
    w = {s: D["holdout"][s]["P0"]["0.95"] for s in SKUS}
    assert (w["daily_bread"]["wasted_units"], w["daily_bread"]["supplied_units"]) == (3777, 15508)
    assert round(w["daily_bread"]["waste"] * 100, 1) == 24.4
    assert round(w["strawberries_250g"]["waste"] * 100, 1) == 1.7
    assert round(w["bagged_salad_150g"]["waste"] * 100, 1) == 0.8
    for s in ["tomatoes_kg", "milk_1l", "yoghurt_500g"]:
        assert w[s]["waste"] < 0.0005
    for s in SKUS:  # waste is pooled (units thrown away over units supplied); unit counts are per-run means, rounded
        assert abs(w[s]["waste"] - w[s]["wasted_units"] / w[s]["supplied_units"]) <= 0.5 / w[s]["supplied_units"] + 1e-6


def test_bread_curve_starts_at_lowest_reliable_setting(D):
    pts = D["curves"]["daily_bread"]["P0"]
    assert pts[0]["alpha"] == 0.505
    best = max(pts, key=lambda p: p["profit"])
    assert best["alpha"] == pts[0]["alpha"]  # boundary result: no interior optimum is claimed


def test_lead_times_present_for_delivery_wording(D):
    for s in SKUS:
        assert D["skus"][s]["lead_time_days"]
    assert D["skus"]["yoghurt_500g"]["lead_time_days"] in (2, {"2": 1.0})


def test_hero_day_is_50_38_12(T):
    day = next(d for d in T["S1"]["days"] if d["day"] == 47)
    assert (day["received"], day["sold"], day["wasted"], day["lost"], day["demand"]) == (50, 38, 12, 0, 38)
    assert sum(day["hourly_sold"]) == 38 and len(day["hourly_demand"]) == 24


def test_game_weeks_are_whole_and_from_measured_days(T):
    for s in ["S1", "S2", "S3"]:
        measured = [d for d in T[s]["days"] if d["day"] >= 43]
        assert len(measured) // 7 == 12
        for d in measured:
            assert d["sold"] + d["lost"] == d["demand"] and sum(d["hourly_demand"]) == d["demand"]
