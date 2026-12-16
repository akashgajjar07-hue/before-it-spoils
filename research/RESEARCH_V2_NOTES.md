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
4. At the assumed bread prices (AED 5 price, 3 cost, 0.30 disposal), P0's contribution peaks at about 82-85% fill, 43% above its 95% setting (AED 16,270 vs 11,376 per 91-day quarter across the three stores, calibration seeds). The model does not charge for customers who find an empty shelf and shop elsewhere, so this is an upper bound on the gain.
