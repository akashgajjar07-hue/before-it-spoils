# Research v2 notes (16 Dec 2026)

v1 (the published Nov 27 run) is unchanged and still reproduces exactly: every holdout cell at the 95% target re-ran with a 0.000 difference in fill rate. Nothing in `outputs/research/` was edited. v2 work is exploratory until a full v2 run is authorised.

## What was checked

| Question | Answer | Type |
|---|---|---|
| Why is P2a identical to P0? | By design. DEC-001 option A counts expected outdating only on days strictly before arrival, which is zero whenever the planning lead time is 1 day (5 of 6 SKUs; yoghurt's 1-day window never outdates). Recorded in DEC-001 as an accepted consequence. Not a code bug. | Design |
| Would DEC-001 option B fix it? | Hardly. With outdating counted over the protection period, P2a moves waste by under 0.1 pp on any SKU at matched fill. The age-adjustment mechanism exists but is tiny when stock is reordered daily with 1-2 day lead times. | Diagnostic |
| Why are H2 and H6 "service not matched"? | P2b and P3 cannot reach 90-98% fill on one-day bread: their freshness cap limits each order to the expected sales of the arrival day. For the other five SKUs the cap never binds, so P2b = P0 and P3 = P1 exactly. The network gap is entirely bread. The INCONCLUSIVE verdicts are correct and stay. | Design |
| Is anything actually broken? | Yes: a cold-start artefact (it also explains the jump in P0's bread curve at alpha 0.50, where there is no safety stock). Every run starts with an empty store, so day 1 is a forced stockout. For P2b on bread, that zero enters its sales-based forecast, the freshness cap becomes zero, and that weekday is never ordered again (12 zero-order days per run, every run). The 42-day warm-up cannot wash it out. | Defect |
| Why is the second Planning Studio case empty? | It looks for a day where age awareness raised an order. Under DEC-001 A that never happens, so no case exists. The site now says so instead of showing a blank. | Site |

## Change made (opt-in, versioned)

- `DEC-019` (PROPOSED, not accepted): option B opens day 1 with one review-plus-lead cycle of stock for every policy. Research mode ignores it until accepted, so `./bis run-all` reproduces v1. Code: `experiments/simulate.py`, `experiments/stages.py`.
- `tools/v2_diagnostic.py`: re-runs the frozen v1 alphas on the 100 holdout seeds as v1, v2 and P2a-with-DEC-001-B. Output: `outputs/research_v2_diagnostic/summary.json`.

## Diagnostic result (100 holdout seeds, frozen v1 alphas)

- P2b bread: zero-order days 12 → 0; fill 59.4% → 68.9%; waste 4.0% → 4.1%. Still far below the 95% target, so H2 stays INCONCLUSIVE.
- All other cells move by at most 0.5 pp of fill (opening stock slightly lifts P0 milk and bread), so v2 would need re-calibrated alphas before any matched comparison.
- No hypothesis verdict would change. A full v2 rerun (about 15 CPU-hours) is therefore not needed for the headline; it would only tidy the P2b bread numbers.

## Strongest defensible finding (SIMULATED, assumed prices)

1. For five of six products a well-calibrated standard policy already keeps waste at 0-1.8% at 95% fill; age-aware ordering changes almost nothing.
2. Waste is a one-product problem: one-day bread throws away about 1 in 4 units supplied at 95% fill.
3. Every policy that cut bread waste did it by selling less bread, on the same trade-off curve as simply lowering the standard policy's target (calibration seeds: P3 at 85.5% fill wastes 13.0%; P0 tuned to the same fill wastes 13.3% and earns within 1% of P3). The lever is the service target, not a smarter algorithm.
4. At the assumed bread prices (AED 5 price, 3 cost, 0.30 disposal), P0's bread contribution peaks at about 83% fill, 42% above its 95% setting (AED 16,143 vs 11,376 per 91-day window across the three stores, mean of 30 calibration seeds; `tools/bread_curve.py`, output `outputs/research_v2_diagnostic/bread_curve_v1.json`). The model does not charge for customers who find an empty shelf and shop elsewhere, so this is an upper bound on the gain.

## Which version produced which number

| Finding | Model version | Seeds | Source |
|---|---|---|---|
| Waste by product at 95% (bread 24.4%, others 0-1.7%) | v1, published (empty store on day 1) | holdout 1001-1100 | `outputs/research/` (unchanged), reproduced in `research_v2_diagnostic/summary.json` rows `variant=v1` |
| Bread curve and profit peak (+42% at ~83% fill) | v1 | calibration 1-30 | `bread_curve_v1.json` |
| P3 85.8% fill / 13.1% waste, P2b 59.4% / 4.0% | v1 | holdout | `summary.json`, `variant=v1` |
| P2b bread 68.9% fill after fix; P0 bread 95.6% / 25.0% | v2 (DEC-019 B, PROPOSED, exploratory) | holdout | `summary.json`, `variant=v2` |
| Bread curve with opening stock: contribution highest at the lowest target tried (alpha 0.50, 79.1% fill, AED 16,581), +52% vs alpha 0.85 (95.1%, AED 10,910); within 4% of that from 79% to 87% fill | v2 (DEC-019 B, PROPOSED, exploratory) | calibration 1-30 | `bread_curve_v2.json` |

Nothing on the site or in the prototype uses v2 numbers. v2 lives only in `outputs/research_v2_diagnostic/` rows marked `variant=v2`.

Fill and waste here are pooled (total sold / total demand, total wasted / total supplied), the same as the published holdout tables. Earlier working figures for the bread curve (for example 83.8% / 11.9% at alpha 0.55) were means of per-run ratios, the calibration step's own measure; they differ by up to 1.2 pp but give the same contribution and the same peak.

## Targeted verification (run 16 Dec, about 20 seconds, approved)

`tools/bread_curve.py --variant v2` re-ran the P0 bread curve with opening stock. The direction holds: profit at 95% is far below profit in the low-to-mid 80s in both versions (+42% in v1, about +50% in v2). The exact peak does not: in v2 the contribution is highest at the lowest alpha on the policy grid (0.50, no safety stock, 79.1% fill) and the curve is nearly flat from about 79% to 87% fill. So the defensible claim is "cutting bread's target from 95% into the low-to-mid 80s raises profit by roughly 40-50%, before any cost of lost customers", not "the optimum is 83%". The v1 numbers and the prototype's v1 figures are unchanged.

## Reconciliation of bread figures (added 16 Dec, final refinement)

The text above is kept as written on 16 December. Two of its bread statements have since been superseded, and the authoritative list of every bread figure is now `recon` in `site_fresh/data/fresh.json` (built by `tools/build_fresh_data.py`, shown on the evidence page under "Every bread figure, reconciled", and pinned by `tests/test_site_figures.py`).

- **"Peaks at about 83% fill, +42%" (point 4, version table).** That was the best point on the coarse grid (alpha 0.55, 82.6% met) against one shared alpha 0.85. On the fine grid the best tested v1 point is the lowest reliable setting, alpha 0.505: 81.3% met, AED 16,270. Against each store's own 95% alpha (S1 0.85, S2 0.78, S3 0.89) on the same 30 calibration runs (95.1%, AED 11,141) the gain is **+46.0%**. It is a boundary result: profit is still rising where the grid stops, so no optimum is claimed.
- **"Roughly 40-50% ... in both versions" and "+42% in v1".** Every v1 point from 81.3% to 86.7% met earns at least +39.2% over the 95% reference, so "over 40% across 79-87%" does not hold for v1 on a like-for-like basis. v2 (diagnostic only): +52.0% at 79.1% met; at least +46.8% from 79% to 87%.
- **Retired figures:** +48% and +56% (mixed the 30-run sweep with a 100-run held-out result), +58% (same runs but an unrepresentative reference, alpha 0.875 at 95.4%), 84% (mean of per-run ratios rather than pooled totals), 82% (grid that left out alpha 0.505).
- **Held-out check (separate experiment, never mixed with the sweep):** aiming for 90% instead of 95% earned +33.8% (AED 14,716 at 90.0% met vs AED 10,997 at 95.1%).

No simulation was rerun for this reconciliation; every figure comes from outputs that already existed.

## December diagnostics (16 Dec, final transformation; all SIMULATED, read-only, frozen v1 outputs untouched)

Scripts in `tools/`, outputs in `outputs/research_v2_diagnostic/`. None of them changes the model code; each wraps
functions locally for the duration of the script.

### Why the 0.50 setting collapses (`trace_alpha_050.py`, `pack_lock_check.py`) - CONFIRMED
1. v1 opens every store with no stock, so day 1 sells nothing. Day 1's weekday therefore has a recorded sale of 0.
2. The forecast is the day-of-week mean of recorded (censored) sales. From day 8 the first data-based forecast for
   that weekday is 0 in all 90 runs (30 seeds x 3 stores).
3. At alpha = 0.50, z = 0, so the order-up-to level is ceil(0) = 0 and no order is placed. The weekday sells 0 again,
   and the forecast stays 0 for the whole run (13 zero-order days per run in the measurement window).
4. At alpha = 0.505, z > 0 gives a level of 1, which rounds up to one case of 10. The weekday escapes.
5. A second, smaller effect: with z <= 0 the order often equals the censored forecast exactly, there is no rounding
   headroom, and the store sells out (pack-lock decisions 25.3% at 0.50 vs 7.9% at 0.505 in v1; 24.7% vs 7.3% in v2).
   This is why v2, which has opening stock, still jumps from 79.1% to 84.1% demand met between 0.50 and 0.505.

Demand met for bread at 0.500 vs 0.505 (calibration seeds, v1): 68.1% vs 81.3%.

### Path dependence (`path_dependence.py`) - CONFIRMED
Day-1 weekday demand met at alpha 0.505, v1: week 1 0%, week 7 45.3%, week 19 75.2% (other weekdays 84.3%).
v2 (DEC-019 option B): 100%, 85.2%, 81.3%. The lag outlasts the 42-day warm-up at low settings and fades at higher
ones (alpha 0.875: v1 and v2 both 92.9% by week 19). v2 reproduces exactly (`bread_curve_v2.json` = DEC-020 arm C).

### DEC-020 bounded bread test below 0.50 (`dec020_bread_low_alpha.py`, plan frozen in DEC-020.json before running)
184 CPU-seconds, inside the 5-minute budget. Arm A reproduces the published v1 curve exactly.
Result: **no interior profit maximum established** in any P0 arm. With the zero-forecast defect removed (guard or v2
opening stock), profit is roughly flat from about 0.35-0.40 to 0.505 (about 75-84% demand met); differences between
neighbouring settings are inside their paired 95% intervals. P1 profit keeps rising toward the lowest setting tested
(boundary) and stays below P0's plateau. The earlier conclusion "no stable optimum" stands.
Flaw in the frozen confirmation rule, reported not fixed: for arm A the best point (0.505) counted as "interior"
only because its left neighbour is the defective 0.50 setting, so the rule triggered a holdout "confirmation" that
compared 0.505 with itself (difference 0). That holdout run carries no information and is not used.

### Where the hypothesis effects come from (`hypothesis_by_product.py`)
H2 waste difference (P2b - P0) -4.91 pp pooled, 0.00 pp without bread: it is a bread-only effect, bought with bread
availability falling to 59.4%. H6 profit difference (P3 - P2b) is 102% bread; the other five products net to about -5,190 AED over
100 runs (milk +2,957; salad -265, strawberries -3,266, tomatoes -2,840, yoghurt -1,772), each small beside bread's +226,324. H4 is an increase in waste of +0.048 pp (+0.017 pp without bread), statistically detectable, below the
1.0 pp practical threshold in config/experiment_frozen_v1.json.
