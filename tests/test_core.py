"""Core project tests: engine reproduces the reference oracle (AT-01/AT-02/AT-03), R-CP equals the frozen
reference implementation, conservation + cost identity under random operations, RNG/CRN discipline, demand
generation, M2-v2, decision gating, frontend data schemas."""
import importlib.util, math, random, sys
from pathlib import Path
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from before_it_spoils.inventory.engine import Inventory, Order, UnverifiedLotError, ApprovalRequired
from before_it_spoils.policies import rcp
from before_it_spoils.finance import ledger
from before_it_spoils.demand import generator, m2v2
from before_it_spoils import rng as rngmod, decisions as dec

spec = importlib.util.spec_from_file_location("reference_ledger", ROOT / "validation" / "reference_ledger.py")
ref = importlib.util.module_from_spec(spec); sys.modules["reference_ledger"] = ref; spec.loader.exec_module(ref)


def at01(rule):
    inv = Inventory("T", "x", 6.0, rule=rule)
    inv.add_opening_lot(20, 4, lot_id="A", receipt_day=0, receipt_seq=1)
    inv.place_order(Order("B", 0, 30, 1, 2, 2, "T")); inv.place_order(Order("C", 0, 20, 3, 4, 4, "T"))
    lost = 0
    for t in range(1, 5):
        inv.receive(t); lost += inv.issue(t, 12, 15)["lost"]; inv.expire(t); inv.check(t + 1)
    return inv, lost


@pytest.mark.parametrize("rule,exp", [("FIFO", (50, 20, 10, 0)), ("FEFO", (60, 0, 0, 10))])
def test_at01_engine_matches_reference(rule, exp):
    inv, lost = at01(rule)
    t = inv.totals()
    assert (t["SOLD"], t["W"], lost, t["sellable"]) == exp
    r = ref.Ledger([ref.Lot("A", 0, 1, 20, 4, 6.0), ref.Lot("B", 1, 1, 30, 2, 6.0), ref.Lot("C", 3, 1, 20, 6, 6.0)], price=10)
    for _ in range(4): r.step(15, rule)
    assert r.totals()["units"]["sold"] == t["SOLD"] and r.totals()["units"]["wasted"] == t["W"]


def test_at02_fifo_equals_fefo_in_expiry_order():
    res = []
    for rule in ("FIFO", "FEFO"):
        inv = Inventory("T", "x", 6.0, rule=rule)
        inv.add_opening_lot(20, 2, lot_id="A")
        inv.place_order(Order("B", 0, 30, 1, 4, 4, "T")); inv.place_order(Order("C", 0, 20, 3, 4, 4, "T"))
        for t in range(1, 5): inv.receive(t); inv.issue(t, 10, 15); inv.expire(t)
        res.append((inv.totals()["SOLD"], inv.totals()["W"]))
    assert res[0] == res[1]


def test_at03_tie_break_tuple_key():
    inv = Inventory("T", "x", 6.0)
    inv.add_opening_lot(10, 3, lot_id="Z", receipt_day=1, receipt_seq=1)
    inv.add_opening_lot(10, 3, lot_id="Y", receipt_day=0, receipt_seq=2)
    inv.add_opening_lot(10, 3, lot_id="X", receipt_day=0, receipt_seq=1)
    inv.issue(1, 9, 15)
    assert inv.lots["X"].flows["SOLD"] == 10 and inv.lots["Y"].flows["SOLD"] == 5 and inv.lots["Z"].flows["SOLD"] == 0


@pytest.mark.parametrize("seed", range(300))
def test_rcp_equals_reference(seed):
    r = random.Random(seed)
    cp = r.choice([1, 5, 6, 8, 10, 12]); moq = r.choice([0, cp, 2 * cp]); cap = r.choice([math.inf, r.uniform(0, 80)])
    q = r.uniform(0, 100) if math.isinf(cap) else r.uniform(0, cap); gap = r.random() < .5
    assert rcp.round_order(q, cp, moq, cap, gap) == ref.round_order(q, cp, moq, cap, gap)


def test_six_rev03_cases():
    for args, exp in [((45.24, 12, 0, 50.24, False), (48, "WITHIN_CAP")), ((10.24, 12, 0, 10.24, False), (12, "WITHIN_CAP_TOLERANCE")),
                      ((10.24, 12, 24, 10.24, False), (0, "DEFERRED_BY_CAP")), ((10.24, 12, 96, 10.24, False), (0, "DEFERRED_BY_CAP")),
                      ((80.0, 12, 96, 80.0, True), (96, "CAP_OVERRIDE_FOR_AVAILABILITY")), ((80.0, 12, 24, 80.0, True), (84, "WITHIN_CAP_TOLERANCE"))]:
        assert rcp.round_order(*args) == exp


@pytest.mark.parametrize("seed", range(150))
def test_conservation_and_cost_identity_property(seed):
    r = random.Random(seed)
    inv = Inventory("T", "x", 5.0, pull_at_start=r.random() < .3)
    inv.add_opening_lot(r.randint(0, 30), r.randint(0, 5))
    s0 = ledger.snapshot(inv)
    for t in range(1, 12):
        if r.random() < .6: inv.place_order(Order(f"O{t}", t - 1, r.randint(1, 30), t + r.randint(0, 2), r.randint(-1, 5), 3, "T"))
        inv.receive(t); inv.start_of_day(t)
        for h in range(8, 20, 3): d = r.randint(0, 6); inv.issue(t, h, d, r.randint(0, d))
        inv.expire(t)
        if r.random() < .2: inv.adjust_plus(r.randint(1, 3), t)
        if r.random() < .2: inv.adjust_minus(r.randint(1, 3), t)
        held = [l for l in inv.lots.values() if l.hold and l.expiry_verified]
        if held and r.random() < .3: inv.reject(held[0].lot_id, held[0].hold, "QA tester", t)
        inv.check(t + 1)
    w = ledger.window(s0, ledger.snapshot(inv), 0.0, 0.0, 0.3, 0)
    assert w["identity"]["holds"]


def test_found_stock_blocks_release_until_resolved():
    inv = Inventory("T", "x", 5.0); inv.add_opening_lot(10, 5)
    lid = inv.adjust_plus(3, 1)
    assert inv.lots[lid].hold == 3 and not inv.lots[lid].expiry_verified
    with pytest.raises(UnverifiedLotError): inv.release(lid, 3, "QA lead", 1)
    with pytest.raises(ApprovalRequired): inv.resolve_identity(lid, 5, "", 1)
    inv.resolve_identity(lid, 5, "QA lead", 1); inv.release(lid, 3, "QA lead", 1)
    assert inv.lots[lid].sellable == 3; inv.check(1)


def test_hold_expiry_and_expired_receipt():
    inv = Inventory("T", "x", 5.0)
    inv.place_order(Order("O", 0, 10, 3, 0, 0, "T"))      # arrives already outside eligibility
    inv.receive(3); assert inv.total_sellable() == 0 and inv.total_hold() == 10
    inv.expire(3); assert inv.totals()["WH"] == 10; inv.check(4)


def test_demand_two_stage_profile_does_not_change_daily_totals():
    w1 = np.r_[np.zeros(7), np.ones(16), 0]; w2 = generator.shift_profile(w1 / w1.sum(), 2)
    a = generator.DemandModel(30, generator.k_from_cv(30, .45), [1] * 7, w1)
    b = generator.DemandModel(30, generator.k_from_cv(30, .45), [1] * 7, w2)
    s1, s2 = rngmod.external_streams(1, "S1", "x"), rngmod.external_streams(1, "S1", "x")
    for t in range(1, 50):
        assert a.draw(t, s1["daily_demand"], s1["intraday"])[0] == b.draw(t, s2["daily_demand"], s2["intraday"])[0]


def test_nb_variance_matches_cv():
    k = generator.k_from_cv(60, .25); rng = np.random.default_rng(0)
    x = np.array([generator.draw_daily(rng, 60, k) for _ in range(40000)])
    assert abs(x.std() / x.mean() - .25) < .01


def test_m2v2_never_below_observed_and_fallback_labels():
    w = np.r_[np.zeros(7), np.ones(16) / 16, 0]
    av = np.arange(24) < 9                                 # only 2 operating hours available -> share 0.125
    r = m2v2.estimate_day(5.0, av, w, fallback=3.0)
    assert r["method"] == m2v2.FALLBACK_LOW and r["estimate"] == 5.0
    assert m2v2.estimate_day(4.0, np.arange(24) < 18, w, 99)["method"] == m2v2.RESCALED
    assert m2v2.estimate_day(0.0, np.zeros(24, bool), w, 7.0)["method"] == m2v2.IMPUTED


def test_research_mode_blocks_on_pending_decisions():
    d = dec.get("DEC-003")
    if d["status"] not in dec.ACCEPTED_STATES:
        with pytest.raises(dec.DecisionPending): dec.option("DEC-003", "research")
    assert dec.option("DEC-003", "synthetic")["_option"] == d["proposed_option"]


def test_policies_do_not_shift_external_demand():
    from before_it_spoils.experiments import simulate
    from before_it_spoils.demand.synthetic import synthetic_profiles
    ctx = simulate.build_context("synthetic", synthetic_profiles())
    a = simulate.run("P0", .9, "S1", "strawberries_250g", 3, "baseline", ctx)
    b = simulate.run("P2b", .95, "S1", "strawberries_250g", 3, "baseline", ctx)
    assert a["units"]["demand"] == b["units"]["demand"] and a["identity"]["holds"] and b["identity"]["holds"]


# --- Stage B non-interactive authorization (DEC-018) -------------------------------------------------------------
from before_it_spoils.validation import authorization as authz


def _authz_sandbox(monkeypatch, tmp_path, autos_pass=True):
    rec_path = tmp_path / "authorization.json"
    monkeypatch.setattr(authz.paths, "AUTHORIZATION", rec_path)
    monkeypatch.setattr(authz, "evidence_hash", lambda: "test-hash")
    monkeypatch.setattr(authz.state, "mark", lambda *a, **k: None)
    monkeypatch.setattr(authz, "auto_checks", lambda: {
        "C1_tests_and_freeze": {"passed": True, "detail": "test"},
        "C2_dataset_gates": {"passed": autos_pass, "detail": "test"}})
    return rec_path


def test_authorize_flag_refuses_short_name(monkeypatch, tmp_path):
    rec_path = _authz_sandbox(monkeypatch, tmp_path)
    for bad in (None, "", "  ", "Ak", " A "):
        with pytest.raises(authz.AuthorizationRefused):
            authz.non_interactive(bad, True, print_fn=lambda *a: None)
    assert not rec_path.exists()


def test_authorize_flag_refuses_when_automatic_check_fails(monkeypatch, tmp_path):
    rec_path = _authz_sandbox(monkeypatch, tmp_path, autos_pass=False)
    with pytest.raises(authz.AuthorizationRefused, match="C2_dataset_gates"):
        authz.non_interactive("Akash Gajjar", True, print_fn=lambda *a: None)
    assert not rec_path.exists()


def test_authorize_flag_required(monkeypatch, tmp_path):
    rec_path = _authz_sandbox(monkeypatch, tmp_path)
    with pytest.raises(authz.AuthorizationRefused):
        authz.non_interactive("Akash Gajjar", False, print_fn=lambda *a: None)
    assert not rec_path.exists()


def test_authorize_flag_writes_deferred_followups(monkeypatch, tmp_path):
    import json
    rec_path = _authz_sandbox(monkeypatch, tmp_path)
    rec = authz.non_interactive("Akash Gajjar", True, print_fn=lambda *a: None)
    on_disk = json.loads(rec_path.read_text())
    assert rec["authorized"] is True and on_disk["authorized"] is True
    assert [k for k, _ in authz.MANUAL] == ["C8_explicit_authorization"]
    assert set(on_disk["conditions"]) == {"C8_explicit_authorization"}
    fu = on_disk["deferred_followups"]
    assert set(fu) == {"C3_results_reviewed", "C4_excel_rebuilt", "C5_date_marking_sources",
                       "C6_practitioner_contacts", "C7_last_dose_scope_split"}
    assert all(v["status"] == "DEFERRED — not completed" for v in fu.values())
    assert on_disk["evidence_hash"] == "test-hash"


def test_opt_in_diagnostic_decisions_do_not_block_the_pipeline():
    ids = {d["id"] for d in dec.blocking_pending()}
    assert "DEC-019" not in ids and "DEC-020" not in ids
    assert all(d.get("blocks") for d in dec.blocking_pending())
