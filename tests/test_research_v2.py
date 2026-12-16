"""Regression tests for the research v2 diagnostics (16 Dec 2026). They pin two diagnosed facts so a later
change cannot silently alter them: P2a orders exactly like P0 under DEC-001 option A when stock is reordered
daily, and the v1 model starts every run with an empty store unless DEC-019 option B is switched on."""
import sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from before_it_spoils import decisions as dec
from before_it_spoils.experiments import simulate
from before_it_spoils.demand.synthetic import synthetic_profiles


@pytest.fixture(scope="module")
def ctx():
    return simulate.build_context("synthetic", synthetic_profiles())


@pytest.mark.parametrize("sku", ["daily_bread", "milk_1l", "strawberries_250g"])
def test_p2a_equals_p0_under_dec001_option_a(ctx, sku):
    assert dec.option("DEC-001", "synthetic")["_option"] == "A"
    a = simulate.run("P0", .9, "S1", sku, 7, "baseline", ctx)
    b = simulate.run("P2a", .9, "S1", sku, 7, "baseline", ctx)
    assert a["units"] == b["units"]
    assert a["money"]["contribution"] == pytest.approx(b["money"]["contribution"])


def test_v1_starts_empty_and_v2_opening_stock_is_opt_in(ctx):
    v1 = simulate.run("P0", .9, "S1", "daily_bread", 7, "baseline", ctx)
    v2 = simulate.run("P0", .9, "S1", "daily_bread", 7, "baseline", ctx,
                      decision_opts={"DEC-019": dec.get("DEC-019")["options"]["B"]})
    assert dec.get("DEC-019")["status"] == "PROPOSED"          # not part of any published result
    assert v1["units"]["demand"] == v2["units"]["demand"]       # demand is external to the policy
    assert v1["identity"]["holds"] and v2["identity"]["holds"]
    assert v1["units"] != v2["units"]                           # the opening stock changes the outcome
