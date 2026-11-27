# Before It Spoils — Decision Gap findings

## Does richer inventory state (remaining life) improve decisions?
- Method: P2b vs P0 at matched achieved fill, holdout seeds, paired bootstrap
- Actual result: INCONCLUSIVE — service not matched within tolerance
- Uncertainty: bootstrap CI over seeds; Holm across H2/H4/H6
- Limitations: fictional network; assumed parameters; DC as controlled source
- Hypothesis: H2
- Transferability: Any expiring stock (pharma, blood, fresh food) — state representation question transfers; magnitudes do not
- Provenance: SIMULATED

## Does demand reconstruction improve commercial outcomes?
- Method: P1 vs P0 waste at matched fill; secondary under 2 h profile shift
- Actual result: DETECTABLE DIFFERENCE (positive) BELOW PRACTICAL THRESHOLD
- Uncertainty: two-sided
- Limitations: planner profile prior from the same source as simulator truth (misspecification tested only via 2 h shift)
- Hypothesis: H4
- Transferability: Censored-demand settings with timestamped availability
- Provenance: SIMULATED

## Does forecast accuracy align with replenishment performance?
- Method: Spearman rank correlation of day-ahead WAPE vs contribution
- Actual result: rankings differ (rho < 1)
- Uncertainty: descriptive; no test
- Limitations: cross-SKU contribution scales differ
- Hypothesis: H5
- Transferability: General forecasting-to-decision gap
- Provenance: SIMULATED

## Does lower waste sacrifice availability?
- Method: Calibration-grid frontier (observed points) and stress table
- Actual result: see frontier.non_dominated and failures
- Uncertainty: observed simulation points only; interpolation flagged EXPLORATORY
- Limitations: assumed costs
- Hypothesis: H2/H7
- Transferability: Service–waste trade-offs in perishables
- Provenance: SIMULATED

## Do operational constraints dominate algorithmic sophistication?
- Method: R-CP reason counts, tolerance/override excess, MOQ doubling stress
- Actual result: see stress rows moq_doubled and rcp counters
- Uncertainty: attribution of waste to MOQ/case packs is a convention, not established causality
- Limitations: supplier constraints assumed
- Hypothesis: —
- Transferability: Any planning system with pack/MOQ constraints
- Provenance: SIMULATED

## Does missing data limit decision quality?
- Method: Artificial censoring on FreshRetailNet train days (M0/M1/M2)
- Actual result: {"random": {"numerator": -83.0261343001049, "denominator": 1312.81, "value": -0.06324306967505192}, "demand_dependent": {"numerator": -119.54606139725827, "denominator": 726.1200000000001, "value": -0.16463678372343174}}
- Uncertainty: dimensionless relative errors
- Limitations: Chinese online grocery; normalised sales
- Hypothesis: —
- Transferability: Stockout-censored observation everywhere
- Provenance: SIMULATED

## Where does human judgement remain necessary?
- Method: Count of decisions requiring review (overrides, deferrals, capacity truncation); Hold release rules
- Actual result: see Planning Studio review flags
- Uncertainty: —
- Limitations: QA, release, rejection and donation are never automated
- Hypothesis: —
- Transferability: Universal for safety-relevant inventory
- Provenance: SIMULATED
