"""Consistency tests for the frozen policy and experiment configuration (no simulation is run)."""
import json, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
POL = json.loads((ROOT / "config/policies_frozen_v1.json").read_text())
EXP = json.loads((ROOT / "config/experiment_frozen_v1.json").read_text())


def test_exactly_five_policies():
    assert sorted(POL["policies"]) == ["P0", "P1", "P2a", "P2b", "P3"]


def test_policies_differ_only_on_declared_axes():
    axes = {"name", "forecast_input", "position_adjustment", "cap", "rounding"}
    for p in POL["policies"].values():
        assert set(p) == axes


def test_combined_policy_is_composition():
    P = POL["policies"]
    assert P["P3"]["forecast_input"] == "as P1" and P["P3"]["cap"] == "as P2b"
    assert P["P0"]["cap"] == P["P1"]["cap"] == P["P2a"]["cap"] == "none"


def test_equal_tuning_budget_and_disjoint_seeds():
    assert EXP["calibration"]["tuned_parameter"].startswith("alpha only")
    cal, hold = set(EXP["seeds"]["calibration"]), set(EXP["seeds"]["holdout"])
    assert not cal & hold and len(hold) == 100 and set(EXP["seeds"]["stress"]) <= hold


def test_warm_up_matches_longest_rsl():
    longest = max(int(k) for s in POL["common"]["skus"].values() for k in s["rsl_at_receipt_days"])
    assert EXP["horizon_days"]["warm_up"] == 2 * longest


def test_rsl_distributions_sum_to_one_and_moq_is_pack_multiple():
    for name, s in POL["common"]["skus"].items():
        assert abs(sum(s["rsl_at_receipt_days"].values()) - 1) < 1e-9, name
        assert abs(sum(s["lead_time_days"].values()) - 1) < 1e-9, name
        assert s["moq"] % s["case_pack"] == 0, name
        assert s["cost_aed"] < s["price_aed"], name


def test_freeze_hashes_match():
    r = subprocess.run([sys.executable, "-I", str(ROOT / "freeze_check.py")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout
