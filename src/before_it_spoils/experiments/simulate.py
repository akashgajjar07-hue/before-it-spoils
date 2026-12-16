"""One simulation run = one policy × one store-SKU × one seed × one scenario × one service setting alpha.

Information discipline: the planner sees only observed hourly sales, hourly availability, its own inventory (with
believed expiry), confirmed pipeline arrival days and its own forecasts. Latent demand is used only for metrics.
"""
from __future__ import annotations

import math
from statistics import NormalDist

import numpy as np

from .. import config as cfgmod
from .. import decisions as dec
from ..demand import m2v2
from ..demand.generator import DemandModel, resolve_k
from ..demand.profiles import hourly_profile
from ..finance import ledger
from ..inventory.engine import Inventory, Order
from ..policies import projection, rcp
from ..policies.forecast import dow_forecast
from .. import rng as rngmod

POLICIES = ("P0", "P1", "P2a", "P2b", "P3")
USES_ESTIMATES = {"P1", "P3"}
AGE_AWARE = {"P2a", "P2b", "P3"}
CAPPED = {"P2b", "P3"}
N_PATHS = 200
R_REVIEW = 1

STRESS = ("demand_up", "demand_down", "supplier_delay", "rsl_minus_1", "rsl_minus_2", "record_error", "moq_doubled",
          "capacity_limit", "picking_high", "transport_disruption", "shelf_life_misinformation")
SENSITIVITY = ("pick_0", "pick_0.6", "disp_poisson", "disp_10", "disp_3", "shift_2h", "profile_flat", "event_order")
SCENARIO_DECISIONS = {"record_error": ["DEC-002"], "event_order": ["DEC-008"], "capacity_limit": ["DEC-009"]}


def scenario_spec(name: str, warm: int) -> dict:
    """Frozen stress scenarios (experiment_frozen_v1.json) with DEC-010 day indexing (measurement day 1 = warm+1)."""
    s = {"name": name}
    m = lambda d: warm + d
    table = {
        "baseline": {},
        "demand_up": {"demand_step": {"from_day": m(30), "factor": 1.3}},
        "demand_down": {"demand_step": {"from_day": m(30), "factor": 0.7}},
        "supplier_delay": {"supplier_delay_days": set(range(m(40), m(46) + 1))},
        "rsl_minus_1": {"rsl_shift": -1}, "rsl_minus_2": {"rsl_shift": -2},
        "record_error": {"record_error_sd": 2.0},
        "moq_doubled": {"moq_factor": 2},
        "capacity_limit": {"capacity_factor": 1.5},
        "picking_high": {"pick_share": 0.6},
        "transport_disruption": {"transport_days": {m(50), m(51)}},
        "shelf_life_misinformation": {"believed_rsl_bias": 1},
        "pick_0": {"pick_share": 0.0}, "pick_0.6": {"pick_share": 0.6},
        "disp_poisson": {"dispersion": "poisson"}, "disp_10": {"dispersion": 10}, "disp_3": {"dispersion": 3},
        "shift_2h": {"shift_hours": 2}, "profile_flat": {"profile": "flat"}, "event_order": {"pull_at_start": True},
    }
    if name not in table:
        raise ValueError(f"unknown scenario {name}")
    s.update(table[name])
    return s


def build_context(mode: str, profiles: dict, cfg=None) -> dict:
    """Resolve frozen parameters and decision options once. mode: research | synthetic | exploratory."""
    cfg = cfg or cfgmod.load()
    exp = cfgmod.experiment(cfg)
    com = cfgmod.common(cfg)
    opts = {d: dec.option(d, mode) for d in ("DEC-001", "DEC-003", "DEC-004", "DEC-011", "DEC-012", "DEC-013", "DEC-014", "DEC-017")}
    return {
        "mode": mode, "skus": cfgmod.skus(cfg), "stores": cfgmod.stores(cfg),
        "warm": int(exp["horizon_days"]["warm_up"]), "measure": int(exp["horizon_days"]["measurement"]),
        "disposal": float(com["costs"]["disposal_aed_per_unit"]), "h_rate": float(com["costs"]["holding_rate_per_day_of_cost"]),
        "pick_primary": float(com["issuing"]["customer_pick_primary"]), "tau": float(com["order_rounding"]["tau_case_packs"]),
        "cover_floor": float(com["order_rounding"]["cover_floor_mean_days"]),
        "profiles": profiles, "opts": opts, "hashes": cfg["hashes"],
    }


def _inv_cdf(dist, u):
    acc = 0.0
    for d, p in dist:
        acc += p
        if u < acc - 1e-15:
            return d
    return dist[-1][0]


def run(policy: str, alpha: float, store: str, sku: str, seed: int, scenario: str, ctx: dict, trace: bool = False,
        decision_opts: dict | None = None) -> dict:
    if policy not in POLICIES:
        raise ValueError(policy)
    sp = ctx["skus"][sku]
    scale = ctx["stores"][store]
    warm, meas = ctx["warm"], ctx["measure"]
    T = warm + meas
    sc = scenario_spec(scenario, warm)
    opt1 = ctx["opts"]["DEC-001"]
    opt4 = ctx["opts"]["DEC-004"]
    opt11 = ctx["opts"]["DEC-011"]
    opt14 = ctx["opts"]["DEC-014"]
    decision_opts = decision_opts or {}
    include_adj = decision_opts.get("DEC-002", {}).get("contribution_includes_adjustments", True)
    exempt_same_day = decision_opts.get("DEC-008", {}).get("exempt_same_day_receipts", True)

    # ---- demand model (simulator truth)
    mean = sp.mean_daily_units * scale
    dispersion = sc.get("dispersion", "cv_implied" if opt4["primary_dispersion"] == "cv_implied" else 10)
    k = resolve_k(mean, sp.cv, dispersion)
    use_flat = sc.get("profile") == "flat" or opt11["profile_source"] == "flat"
    if scenario == "profile_flat" and opt11["profile_source"] == "flat":
        use_flat = False                                             # sensitivity = the non-primary profile
    prof = ctx["profiles"]["flat"] if use_flat else ctx["profiles"]["pooled"]
    dm = DemandModel(mean, k, prof["dow"], prof["hourly"], shift_hours=sc.get("shift_hours", 0), step=sc.get("demand_step"))
    planner_prior_profile = np.asarray(prof["hourly"], dtype=float)
    operating = planner_prior_profile > 0

    streams = rngmod.external_streams(seed, store, sku)
    pick_share = sc.get("pick_share", ctx["pick_primary"])
    moq = sp.moq * sc.get("moq_factor", 1)
    rsl_dist = tuple((max(1, d + sc.get("rsl_shift", 0)), p) for d, p in sp.rsl_dist)
    bias = sc.get("believed_rsl_bias", 0)
    capacity = None
    if "capacity_factor" in sc:
        capacity = sc["capacity_factor"] * mean * sp.mean_rsl
    L_plan = sp.median_lead if opt1["planning_lead_time"] == "median" else int(round(sp.mean_lead))
    rsl_plan = sp.median_of(rsl_dist) if opt1["planned_incoming_rsl"] == "median" else int(sp.mean_rsl)
    rsl_plan_believed = rsl_plan + bias
    z = NormalDist().inv_cdf(alpha)
    cu = sp.price - sp.cost
    co = sp.cost + ctx["disposal"]
    tau_cr = cu / (cu + co)
    z_cr = NormalDist().inv_cdf(tau_cr)

    inv = Inventory(store, sku, sp.cost, rule="FEFO", pull_at_start=sc.get("pull_at_start", False),
                    exempt_same_day=exempt_same_day)
    # DEC-019 (research v2, opt-in): open day 1 with one review-plus-lead cycle of fresh stock instead of an empty
    # store. v1 (no DEC-019 option) is unchanged. Without it, day 1 is a forced stockout; a policy whose order is
    # capped by a censored-sales forecast (P2b) can then keep that weekday at zero forever (absorbing zero).
    if (decision_opts.get("DEC-019") or {}).get("opening_stock") == "one_cycle":
        q_open = math.ceil(mean * (R_REVIEW + L_plan) / sp.case_pack) * sp.case_pack
        inv.add_opening_lot(q_open, last_sellable_day=max(1, rsl_plan), receipt_day=0)

    # ---- per-day records
    weekdays = np.array([(t - 1) % 7 for t in range(1, T + 1)])
    obs = np.zeros(T + 1); est = np.zeros(T + 1); latent = np.zeros(T + 1); fully = np.zeros(T + 1, dtype=bool)
    hourly_sales_hist = np.zeros((T + 1, 24)); avail_hist = np.zeros((T + 1, 24), dtype=bool)
    lost = np.zeros(T + 1); stockout_hours = np.zeros(T + 1); est_method = [""] * (T + 1)
    forecast_next = {}                                 # day -> (mu, sigma) made at end of previous day
    revenue = holding = 0.0
    ordered_units_window = 0
    counters = {k_: 0 for k_ in rcp.REASONS}
    excess = {"tolerance_units": 0.0, "override_units": 0.0, "pack_moq_units": 0.0, "capacity_truncations": 0,
              "effective_limit_violations": 0}
    shifted_days = 0
    life_at_sale_num = 0
    sold_window = 0
    snap_start = None
    tr_days, tr_decisions = [], []

    for t in range(1, T + 1):
        in_window = t > warm
        # ---- external draws: fixed count per day (common random numbers)
        total, hourly, shifted = dm.draw(t, streams["daily_demand"], streams["intraday"])
        fresh = streams["picking"].binomial(hourly, pick_share) if pick_share > 0 else \
            (streams["picking"].binomial(hourly, 0.0))
        u_lead = streams["lead_time"].random()
        u_rsl = streams["rsl"].random()
        err = streams["inv_error"].normal()
        shifted_days += int(shifted and in_window)

        # ---- 1 receipt (transport disruption moves due receipts to the next day)
        if t in sc.get("transport_days", set()):
            for o in inv.pipeline:
                if o.arrival_day == t:
                    o.arrival_day = t + 1
                    while o.arrival_day in sc["transport_days"]:
                        o.arrival_day += 1
        inv.receive(t)
        # ---- 2 start-of-day pull (robustness variant)
        inv.start_of_day(t)
        sold_before = sum(l.flows["SOLD"] for l in inv.lots.values())
        life_before = sum(l.sold_life_days for l in inv.lots.values())
        # ---- 3 hourly issue
        day_lost = 0
        for h in range(24):
            if hourly[h] == 0:
                avail_hist[t, h] = any(l.sellable > 0 and l.last_sellable_day >= t for l in inv.lots.values())
                continue
            r = inv.issue(t, h, int(hourly[h]), int(fresh[h]))
            avail_hist[t, h] = r["available_at_start"]
            hourly_sales_hist[t, h] = r["sold"]
            day_lost += r["lost"]
        sold_today = sum(l.flows["SOLD"] for l in inv.lots.values()) - sold_before
        # ---- 4 expiry
        inv.expire(t)
        # ---- 5 count errors (record_error scenario only)
        if "record_error_sd" in sc:
            e = int(round(err * sc["record_error_sd"]))
            if e > 0:
                inv.adjust_plus(e, t)
            elif e < 0:
                inv.adjust_minus(-e, t)
        inv.check(t + 1)
        # ---- 6 metrics
        obs[t] = sold_today
        latent[t] = total
        lost[t] = day_lost
        stockout_hours[t] = int((~avail_hist[t] & operating).sum())
        fully[t] = bool((avail_hist[t] | ~operating).all())
        if in_window:
            revenue += sold_today * sp.price
            holding += ctx["h_rate"] * inv.value_at_cost()
            sold_window += sold_today
            life_at_sale_num += sum(l.sold_life_days for l in inv.lots.values()) - life_before
        # ---- 7 planner's M2-v2 estimate for day t (observable information only)
        hist_idx = np.arange(1, t)
        prof_p, _ = hourly_profile(np.vstack([hourly_sales_hist[1:t + 1]]) if t >= 1 else np.zeros((1, 24)),
                                   fully[1:t + 1], prior=planner_prior_profile,
                                   prior_weight_days=float(opt14.get("prior_weight_days", 20)))
        fb = m2v2.dow_fallback(obs[hist_idx], weekdays[hist_idx - 1], fully[hist_idx], weekdays[t - 1]) if t > 1 else mean
        e2 = m2v2.estimate_day(float(obs[t]), avail_hist[t], prof_p, fb)
        est[t] = e2["estimate"]
        est_method[t] = e2["method"]

        if t == warm:
            snap_start = ledger.snapshot(inv)
        if t == T:
            break

        # ---- 8 decision at end of day t
        series = est if policy in USES_ESTIMATES else obs
        prot = R_REVIEW + sp.mean_lead - (1 if ctx["opts"]["DEC-017"]["protection_days"] == "R_plus_EL_minus_1" else 0)
        n_prot = int(math.ceil(prot))
        target_days = list(range(t + 1, t + 1 + max(n_prot, L_plan + rsl_plan + 1)))
        means, sigma, used_prior = dow_forecast(series[1:t + 1], weekdays[:t], t, [weekdays[d - 1] if d <= T else (d - 1) % 7 for d in target_days],
                                                prior_mean=mean, prior_cv=sp.cv,
                                                min_history=int(ctx["opts"]["DEC-012"].get("min_history_days", 7)))
        means_by_day = {d: float(m_) for d, m_ in zip(target_days, means)}
        forecast_next[t + 1] = (means_by_day[t + 1], sigma)
        mu_d = float(np.mean([means_by_day[d] for d in range(t + 1, t + 1 + n_prot)]))
        sigma_rl = math.sqrt(prot * sigma ** 2 + mu_d ** 2 * sp.var_lead)
        S = math.ceil(mu_d * prot + z * sigma_rl)
        on_hand = sum(l.sellable for l in inv.lots.values() if l.last_sellable_day > t)
        pipe_qty = sum(o.qty for o in inv.pipeline)
        IP = on_hand + pipe_qty
        q_std = max(0.0, S - IP)
        a = t + L_plan
        new_last = a + rsl_plan_believed - 1
        need_proj = policy in AGE_AWARE or trace or capacity is not None
        proj = None
        if need_proj:
            if opt1["outdating_horizon"] == "before_arrival":
                od_days = list(range(t + 1, a))
            else:
                od_days = list(range(t + 1, t + L_plan + R_REVIEW))
            lots_view = [(l.believed_last_sellable_day if l.believed_last_sellable_day is not None else l.last_sellable_day,
                          l.sellable) for l in inv.lots.values() if l.sellable > 0 and l.last_sellable_day > t]
            pipe_view = [(o.arrival_day, o.qty, o.arrival_day + rsl_plan_believed - 1) for o in inv.pipeline]
            for d in range(t + 1, new_last + 1):
                means_by_day.setdefault(d, float(np.mean(means)))
            proj = projection.project(t, lots_view, pipe_view, means_by_day, sigma,
                                      rngmod.projection_stream(seed, store, sku, policy, t), N_PATHS,
                                      od_days, a, new_last)
        w_hat = proj["expected_outdating"] if proj else 0.0
        q_age = max(0.0, S - IP + w_hat)
        cap = proj["cap"] if proj else math.inf
        cover_gap = (proj["stock_at_arrival"] < ctx["cover_floor"] * means_by_day.get(a, mu_d)) if proj else False
        std_prop = rcp.round_order(q_std, sp.case_pack, moq)
        age_prop = rcp.round_order(q_age, sp.case_pack, moq)
        if policy in CAPPED:
            q_raw = min(q_age, cap)
            q, reason = rcp.round_order(q_raw, sp.case_pack, moq, cap, cover_gap, ctx["tau"])
        elif policy in AGE_AWARE:
            q_raw = q_age
            q, reason = age_prop
            cap = math.inf
        else:
            q_raw = q_std
            q, reason = std_prop
            cap = math.inf
        cls = rcp.classify(q, q_raw, cap, reason, sp.case_pack, ctx["tau"])
        cap_trunc = False
        if capacity is not None and q > 0:
            limit = capacity - (proj["stock_at_arrival"] if proj else on_hand) - inv.total_hold()
            q_c = rcp.largest_feasible_at_most(limit, sp.case_pack, moq)
            if q_c < q:
                q, cap_trunc = q_c, True
        if not math.isinf(cap) and reason != "CAP_OVERRIDE_FOR_AVAILABILITY" and not cap_trunc:
            if q > cap + ctx["tau"] * sp.case_pack + 1e-9:
                excess["effective_limit_violations"] += 1
        L_draw = _inv_cdf(sp.lead_dist, u_lead)
        if t in sc.get("supplier_delay_days", set()):
            L_draw += 1
        r_draw = _inv_cdf(rsl_dist, u_rsl)
        if q > 0:
            inv.place_order(Order(f"O{t:04d}", t, int(q), t + L_draw, r_draw, r_draw + bias, reason,
                                  excess_over_cap=cls["tolerance_excess"] + cls["override_excess"], capacity_truncated=cap_trunc))
        if in_window:
            counters[reason] += 1
            excess["tolerance_units"] += cls["tolerance_excess"]
            excess["override_units"] += cls["override_excess"]
            excess["pack_moq_units"] += cls["pack_moq_excess"]
            excess["capacity_truncations"] += int(cap_trunc)
            ordered_units_window += int(q)
        if trace and t >= warm - 6:
            ages = {}
            for l in inv.lots.values():
                if l.sellable > 0 and l.last_sellable_day > t:
                    rl = l.last_sellable_day - t
                    ages[rl] = ages.get(rl, 0) + l.sellable
            tr_decisions.append({
                "day": t, "store": store, "sku": sku, "policy": policy, "on_hand": on_hand,
                "age_distribution": {str(k_): v for k_, v in sorted(ages.items())},
                "pipeline": [{"arrival_day": o.arrival_day, "qty": o.qty} for o in inv.pipeline if o.placed_day != t],
                "forecast_mean_next_day": means_by_day[t + 1], "forecast_sigma": sigma, "used_prior": used_prior,
                "order_up_to": S, "inventory_position": IP, "expected_outdating": w_hat,
                "planned_arrival_day": a, "planned_incoming_rsl": rsl_plan_believed,
                "freshness_cap": None if not proj else proj["cap"], "stock_at_arrival": None if not proj else proj["stock_at_arrival"],
                "cover_gap": bool(cover_gap), "case_pack": sp.case_pack, "moq": moq,
                "standard_proposal": std_prop[0], "standard_reason": std_prop[1],
                "age_adjusted_proposal": age_prop[0], "age_adjusted_reason": age_prop[1],
                "q_raw": q_raw, "final_qty": int(q), "reason": reason, "capacity_truncated": cap_trunc,
                "tolerance_excess": cls["tolerance_excess"], "override_excess": cls["override_excess"],
                "requires_human_review": reason in ("CAP_OVERRIDE_FOR_AVAILABILITY", "DEFERRED_BY_CAP") or cap_trunc})
        if trace and t >= warm - 6:
            tr_days.append(_trace_day(inv, t, total, hourly, hourly_sales_hist[t], avail_hist[t], obs[t], est[t],
                                      est_method[t], day_lost))

    snap_end = ledger.snapshot(inv)
    acc = ledger.window(snap_start, snap_end, revenue, holding, ctx["disposal"], ordered_units_window,
                        include_adjustments=include_adj, lost_units=int(lost[warm + 1:].sum()), price=sp.price,
                        unit_cost=sp.cost)
    if not acc["identity"]["holds"]:
        raise RuntimeError(f"cost identity broken for {policy} {store} {sku} seed {seed}: {acc['identity']}")
    W = slice(warm + 1, T + 1)
    days = meas
    dem = float(latent[W].sum())
    sold = float(obs[W].sum())
    fc = [(forecast_next[d][0], forecast_next[d][1], latent[d]) for d in range(warm + 1, T + 1) if d in forecast_next]
    f_mu = np.array([x[0] for x in fc]); f_sd = np.array([x[1] for x in fc]); f_y = np.array([x[2] for x in fc])
    q_cr = f_mu + z_cr * f_sd
    pin = np.where(f_y >= q_cr, tau_cr * (f_y - q_cr), (1 - tau_cr) * (q_cr - f_y))
    du = acc["units"]
    opening_units = acc["opening_units"]["sellable"]
    wasted = du["W"] + du["WH"]
    avg_inv_cost = None
    out = {
        "key": {"policy": policy, "alpha": alpha, "store": store, "sku": sku, "seed": seed, "scenario": scenario},
        "units": {"demand": dem, "sold": sold, "lost": float(lost[W].sum()), "wasted_expiry": du["W"],
                  "wasted_in_hold": du["WH"], "rejected": du["REJ"], "received": du["R_pass"] + du["R_fail"],
                  "ordered": ordered_units_window, "opening_sellable": opening_units,
                  "opening_hold": acc["opening_units"]["hold"], "closing_sellable": acc["closing_units"]["sellable"],
                  "closing_hold": acc["closing_units"]["hold"], "adjust_plus": du["A_plus"], "adjust_minus": du["A_minus"]},
        "ratios": {
            "unit_fill_rate": _r(sold, dem),
            "cycle_service_level": _r(int((lost[W] == 0).sum()), days),
            "stockout_frequency": _r(int((stockout_hours[W] > 0).sum()), days),
            "stockout_hours_per_day": _r(float(stockout_hours[W].sum()), days),
            "waste_rate": _r(wasted, opening_units + du["R_pass"] + du["R_fail"]),
            "remaining_life_at_sale": _r(life_at_sale_num, sold_window),
            "forecast_bias": _r(float((f_mu - f_y).sum()), float(f_y.sum())),
            "forecast_wape": _r(float(np.abs(f_mu - f_y).sum()), float(f_y.sum())),
            "forecast_pinball_cr": _r(float(pin.sum()), len(pin)),
            "reconstruction_bias": _r(float((est[W] - latent[W]).sum()), dem),
            "reconstruction_wape": _r(float(np.abs(est[W] - latent[W]).sum()), dem),
            "observed_sales_bias": _r(float((obs[W] - latent[W]).sum()), dem),
            "inventory_turnover": None,
        },
        "money": {k_: acc[k_] for k_ in ("revenue", "cogs", "write_off", "write_off_expiry", "write_off_expired_in_hold",
                                          "reject_at_cost", "disposal", "holding", "contribution",
                                          "terminal_inventory_cost", "adjust_plus_at_cost", "adjust_minus_at_cost",
                                          "memo_lost_sales_margin", "receipts_cost")},
        "procurement": acc["procurement"],
        "identity": acc["identity"],
        "rcp_reasons": counters, "rcp_excess": excess,
        "shifted_days": shifted_days,
        "m2_methods": {m_: est_method[warm + 1:].count(m_) for m_ in set(est_method[warm + 1:])},
    }
    out["money"]["waste_value_at_cost"] = acc["write_off"]
    if holding and ctx["h_rate"]:
        avg_inv_cost = holding / ctx["h_rate"] / days
        out["money"]["average_inventory_cost"] = avg_inv_cost
        out["ratios"]["inventory_turnover"] = _r(acc["cogs"], avg_inv_cost)
    if trace:
        out["trace"] = {"days": tr_days, "decisions": tr_decisions, "lots": _trace_lots(inv, warm - 6)}
    return out


def _r(num, den):
    num = float(num); den = float(den)
    return {"numerator": num, "denominator": den, "value": (num / den) if den else None}


def _trace_day(inv, t, total, hourly, sales, avail, obs, est, method, lost):
    return {"day": t, "latent_demand": int(total), "hourly_demand": [int(x) for x in hourly],
            "hourly_sold": [int(x) for x in sales], "hourly_available": [bool(x) for x in avail],
            "observed_sales": int(obs), "m2_estimate": float(est), "m2_method": method, "lost": int(lost),
            "lots": [{"lot_id": l.lot_id, "sellable": l.sellable, "hold": l.hold, "remaining_life": l.last_sellable_day - t}
                     for l in inv.lots.values() if (l.sellable + l.hold) > 0 or any(h[0] == t for h in l.history)]}


def _trace_lots(inv, from_day):
    out = []
    for l in inv.lots.values():
        if l.last_sellable_day < from_day:
            continue
        out.append({"lot_id": l.lot_id, "receipt_day": l.receipt_day, "receipt_seq": l.receipt_seq,
                    "qty_received": l.qty_received, "last_sellable_day": l.last_sellable_day,
                    "unit_cost": l.unit_cost, "expiry_verified": l.expiry_verified, "synthetic": l.synthetic,
                    "flows": dict(l.flows), "events": [list(h) for h in l.history if h[0] >= from_day]})
    return out
