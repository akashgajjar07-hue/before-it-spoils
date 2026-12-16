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

Nothing on the site or in the prototype uses v2 numbers. v2 lives only in `outputs/research_v2_diagnostic/` rows marked `variant=v2`.

Fill and waste here are pooled (total sold / total demand, total wasted / total supplied), the same as the published holdout tables. Earlier working figures for the bread curve (for example 83.8% / 11.9% at alpha 0.55) were means of per-run ratios, the calibration step's own measure; they differ by up to 1.2 pp but give the same contribution and the same peak.

## Open verification (not run, needs approval)

The cold-start defect matters most at low alphas, which is exactly where the profit peak sits. A targeted v2 run of the same P0 bread curve (`tools/bread_curve.py --variant v2`: 10 alphas x 3 stores x 30 calibration seeds, about 20 seconds on 4 cores) would show whether the peak and the +42% hold with opening stock. At the 95% end v2 already shows the same picture (P0 bread 95.6% fill, 25.0% waste).
