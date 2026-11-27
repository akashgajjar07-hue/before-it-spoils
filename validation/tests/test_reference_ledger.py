"""
Acceptance tests AT-01 … AT-09 for the frozen ledger equations and the R-CP order-rounding rule.
All quantities are HYPOTHETICAL teaching values.
"""
from __future__ import annotations

import importlib.util
import math
import random
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("reference_ledger", HERE.parent / "reference_ledger.py")
rl = importlib.util.module_from_spec(SPEC)
sys.modules["reference_ledger"] = rl
SPEC.loader.exec_module(rl)
Lot, Ledger, round_order = rl.Lot, rl.Ledger, rl.round_order
WORKBOOK = HERE.parent / "before_it_spoils_worked_examples_rev03.xlsx"


def at01_lots():
    return [Lot("A", 0, 1, 20, 4, 6.0), Lot("B", 1, 1, 30, 2, 6.0), Lot("C", 3, 1, 20, 6, 6.0)]


def run(lots, demand, rule, price=10.0, disposal=0.0):
    led = Ledger(lots, price=price, disposal_cost=disposal)
    for d in demand:
        led.step(d, rule)
    return led


# ---------------------------------------------------------------- AT-01 FEFO vs FIFO worked case
def test_at01_fifo():
    t = run(at01_lots(), [15] * 4, "FIFO").totals()
    assert (t["units"]["sold"], t["units"]["wasted"], t["units"]["lost"], t["units"]["closing"]) == (50, 20, 10, 0)
    assert (t["aed"]["revenue"], t["aed"]["cogs"], t["aed"]["write_off"], t["aed"]["contribution"]) == (500, 300, 120, 80)


def test_at01_fefo():
    led = run(at01_lots(), [15] * 4, "FEFO")
    t = led.totals()
    assert (t["units"]["sold"], t["units"]["wasted"], t["units"]["lost"], t["units"]["closing"]) == (60, 0, 0, 10)
    assert (t["aed"]["revenue"], t["aed"]["contribution"], t["aed"]["closing_at_cost"]) == (600, 240, 60)
    assert led.cost_identity_holds()


# ---------------------------------------------------------------- AT-02 negative control
def test_at02_receipts_in_expiry_order_make_fifo_equal_fefo():
    lots = lambda: [Lot("A", 0, 1, 20, 2, 6.0), Lot("B", 1, 1, 30, 4, 6.0), Lot("C", 3, 1, 20, 6, 6.0)]
    for demand in ([15] * 4, [5, 30, 10, 25], [0, 0, 40, 40]):
        a, b = run(lots(), demand, "FIFO").totals(), run(lots(), demand, "FEFO").totals()
        assert a == b


# ---------------------------------------------------------------- AT-03 tie-break
def test_at03_equal_expiry_never_double_allocates():
    # inserted in REVERSE key order so a stable sort cannot rescue a missing tie-break
    lots = [Lot("Z", 1, 1, 10, 3, 6.0), Lot("Y", 0, 2, 10, 3, 6.0), Lot("X", 0, 1, 10, 3, 6.0)]
    led = Ledger(lots, price=10)
    day = led.step(15, "FEFO")
    assert day["sold"] == 15
    assert led.lots["X"].flows["SOLD"] == 10 and led.lots["Y"].flows["SOLD"] == 5 and led.lots["Z"].flows["SOLD"] == 0
    assert sum(l.flows["SOLD"] for l in led.lots.values()) == 15


# ---------------------------------------------------------------- AT-04 randomised conservation + cost identity
@pytest.mark.parametrize("seed", range(200))
def test_at04_conservation_property(seed):
    rnd = random.Random(seed)
    lots = []
    for i in range(rnd.randint(2, 7)):
        rd = rnd.randint(0, 6)
        lots.append(Lot(f"L{i}", rd, rnd.randint(1, 3), rnd.randint(1, 40), rd + rnd.randint(0, 6),
                        rnd.choice([4.0, 5.5, 6.0]), passes_gate=rnd.random() > 0.15))
    led = Ledger(lots, price=10, disposal_cost=0.5, holding_rate_per_day=0.001)
    for _ in range(10):
        led.step(rnd.randint(0, 30), rnd.choice(["FEFO", "FIFO"]))
        for l in list(led.lots.values()):
            if l.sellable and rnd.random() < 0.1:
                led.move_to_hold(l.lot_id, rnd.randint(0, l.sellable))
            if l.hold and rnd.random() < 0.3:
                if l.last_sellable_day >= led.day and rnd.random() < 0.5:
                    led.release(l.lot_id, rnd.randint(0, l.hold), approved_by="QA-test")
                else:
                    led.reject(l.lot_id, rnd.randint(0, l.hold), approved_by="QA-test")
        if rnd.random() < 0.1 and any(l.received for l in led.lots.values()):
            led.adjust_plus(rnd.randint(1, 3))
        total_sellable = sum(l.sellable for l in led.lots.values())
        if rnd.random() < 0.1 and total_sellable:
            led.adjust_minus(rnd.randint(1, total_sellable))
        led.check_invariants()
        assert led.cost_identity_holds()
    t = led.totals()["units"]
    assert t["demand"] == t["sold"] + t["lost"]


# ---------------------------------------------------------------- AT-05 positive adjustment attribution
def test_at05_found_stock_goes_to_hold_with_earliest_expiry():
    led = Ledger([Lot("A", 0, 1, 10, 5, 6.0), Lot("B", 0, 2, 10, 2, 7.0)], price=10)
    led.step(0)
    lid = led.adjust_plus(4)
    syn = led.lots[lid]
    assert syn.last_sellable_day == 2 and syn.unit_cost == 7.0
    assert syn.hold == 4 and syn.sellable == 0
    sold = led.step(30)["sold"]
    assert sold == 20                                  # found units are not sellable until released
    with pytest.raises(ValueError):                    # day 2 has ended → cannot release
        led.step(0); led.release(lid, 4, approved_by="QA")
    assert led.cost_identity_holds()


# ---------------------------------------------------------------- AT-06 human approval boundaries
def test_at06_release_and_reject_require_named_approver():
    led = Ledger([Lot("A", 0, 1, 10, 5, 6.0, passes_gate=False)], price=10)
    assert led.lots["A"].hold == 10 and led.lots["A"].sellable == 0
    with pytest.raises(PermissionError):
        led.release("A", 5, approved_by="")
    with pytest.raises(PermissionError):
        led.reject("A", 5, approved_by="")
    led.release("A", 5, approved_by="QA lead")
    led.reject("A", 5, approved_by="QA lead")
    assert led.lots["A"].sellable == 5 and led.lots["A"].flows["REJ"] == 5
    led.check_invariants()


# ---------------------------------------------------------------- AT-07 withdrawn Rev-01 cost double count
@pytest.mark.parametrize("rule,expected_overstatement", [("FIFO", 120.0), ("FEFO", 0.0)])
def test_at07_withdrawn_cost_function_double_counts_waste(rule, expected_overstatement):
    t = run(at01_lots(), [15] * 4, rule).totals()
    old = rl.withdrawn_rev01_cost(t, 6.0, 0.0)
    correct_used = t["aed"]["cogs"] + t["aed"]["write_off"] + t["aed"]["disposal"]
    assert old - correct_used - t["aed"]["closing_at_cost"] == pytest.approx(expected_overstatement)
    assert expected_overstatement == t["units"]["wasted"] * 6.0


# ---------------------------------------------------------------- AT-08 R-CP order rounding rule
@pytest.mark.parametrize("q_raw,cp,moq,cap,gap,expected", [
    (25.0, 12, 0, math.inf, False, (36, "PACK_ROUND_UP")),            # P0 workbook case
    (45.24, 12, 0, math.inf, False, (48, "PACK_ROUND_UP")),           # P2a workbook case
    (5.0, 12, 24, math.inf, False, (24, "MOQ_ROUND_UP")),
    (10.24, 12, 0, 10.24, False, (12, "WITHIN_CAP_TOLERANCE")),       # P2b, life 2 days
    (10.24, 12, 24, 10.24, False, (0, "DEFERRED_BY_CAP")),            # MOQ conflicts with cap, cover OK
    (10.24, 12, 24, 10.24, True, (24, "CAP_OVERRIDE_FOR_AVAILABILITY")),
    (29.0, 12, 0, 29.0, False, (24, "ROUNDED_DOWN_BY_CAP")),
    (45.24, 12, 0, 50.24, False, (48, "WITHIN_CAP")),                 # P2b, life 3 days (cap not binding)
    (0.0, 12, 24, 5.0, True, (0, "NO_NEED")),
])
def test_at08_round_order_cases(q_raw, cp, moq, cap, gap, expected):
    assert round_order(q_raw, cp, moq, cap, gap) == expected


@pytest.mark.parametrize("seed", range(300))
def test_at08_round_order_properties(seed):
    rnd = random.Random(seed)
    cp = rnd.choice([1, 6, 12, 24])
    moq = rnd.choice([0, cp, 2 * cp, 30])
    cap = rnd.choice([math.inf, rnd.uniform(0, 100)])
    q_raw = rnd.uniform(0, 100) if math.isinf(cap) else rnd.uniform(0, cap)
    gap = rnd.random() < 0.5
    q, reason = round_order(q_raw, cp, moq, cap, gap)
    assert q == 0 or (q % cp == 0 and q >= moq)                       # always feasible
    if not math.isinf(cap) and reason != "CAP_OVERRIDE_FOR_AVAILABILITY":
        assert q <= cap + 0.5 * cp + 1e-9                              # cap respected within tolerance
    if math.isinf(cap) and q_raw > 0:
        assert q >= q_raw                                              # uncapped policies never under-order


# ---------------------------------------------------------------- AT-09 workbook cross-check (cached values)
def test_at09_workbook_matches_reference():
    openpyxl = pytest.importorskip("openpyxl")
    if not WORKBOOK.exists():
        pytest.skip("workbook not present next to the tests")
    wb = openpyxl.load_workbook(WORKBOOK, data_only=True)
    acc = wb["Accounting"]
    if acc["B5"].value is None:
        pytest.skip("workbook has no cached values — open and save it in Excel once, then re-run")
    fifo, fefo = run(at01_lots(), [15] * 4, "FIFO").totals(), run(at01_lots(), [15] * 4, "FEFO").totals()
    assert (acc["B5"].value, acc["B6"].value, acc["B7"].value, acc["B8"].value) == (50, 20, 0, 10)
    assert (acc["C5"].value, acc["C6"].value, acc["C7"].value, acc["C8"].value) == (60, 0, 10, 0)
    assert acc["B16"].value == fifo["aed"]["contribution"] and acc["C16"].value == fefo["aed"]["contribution"]
    od = wb["Order_Decision"]
    assert od["B15"].value == 155 and od["B16"].value == 130
    assert od["B18"].value == pytest.approx(20.2379, abs=1e-3)
    labels = {od.cell(r, 1).value: od.cell(r, 2).value for r in range(1, 60) if od.cell(r, 1).value}
    final = [v for k, v in labels.items() if isinstance(k, str) and k.startswith("P2b final order (R-CP)")]
    assert final and final[0] == round_order(od["B23"].value, od["B12"].value, labels.get("Minimum order quantity (units)", 0),
                                             od["B22"].value, bool(labels.get("Cover gap at arrival?")))[0]
