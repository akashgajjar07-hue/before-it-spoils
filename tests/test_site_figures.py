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


# ---- December final transformation ---------------------------------------------------------------------------
def test_six_product_best_points_and_positions(D):
    P = D["products"]
    want = {"daily_bread": (81.3, "low edge of tested range"), "strawberries_250g": (95.0, "inside tested range"),
            "bagged_salad_150g": (96.4, "inside tested range"), "tomatoes_kg": (99.1, "high edge of tested range"),
            "milk_1l": (99.7, "high edge of tested range"), "yoghurt_500g": (99.6, "high edge of tested range")}
    for s, (fill, pos) in want.items():
        assert round(P[s]["best"]["fill"] * 100, 1) == fill and P[s]["best_position"] == pos
    assert not P["strawberries_250g"]["gain_is_clear"]          # interior, indistinguishable from the 95% setting
    assert P["daily_bread"]["breakeven_extra_cost_per_unserved_unit_aed"] == 3.01


def test_stockout_cost_is_labelled_hypothetical_and_published_row_matches(D):
    sc = D["stockout_cost"]
    assert sc["label"].startswith("HYPOTHETICAL") and sc["multiples"][0] == 0
    b0 = sc["products"]["daily_bread"][0]
    assert b0["best_alpha"] == 0.505 and b0["gain_vs_ref95_pct"] == D["recon"]["headline"]["gain_pct"]


def test_december_diagnostics_match_their_source_files(D):
    z = D["december"]
    assert round(z["alpha050"]["0.5"]["demand_met"] * 100, 1) == 68.1 and z["alpha050"]["0.5"]["zero_order_days"] == 13.0
    assert z["path"]["v1@0.505"][0]["day1"] == 0.0 and z["path"]["v2@0.505"][0]["day1"] == 1.0
    assert not any(a["interior_rule_met"] for k, a in z["dec020"].items() if k != "A_v1")
    by = {r["sku"]: r for r in z["by_product"]}
    assert all(abs(by[s]["waste_P0"] - by[s]["waste_P2b"]) < 1e-12 for s in SKUS if s != "daily_bread")


def test_claim_ledger_complete_and_retired_figures_not_on_main_page(D):
    need = {"claim", "value", "displayed", "unit", "denominator", "version", "runs", "source", "method", "status", "limitation"}
    assert all(need <= set(r) for r in D["ledger"]) and len(D["ledger"]) >= 20
    assert D["ledger"][0]["displayed"] == "+33.8%"   # the held-out result leads
    html = (SITE / "index.html").read_text()
    for retired in ("+42%", "+48%", "+56%", "+58%", " 42%", " 48%", " 56%", " 58%"):
        assert retired not in html


def test_no_first_person_authorship_on_main_page():
    import re
    text = re.sub(r"<[^>]+>", " ", (SITE / "index.html").read_text())
    assert not re.search(r"\bI (built|found|fixed|confirmed|cannot|chose)\b|What I ", text)


# ---- Lost-customer cost (final master brief, section 12.1) ----------------------------------------------------
def _adj(c, pen):
    return c["profit_exact"] - pen * c["lost_exact"]


def test_lost_customer_cost_reference_is_a_candidate_and_never_beaten_by_choice(D):
    """When the stores' own 95% reference is in the candidate set, the highest adjusted-profit candidate can never
    earn less than that reference, at any extra cost per unserved unit."""
    L = D["lost_customer_cost"]
    assert L["label"].startswith("HYPOTHETICAL")
    for s in SKUS:
        P = L["products"][s]; C = P["candidates"]
        ref = [c for c in C if c["kind"] == "reference"]
        assert len(ref) == 1 and ref[0]["id"] == "ref95"
        assert len([c for c in C if c["kind"] == "shared"]) == len(D["curves"][s]["P0"])  # complete tested set
        steps = int(P["max_extra_cost"] * 100)
        for i in range(steps + 1):
            pen = i / 100
            best = max(_adj(c, pen) for c in C)
            assert best >= _adj(ref[0], pen) - 1e-9


def test_lost_customer_cost_envelope_matches_brute_force(D):
    for s in SKUS:
        P = D["lost_customer_cost"]["products"][s]; C = {c["id"]: c for c in P["candidates"]}
        env = P["envelope"]
        assert env[0]["from"] == 0 and abs(env[-1]["to"] - P["max_extra_cost"]) < 1e-6
        for a, b in zip(env, env[1:]):
            assert a["to"] == b["from"] and a["winner"] != b["winner"]
        for g in env:
            mid = (g["from"] + g["to"]) / 2
            top = max(_adj(c, mid) for c in C.values())
            assert abs(_adj(C[g["winner"]], mid) - top) < 1e-6


def test_lost_customer_cost_table_rows_use_full_candidate_set(D):
    rows = {r["multiple"]: r for r in D["stockout_cost"]["products"]["daily_bread"]}
    assert rows[0]["best_alpha"] == 0.505 and rows[0]["gain_vs_ref95_pct"] == 46.0
    # At AED 10 per unserved loaf the stores' own 95% settings earn most: no shared setting beats them.
    assert rows[5]["best_is_reference"] and rows[5]["gain_vs_ref95_pct"] == 0.0
    for s in SKUS:
        for r in D["stockout_cost"]["products"][s]:
            assert r["gain_vs_ref95_pct"] is None or r["gain_vs_ref95_pct"] >= 0
    # The pairwise break-even (81.3% setting vs reference) is a different quantity from the point where the
    # reference becomes the highest-profit candidate.
    B = D["lost_customer_cost"]["products"]["daily_bread"]
    assert B["pairwise_breakeven_best0_vs_ref"] == 3.01
    assert 6.5 < B["reference_first_best_at"] < 6.6


def test_exact_and_rounded_values_agree(D):
    for s in SKUS:
        for c in D["lost_customer_cost"]["products"][s]["candidates"]:
            assert abs(c["profit_exact"] - c["profit"]) <= 0.5 and abs(c["lost_exact"] - c["lost_units"]) <= 0.5


def test_evidence_prose_matches_lost_customer_cost_data():
    """The evidence room states the two bread thresholds in prose; they must match the generated data."""
    import json, pathlib
    root = pathlib.Path(__file__).resolve().parents[1]
    d = json.loads((root / "site_fresh/data/fresh.json").read_text())
    b = d["lost_customer_cost"]["products"]["daily_bread"]
    html = (root / "site_fresh/evidence.html").read_text()
    assert f"AED {b['pairwise_breakeven_best0_vs_ref']:.2f} per loaf" in html
    assert f"AED {b['reference_first_best_at']:.2f} per loaf" in html


def test_ledger_rows_have_registry_fields_and_unique_ids():
    import json, pathlib
    root = pathlib.Path(__file__).resolve().parents[1]
    led = json.loads((root / "site_fresh/data/fresh.json").read_text())["ledger"]
    ids = [r["id"] for r in led]
    assert len(ids) == len(set(ids))
    for r in led:
        for k in ("claim", "value", "displayed", "unit", "denominator", "version", "experiment", "comparison", "scenario", "horizon", "metric", "source", "status", "limitation"):
            assert k in r, (r["id"], k)
    bw = next(r for r in led if r["claim"] == "Bread thrown away at the 95% target")
    assert bw["displayed"] == f"{bw['value']:.1%}"


def test_tomorrows_order_rule_receipts_match_trace_for_every_store_and_week():
    """The game replays each store's recorded day hour by hour. For the store rule, that replay must reproduce
    the simulation's own sold, wasted and unserved counts on every measured day of every store."""
    import json, pathlib
    root = pathlib.Path(__file__).resolve().parents[1]
    T = json.loads((root / "site_fresh/data/bread_trace.json").read_text())
    for s in ("S1", "S2", "S3"):
        days = [r for r in T[s]["days"] if r["day"] >= 43]
        assert len(days) // 7 >= 12
        for r in days:
            assert len(r["hourly_demand"]) == 24 and sum(r["hourly_demand"]) == r["demand"]
            stock, sold = r["received"], 0
            for d in r["hourly_demand"]:
                x = min(stock, d); stock -= x; sold += x
            assert sold == r["sold"], (s, r["day"])
            assert r["received"] - sold == r["wasted"], (s, r["day"])
            assert r["demand"] - sold == r["lost"], (s, r["day"])


def test_print_shows_scroll_revealed_content():
    """Pictures and bars that appear on scroll must still print (PDF export of Life of Fresh Food)."""
    css = (SITE / "css/fresh.css").read_text()
    js = (SITE / "js/app.js").read_text()
    assert "@media print" in css
    assert ".fade, .filmstrip li { opacity: 1 !important" in css
    assert "html.printing .filmstrip li" in css
    assert 'addEventListener("beforeprint"' in js


def test_lost_customer_chart_names_95_reference_in_legend():
    """The 95% reference is named in the legend, not by an in-plot label that collided with other text."""
    js = (SITE / "js/app.js").read_text()
    assert '"95% of demand met"' in js
    assert '"Stores\' own 95% settings (reference)"' in js


# ---- rc-dec17.1 maintenance (17 Dec 2026): wording and presentation only ----

def test_all_usable_cross_check(D):
    """The 95% break-even range is also computed over all 99 usable settings, so both ranges can be stated with their sets."""
    b = D["lost_customer_cost"]["products"]["daily_bread"]["all_usable"]
    assert b["settings"] == 99 and b["best_alpha_no_extra_cost"] == 0.505
    assert round(b["reference_first_best_at"], 2) == 6.66 and round(b["reference_best_upto"], 2) == 15.13
    assert D["lost_customer_cost"]["products"]["strawberries_250g"]["all_usable"]["reference_first_best_at"] is None
    ev = (SITE / "evidence.html").read_text()
    assert "AED 6.56 per loaf among the 22 settings shown" in ev and "AED 6.66 up to AED 15.13 when all 99 usable settings" in ev


def test_minimum_gain_claims_are_floored_and_scoped(D):
    """'At least N%' must not exceed the minimum it summarises, and is scoped to the settings shown."""
    ev = (SITE / "evidence.html").read_text()
    js = (SITE / "js/app.js").read_text()
    assert "at least 47%" not in ev and "at least 46% more" in ev
    assert "Every version 1 setting shown that met" in js and "Math.floor(hl.band_min_gain_v1)" in js


def test_section_links_and_tables_are_reachable():
    css = (SITE / "css/fresh.css").read_text()
    js = (SITE / "js/app.js").read_text(); ejs = (SITE / "js/evidence.js").read_text()
    assert "scroll-margin-top" in css
    assert "location.hash.length > 1" in js  # direct links re-scroll once the charts are drawn
    for src in (js, ejs):
        assert 'box.setAttribute("tabindex", "0")' in src and 'box.setAttribute("role", "region")' in src


def test_release_identifier_shown():
    for p in ("index.html", "evidence.html"):
        assert "Release rc-dec17.1" in (SITE / p).read_text()
    assert "rc-dec17.1" in (ROOT / "README.md").read_text()


def test_versions_chart_keeps_lowest_point_inside_plot():
    js = (SITE / "js/app.js").read_text()
    assert "Math.min(...all.map(pr)) * .8" not in js  # scaled a negative minimum upward, drawing the point on the axis labels
