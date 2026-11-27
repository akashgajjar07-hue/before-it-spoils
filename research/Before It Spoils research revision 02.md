# Before It Spoils — Research Revision 02

**Response to the Independent Critical Review, with methodological corrections**

Revision date: 27 November 2026 · Supersedes the named parts of *Before It Spoils project research* (Revision 01, 78 pp.) · Status: **CONDITIONAL GO stands; development remains blocked until the conditions in §7 are met.**

---

## 0. What this revision is, and what it is not

The independent review accepted the strategic direction (age-structured perishable inventory as the core, hidden demand as a supporting layer). It also found real errors in the methodology. This revision does five things:

1. It answers every review point as **Accepted**, **Accepted with modification** or **Contested**, and records what changed (§1).
2. It replaces the faulty formulations with corrected ones (§3). Where §3 conflicts with Revision 01, §3 wins.
3. It adds points the review did not raise, including two disagreements (§4).
4. It ships three verifiable artefacts:
   - `frn_inspect_v2.py`, a rewritten dataset acceptance script, plus a defect-injected test fixture showing that each check fires.
   - `before_it_spoils_worked_examples_rev02.xlsx`, with 421 live formulas, zero errors after recalculation, no circular references, and every check TRUE.
   - The original master brief (`before_it_spoils_master_brief.md`), which the review flagged as missing (BIS-U02).
5. It issues revised decision, assumption and unresolved-issue registers (§5–6).

**What it does not do.** It does not close the critical data item:
- Hugging Face is still blocked from this research environment (HTTP 403, re-tested 27 Nov 2026), so the full dataset validation (BIS-U01) has to run on Akash's machine.
- Building the Excel workbook does not satisfy BIS-U11. The condition is that **Akash reproduces it himself** and can explain every formula.
- Nothing here is practitioner validation. The responses below are AI-generated.

---

## 1. Point-by-point response to the review

| # | Review point | Response | Change made |
|---|---|---|---|
| R1 | 44/50 scope score is subjective, not proof | **Accepted** | Scores are relabelled "qualitative ranking aid". The choice of B rests on the differentiation argument (Project 1 already owns censored-demand correction) and on job-ad evidence, not on the score. |
| R2 | Original brief missing | **Accepted** | Brief attached as `before_it_spoils_master_brief.md`. A compliance matrix mapping all 37 required report sections is in §2. |
| R3 | FreshRetailNet is a demand-pattern reference, not proof a policy works | **Accepted** | Adopted verbatim as a project-wide claim boundary (§3.9). |
| R4 | `frn_inspect.py` has 10 defects | **Accepted, all 10** | Rewritten as `frn_inspect_v2.py` (§3.1). Tested against a synthetic fixture with six injected defects; all six are detected. |
| R5 | Stockout-time rescaling is unstable for early stockouts and assumes profile transfer | **Accepted** | Threshold, pooled fallback, multi-window availability, sensitivity range vs calibrated interval, and a deliberate misspecification test (§3.3). |
| R6 | Negative binomial cannot be fitted to normalised fractional sales | **Accepted (material)** | Two-layer demand model: no count likelihood on the real-data layer; integer demand only in the simulator, joined by dimensionless shapes (§3.2). Censored NB/Tobit on FRN is removed. |
| R7 | Kaplan–Meier needs an established observation mechanism | **Accepted** | Deferred, both as a demand estimator and as "lot survival curves" (§3.3). |
| R8 | Conservation treats adjustments as non-negative; quarantine needs its own ledger | **Accepted with modification** | Signed adjustments A⁺/A⁻ and an explicit four-state ledger (§3.4). Added: a rule for attributing positive count corrections to a lot, which the review's formula leaves undefined (§4.2). |
| R9 | FEFO strict-inequality formula double-allocates on equal expiries | **Accepted** | Unique composite priority key: expiry, then receipt time, then lot ID. Implemented and tested with tied expiries in the workbook (§3.4). |
| R10 | Adding Ŵ can over-order; test a freshness-constrained challenger | **Accepted with modification** | P2a (outdating-adjusted) and P2b (freshness-constrained) both tested; worked in the workbook. The over-ordering risk comes from the new lot's life, not from the outdating correction itself (§4.3). |
| R11 | 95% quantile, cycle service and fill rate are not interchangeable | **Accepted** | Separate definitions; baselines calibrated to achieved fill rate in simulation (§3.5). |
| R12 | Financial double-counting between Section 16 and Section 17 | **Accepted (material)** | The Section 16 economic cost function is withdrawn. One contribution objective; double-count demonstrated numerically in the workbook (FIFO case over-states cost by AED 120 = 20 wasted units × AED 6) (§3.6). |
| R13 | Six further accounting corrections | **Accepted, all six** | §3.6 table. |
| R14 | FEFO/FIFO example correct; FEFO not always strictly better | **Accepted** | Kept as acceptance test AT-01. Negative control AT-02 added (receipts in expiry order, so FIFO = FEFO). |
| R15 | Excel SUMIFS formula is circular | **Accepted** | Excel flags it: the range includes the formula's own cell, even though the logic is not circular. Replaced by fixed daily blocks in priority order; formulas read only rows above or the previous day's block. |
| R16 | Remove markdown from the minimum viable project | **Accepted** | Markdown becomes an optional post-validation sensitivity experiment. Revision 01 had it as "optional core"; it is now out of the MVP. |
| R17 | Narrow to four policies P0–P3; FIFO as teaching benchmark only | **Accepted with modification** | P0, P1, P2 (a/b), P3. Revision 01's B3, B5 and B6 are dropped from the main experiment. Added: P1 is only meaningful if the simulator generates intraday demand (§4.1). |
| R18 | Compare per SKU, not only network average | **Accepted** | SKU-level matched-service tables are mandatory output. |
| R19 | Dingdong is an online grocer with fulfilment stations | **Accepted** (the review's SEC filings; not re-verified here) | Operating-model table adopted. Customer picking has no real-data anchor and becomes a fixed scenario grid (§3.9). |
| R20 | DC as a controlled supply source in v1 | **Accepted** | DC = configurable source (capacity, lead time, remaining shelf life at receipt). No DC lot ageing or DC waste is claimed (§3.8). |
| R21 | Regulatory claims too definitive | **Accepted** | "Stricter than Codex" withdrawn as a finding. Rules are labelled **conservative demonstration eligibility constraints**. ADAFSA Code of Practice No. 5 of 2019 is added as the next primary source to read (§3.10). |
| R22 | No numeric regulatory maxima from the 2016 draft | **Accepted** | Shelf-life parameters are ASSUMED, sourced to USDA FoodKeeper / Handbook 66 where possible, pending practitioner review. |
| R23 | Same rater twice measures intra-rater consistency | **Accepted** | Terminology corrected. Inter-rater claims require ≥2 independent raters (§3.11). |
| R24 | Separate explanation quality from decision quality | **Accepted** | The AI layer is evaluated only on explanation fidelity, abstention and constraint adherence; decisions come from the engine (§3.11). |
| R25 | 12-ad sample is a qualitative signal, not a labour-market statistic | **Accepted** | The "3 of 12 roles realistic" figure is withdrawn as a statistic and kept as an anecdote. |
| R26 | Six-workspace structure; reject additions | **Accepted** | Exhibition, Stockout Hours, Freshness Clock, Planning Studio, Waste–Availability Frontier, Research & Evidence. |
| R27 | "The Order That Should Not Be Placed" must show both directions | **Accepted, strongly** | The Planning Studio must include at least one case where age-aware logic orders **more** (the workbook's P2a, 45.2 → 48 vs P0's 25 → 36). |
| R28 | Excel workbook non-negotiable, with real calculations | **Accepted** | Delivered as rev02. Akash's own reproduction remains a condition. |
| R29 | Store A / Store B illustration as the conceptual foundation | **Accepted** | Proposed as the Exhibition's opening frame (§4.6). |

---

## 2. Brief compliance matrix

The review could not certify brief coverage without the brief. It is now attached. The table maps §31 of the brief ("Required final research report") to Revision 01 sections, with any Revision 02 supersession.

| Brief §31 item | Rev 01 section | Rev 02 status |
|---|---|---|
| 1 Executive summary | 1 | Unchanged |
| 2 Recommended primary use case | 2 | Score relabelled (R1) |
| 3 Global food supply chain research | 3 | Unchanged |
| 4 Food loss and waste research | 4 | Unchanged |
| 5 Abu Dhabi and UAE industry research | 5 | Unchanged |
| 6 Employer and job-market analysis | 6 | Sample caveat (R25) |
| 7 Operational workflows | 7 | Unchanged |
| 8 Glossary | 8 | Add: cycle-service level vs fill rate; quarantine/hold; A⁺/A⁻ |
| 9 Dataset feasibility matrix | 9 | Unchanged |
| 10 FreshRetailNet-50K feasibility | 10 | Superseded in part by §3.1, §3.9 |
| 11 Real vs simulated data strategy | 11 | Superseded in part by §3.2 |
| 12 Competitive landscape | 12 | Unchanged |
| 13 Feature concepts and ranking | 13 | Markdown and KM moved to deferred |
| 14 Hidden demand methodology | 14 | **Superseded by §3.3** |
| 15 Forecasting methodology | 15 | **Superseded by §3.2** (no NB on FRN) |
| 16 Perishable inventory methodology | 16 | **Superseded by §3.4–3.5**; cost function withdrawn |
| 17 Markdown and commercial framework | 17 | **Superseded by §3.6–3.7** |
| 18 Hand-worked case | 18 | Excel layout superseded by workbook |
| 19 Fair comparison policies | 19 | **Superseded by §3.5** |
| 20 Experimental design | 20 | Amended by §3.5 |
| 21 Financial and sustainability metrics | 21 | Amended by §3.6 |
| 22 AI framework | 22 | **Superseded by §3.11** |
| 23 Food safety and regulatory boundaries | 23 | **Superseded by §3.10** |
| 24 Differentiation | 24 | Unchanged |
| 25–28 Visual research, experience concepts, illustration, signature interaction | 25–28 | Workspaces fixed at six (R26) |
| 29 Technical architecture | 29 | Unchanged |
| 30 Roadmap | 30 | Phase 0 replaced by §7 |
| 31 Testing and validation | 31 | AT-01/AT-02 added |
| 32 Deliverables | 32 | Reordered per review (§5) |
| 33 Learning and interview preparation | 33 | Add the three new interview questions in §4.7 |
| 34 Decision Gap journal | 34 | Add review's seven propositions (§6) |
| 35 Independent critical review | 35 | Supplemented by the external review |
| 36 Outstanding decisions | 36 | Superseded by §5–6 |
| 37 Source register | 37 | Add ADAFSA CoP 5/2019 and the review's Dingdong SEC references (both to be URL-verified by Akash) |

---

## 3. Corrected methodology

### 3.1 Dataset acceptance (BIS-U01, BIS-U03)

`frn_inspect_v2.py` streams the parquet files in record batches. It never holds a whole file in memory. It produces a reproducible report covering every acceptance criterion the review listed:

| Review criterion | How v2 does it |
|---|---|
| Revision, licence, file sizes, split boundaries | Pins the Hugging Face commit SHA (`--revision`). Splits are classified from file paths with a regex, and the script **refuses to guess** if any file is unclassifiable. Date range per split; train/eval key overlap. |
| Unique store, product, city, series counts | Exact set counts. |
| Date coverage, missing days | Distinct dates per series vs calendar span. Duplicates cannot mask a gap; a bug in the first draft was caught by the fixture test and fixed. |
| Category hierarchy and representation | Every `*category*` column, distinct values, top-10 row shares. |
| Stockout frequency and duration in operating hours | Window 06:00–21:59 and 06:00–22:59 both tested against `stock_hour6_22_cnt`. The script reports which definition the data uses rather than assuming one. |
| First stockout time, multiple episodes | Run-length episodes per day; first-stockout-hour and episode-length distributions. |
| Daily vs hourly reconciliation | Absolute tolerance 1e-6 and relative tolerance 1e-4; mismatch share and examples. |
| Inconsistent records, incl. positive sales in flagged hours | Counted, with share by hour of day. Reported rather than auto-failed, because it may reflect within-hour timing. |
| Zero sales while fully available | Count and share of fully available days. |
| Reproducible series selection | Stratified by first category × tercile of stockout-day rate. Within each stratum the series with the smallest salted SHA-256 hash are taken, under a rule fixed before any outcome analysis. Outputs `selected_series.csv`. |
| Array length, nulls, flag values, polarity, duplicates | All validated. Polarity is checked empirically (share of hours with positive sales when flagged vs unflagged). |
| Shard-level vs dataset-wide | Every output carries `scope: FULL` or `PARTIAL (k of n files)`. |
| Sales units | Reports the share of non-integer daily sales. If above zero, count likelihoods are barred for the real-data layer (feeds §3.2). |

**Fixture test (SYNTHETIC, not FreshRetailNet data).** A 156-row file mimicking the documented schema was built with six injected defects: one duplicate key, one 23-element array, one daily/hourly mismatch, one positive sale in a flagged hour, one wrong stockout count, and one missing day. v2 detected all six. The fixture proves the checks work. It says nothing about the real dataset.

**Acceptance gate.** Development may proceed on FreshRetailNet only if:
- there are zero duplicate keys and zero split-key overlap;
- array-validity failures, hourly/daily mismatches and stockout-count mismatches are each <0.1%, or explained;
- polarity is consistent with 1 = out of stock;
- the run scope is FULL;
- the revision SHA is recorded in the repository.

The review's viewer inspection of store 0 / product 38 (positive sales on a day with long stockouts; zero sales on a mostly available day) is a useful observation. Being a single series, it can only motivate the checks, not stand in for them.

### 3.2 Two-layer demand model (BIS-D07, BIS-U04)

| Layer | Data | Allowed models | Forbidden |
|---|---|---|---|
| **L1 Real-data observatory** | FRN normalised sales, hourly flags | Empirical intraday profiles w(h); day-of-week indices; zero-inflation shares; empirical resampling of *shapes*; continuous models (e.g., Tweedie or gamma-hurdle) **only if** justified by the inspection output | Poisson/NB count likelihoods; any claim about physical units or AED |
| **L2 Simulator** | ASSUMED physical scale per SKU | Integer demand: Poisson, or NB where over-dispersion is assumed (dispersion is a stated scenario parameter) | Presenting simulated volumes as observed |
| **Bridge** | — | Only dimensionless quantities cross: intraday shape w(h), DOW index, coefficient-of-variation **ranges**, stockout-timing distribution | Any inferred unit-conversion factor |

Formally, simulated store demand for SKU i, day t, hour h is D_{i,t,h} ~ NB(mean = λ_i · DOW_{i,d(t)} · w_i(h), dispersion k_i). Here λ_i is ASSUMED (physical units/day), DOW and w(h) are DERIVED from L1 shapes, and k_i is ASSUMED and swept as a sensitivity. The negative binomial lives in L2 only.

### 3.3 Hidden-demand estimation, corrected (supporting layer)

Basic relations, valid within a period with no intervening receipt: S_t = min(D_t, I_t), U_t = D_t − S_t.

**M2 v2, availability-weighted rescaling.** Let A_t be the set of in-stock hours on day t (any number of windows, not just "before the first stockout"). Then:

  W_t = Σ_{h ∈ A_t} ŵ(h),  D̂_t = S_t / W_t  if W_t ≥ W_min, else pooled fallback.

- ŵ(h) is estimated **only on fully available training days**, per series. It is shrunk towards the category-level profile when a series has few such days.
- **W_min = 0.35** (frozen before evaluation; swept 0.2–0.5 as sensitivity). Below it, D̂_t = the series' DOW-adjusted mean from fully available days, flagged "fallback" and never shown as a reconstruction.
- **Full-day stockouts** (W_t ≈ 0) always use the fallback.
- **Sensitivity range ≠ prediction interval.** Varying ŵ across its bootstrap range gives a *sensitivity range*. A *calibrated interval* may be claimed only for coverage measured under artificial censoring.

**Evaluation (unchanged in principle, tightened).**
1. Take fully available days.
2. Impose artificial censoring by replaying real stockout-start-hour distributions.
3. Score bias, MAE and pinball against the known truth, separately for early (W < 0.5) and late censoring.

**Deliberate misspecification test (added).** The review is right that high demand causes early stockouts. On artificially censored days chosen *in proportion to their demand level*, the profile on censored days differs systematically from the training profile. M2 must be scored under both random and demand-dependent censoring. If its bias under demand-dependent censoring exceeds the in-stock-day mean method (M1), that is reported as a negative finding.

**Kaplan–Meier: deferred** (BIS-D11 extended). It is not needed for the central question and its observation mechanism is not established.

### 3.4 Inventory state, ledger and issuing (BIS-U06)

**States.** Every unit is in exactly one of: **Sellable**, **Hold** (quarantine, awaiting QA), **Disposed** (waste) or **Exited** (sold or transferred out). Transitions:

```
Receipt ──► [Eligibility gate] ──pass──► SELLABLE ──sale──────────► EXITED (sold)
                      │                     │ ──transfer out──────► EXITED (transferred)
                      fail                  │ ──expiry───────────► DISPOSED (waste)
                      ▼                     │ ──QA concern───────► HOLD
                    HOLD ◄──────────────────┘
                      │ ──QA release (human, logged, still in date)──► SELLABLE
                      └─ QA reject (human, logged) ─────────────────► DISPOSED
```

**Lot-level conservation (per lot b, day t, Sellable ledger):**

  I^S_close = I^S_open + R^pass + T^in + Rel + A⁺ − S − T^out − W − H − A⁻

**Hold ledger:** I^H_close = I^H_open + R^fail + H − Rel − Rej.

**Disposed ledger:** cumulative W + Rej, which never re-enters.

All flows are ≥ 0. A⁺ and A⁻ are tracked separately (count corrections can go either way). Automated invariant per lot: total receipts + Σ A⁺ = Σ S + Σ T^out + Σ W + Σ Rej + Σ A⁻ + I^S_close + I^H_close.

**Positive adjustments need a lot (added; see §4.2).** A count that finds extra units does not say which lot they belong to. **Rule:** A⁺ is booked to a synthetic lot with the **earliest expiry among the SKU's open lots** (conservative: it is assumed to be the oldest stock) and routed to **Hold**, not Sellable. This prevents "found stock" from silently extending freshness. In v1, A⁺/A⁻ occur only in the "inaccurate inventory records" stress scenario.

**FEFO with a unique priority key.** Lots are sorted by the key (last sellable day, receipt timestamp, lot ID), which is unique by construction. Lot k at position r receives:

  issued_k = min(available_k, (d − Σ_{j: pos(j) < r} issued_j)⁺)

This counts only lots strictly ahead *in the key order*, not by expiry alone, so equal expiries can never be double-allocated. FIFO uses (receipt timestamp, lot ID). The workbook implements this with COUNTIF ranks on a concatenated numeric key; the tied-expiry stress test conserves units.

**Event order per day (unchanged).** Receipt → eligibility gate → issue to demand → expiry → replenishment decision → ageing. The "pull at start of last day" alternative remains a robustness run across all policies.

### 3.5 Replenishment policies and service definitions (BIS-U10)

**Service definitions (never interchanged):**

| Term | Definition | Unit |
|---|---|---|
| Demand quantile target α | Order-up-to S set to the α-quantile of protection-interval demand | Parameter, not an outcome |
| Cycle-service level (CSL) | Share of review cycles with no stockout | % of cycles |
| Unit fill rate | Units sold immediately ÷ units demanded | % of units (headline) |

The baseline's α is **calibrated in simulation** on the calibration seeds to hit a target *achieved fill rate*, per SKU. It is then frozen. All comparisons are made at matched achieved fill rate (and, separately, at matched waste rate).

**Policies (main experiment):**

| ID | Policy | Formula | Isolates |
|---|---|---|---|
| P0 | Competent baseline: (R,S) on DOW forecast of raw (censored) sales; FEFO; case packs/MOQ | q = (S − IP)⁺ | Reference |
| P1 | P0 with M2-v2 demand estimates as forecast input | Same, with D̂ | Value of hidden-demand estimation |
| P2a | Outdating-adjusted | q = (S − IP + Ŵ_{t+1..t+L})⁺, where Ŵ projects each cohort forward under FEFO | Value of age-aware *position* |
| P2b | Freshness-constrained | q = min(q_P2a, Cap), Cap = (E[D over new lot's sellable life] − E[stock issued ahead of it in that window])⁺ | Value of also limiting buys the new lot cannot sell in time |
| P3 | P1 inputs + P2b | Combined | Interaction |

FIFO is a teaching benchmark and AT-01 only. **Neither P2a nor P2b is claimed optimal.**

Case-pack rounding: round up by default. A rounding that breaches P2b's cap is flagged and counted. CP/2 is described only as the uniform-remainder approximation for the *average* rounding excess.

**Worked numbers** (workbook sheet `Order_Decision`, HYPOTHETICAL: μ = 40, σ = 12, R = 1, L = 2, α = 0.95):
- S = 155 and IP = 130.
- P0 orders 25, rounding up to 36.
- Expected outdating Ŵ = 20.24, so P2a orders 45.24, rounding up to 48.
- With the new lot's life at 3 days, Cap = 50.24 and P2b = P2a.
- With life at 2 days, Cap = 10.24 and P2b = 10.24, which rounds up to 12; the **cap breach is flagged TRUE**.

So the same position produces "order more" or "order much less" depending on the incoming lot's life. That is exactly the two-direction behaviour R27 requires.

**Experimental controls.** Common random numbers for demand, lead-time and remaining-shelf-life-at-receipt draws. Identical initial lots. Separate calibration and holdout seed sets. Paired differences with 95% CIs (paired bootstrap over seeds). An equal tuning budget per policy (same grid size). Warm-up period excluded (see §3.6). SKU-level matched-service tables. Pre-registered hypotheses hashed before calibration.

### 3.6 Unified commercial accounting (BIS-D08, BIS-U05)

The Revision 01 Section 16 per-period cost (c·q + h·Σx + π·U + w·W, with w including purchase cost) is **withdrawn**. It charges the purchase cost of wasted units twice. The workbook demonstrates this: FIFO case, AED 540 vs the correct AED 420, an over-statement of AED 120 = 20 wasted units × AED 6.

**Single objective:**

  Contribution = Revenue − COGS − Waste write-off − Disposal − Holding − Relevant logistics

| Correction (review §4.6) | Rule adopted |
|---|---|
| Procurement defined on order quantity | Three quantities: ordered, received (books to inventory at cost), paid (cash memo only). Only *received* enters the stock identity. |
| Opening/closing accounting | Identity: Opening at cost + Receipts at cost + A⁺ at cost = COGS + Write-off + Rej at cost + A⁻ at cost + Closing (Sellable + Hold) at cost. Tested every run. |
| Terminal inventory | Closing stock carried at cost on the balance sheet; never counted as cost or as waste. Policies are compared over the same horizon with the terminal value reported. |
| Lost-sales margin | Opportunity memo only. |
| CP/2 | Approximation wording only. |
| Waste rate denominator | Waste rate = units wasted ÷ (opening sellable units + units received) over the **measurement window after warm-up**. Warm-up = 2 × the longest shelf life among the six SKUs (e.g., 2 × 14 days if yoghurt is 14; ASSUMED). |

Holding cost = h × average inventory at cost, with h ASSUMED and swept. Markdown revenue reduction, if the optional experiment runs, is a memo line; revenue already reflects realised prices.

### 3.7 Markdown: out of the MVP (BIS-D09)

Markdown becomes an optional sensitivity experiment, allowed only after AT-01, AT-02 and the matched-service experiment have passed. If it runs, it uses the Revision 01 hypothetical elasticity bands (ε ∈ {−1, −2, −4}) and must report failure cases. The intraday-timing idea (an evening-only markdown informed by L1 intraday shapes) is kept as the reason to run it later, not as a core claim.

### 3.8 Network boundary (BIS-U07)

v1 is three stores and six SKUs, with the DC as a **controlled supply source**: configurable capacity per day, lead time distribution, and remaining-shelf-life-at-receipt distribution per SKU. The project makes **no claims about DC inventory, DC waste or DC allocation**. All results are labelled "store-level, given DC supply conditions". Modelling DC lot ageing is a v2 option. Its omission is stated wherever waste results appear, so waste cannot be silently shifted out of view.

### 3.9 Operating-model boundary (from the review's Dingdong finding)

| Characteristic | L1 real data (FRN) | L2 simulation |
|---|---|---|
| Geography | China (18 cities) | Fictional Abu Dhabi network |
| Business model | Online grocery, fulfilment stations (per review's SEC reading) | Physical grocery stores |
| Who picks | Staff | Customers (scenario) |
| Stockout flag source | Warehouse-system inventory = 0 | Simulated shelf/backroom stock = 0 |
| Hourly patterns | Observed (normalised) | Transferred as DERIVED shapes |
| Batches, expiry, waste, cost | Not available | SIMULATED / ASSUMED |

**Implications.**
- The customer-picking share (customers taking the freshest units, LIFO-like) has **no real-data anchor**. It becomes a fixed scenario grid p ∈ {0, 0.3, 0.6}, run for every policy, never calibrated.
- One unexpected advantage: a flag derived from system inventory = 0 is a cleaner censoring signal than shelf gaps in a walk-in store. The flip side is that online demand during a stockout may be deflected by the app (item hidden or marked unavailable), so *substitution and deflection* are unobserved, not just lost units.

**Project-wide claim boundary (R3):** "FreshRetailNet-50K is a real-world demand-pattern reference. It is not evidence that any inventory policy works in a real supermarket. Policy results are simulated."

### 3.10 Regulatory wording (BIS-D13, BIS-U08)

All eligibility rules in the application are labelled **"conservative demonstration eligibility constraints — not confirmed UAE legal requirements and not legal advice."** The three-gate framework from Revision 01 is retained as design logic only:
- Gate 0: hold/refer to QA.
- Gate 1: near-date actions need named human approval.
- Gate 2: normal.

Hard boundaries:
- Never extend a printed date.
- Never certify that food is safe.
- Route questionable stock to QA.
- Keep a manufacturer-printed date separate from an *assumed* produce quality life.
- Never automate donation or disposal authorisation.

Next primary sources to read, in order:
1. ADAFSA Code of Practice No. 5 of 2019 (general food labelling), found by the review.
2. The in-force GSO 150-1 (incl. Amd 2022) and GSO 150-2, via a library or standards body.
3. Federal Law No. 10 of 2015 full text.

### 3.11 AI evaluation (BIS-D11)

AI stays subordinate:

  evidence layer → statistical/inventory engine → decision evidence pack → *optional* LLM explanation → human planner

The LLM never computes balances or touches eligibility.

**Evaluation measures explanation, not decisions:**
- **Fidelity:** every numeric claim traceable to an evidence-pack field, auto-checked.
- **Abstention** on the seven deliberate missing or contradictory-data scenarios.
- **Constraint adherence:** zero recommendations for ineligible stock.
- **Consistency** across reruns.

"Intra-rater consistency" describes Akash scoring twice. "Inter-rater agreement" may only be claimed with ≥2 independent raters (e.g., Cohen's κ). The GenAI-alone vs hybrid decision comparison from Revision 01 is dropped from the MVP. It answered a question the project does not need to ask.

### 3.12 Job-market evidence (R25)

The 12-ad tally is retained as a qualitative signal of which skills recur (shelf life/ageing, safety stock, Excel, service KPIs). Proportions are not to be quoted as labour-market statistics, and no inference about expatriate accessibility is drawn from the sample.

---

## 4. Additions and disagreements (beyond the review)

**4.1 P1 risks circularity unless the simulator has intraday demand.** If the simulator draws only daily demand, a stockout carries no timing information and M2 has nothing to work with. If it draws intraday demand from exactly the profile M2 assumes, M2 is guaranteed to look good, because we built the world it believes in. **Resolution:**
- The simulator generates hourly demand.
- On high-demand days, the **true** intraday profile shifts earlier by a stated amount, so M2 faces the same misspecification as in §3.3.
- P1's value is reported both with and without that shift.

**4.2 The review's signed-adjustment formula is right but incomplete at lot level.** Store-level A⁺ is easy. Lot-level A⁺ needs an attribution rule, or a "found" unit inherits an arbitrary expiry. The conservative rule in §3.4 (earliest open expiry, routed to Hold) closes that gap.

**4.3 Partial disagreement on "adding Ŵ can over-order".** Adding expected outdating is not over-ordering in itself. It removes *phantom availability*: units that will be in the bin before the new order arrives. The genuine risk the review identifies is different: when the *incoming* lot's life is short, the extra units may themselves expire. That is why P2b caps on the new lot's sellable window rather than discounting Ŵ. Both challengers are tested, so the data will settle it.

**4.4 Customer picking needs a grid, not a calibration** (§3.9). Without real picking data, any calibrated value would be invented.

**4.5 Building the workbook does not close BIS-U11.** Its purpose is to be reproduced. The condition is that Akash rebuilds `FEFO_Ledger` from a blank sheet using the README's rules, gets 60/0/0/10, and can explain why the circular SUMIFS failed.

**4.6 Exhibition opening.** The review's Store A / Store B frame should open the site:
- **Store A:** 100 units, 80 with 4 days left and 20 with 1 day.
- **Store B:** 100 units, 20 with 4 days left and 80 with 1 day.

Same count, same forecast, different decision. This frame is ASSUMED illustrative data and is labelled so.

**4.7 Three new interview questions Akash must be able to answer.**
1. Why can't you fit a negative binomial to FreshRetailNet's sales?
2. Show where the old cost function double-counted, and by how much in the worked case.
3. When does an age-aware policy order *more* than a standard one?

---

## 5. Decision log — Revision 02

| ID | Decision | Status |
|---|---|---|
| BIS-D01 | Age-structured perishable inventory as primary scope | Recommended (unchanged) |
| BIS-D02 | Hidden demand as supporting layer (M2 v2 only) | Recommended |
| BIS-D03 | FreshRetailNet as real-data anchor | Provisional, **gated by the §3.1 acceptance gate** |
| BIS-D04 | Freshness Clock as signature interaction | Recommended |
| BIS-D05 | Matched-service Waste–Availability Frontier, per SKU | Recommended |
| BIS-D06 | Competent FEFO baseline P0, α calibrated to achieved fill rate | Recommended |
| BIS-D07 | Two-layer demand model; no count likelihood on FRN | **Resolved in design (§3.2)**; confirm with inspection output |
| BIS-D08 | Single contribution objective; Section 16 cost function withdrawn | **Resolved in design (§3.6)**; verified in workbook |
| BIS-D09 | Markdown out of MVP | Adopted |
| BIS-D10 | Excel workbook as core deliverable | Delivered (rev02); Akash's reproduction pending |
| BIS-D11 | No RL, no model bake-off, KM deferred, GenAI-vs-hybrid decision test dropped | Recommended |
| BIS-D12 | Fresh Intelligence creative direction; six workspaces | Retained |
| BIS-D13 | Conservative demonstration eligibility constraints | Mandatory boundary |
| BIS-D15 | Policies P0, P1, P2a, P2b, P3; FIFO teaching only | **New**, recommended |
| BIS-D16 | DC = controlled supply source in v1 | **New**, recommended |
| BIS-D17 | Simulator generates hourly demand with demand-dependent profile shift | **New**, recommended |
| BIS-D18 | Positive adjustments → earliest-expiry synthetic lot in Hold | **New**, recommended |
| BIS-D14 | Development authorisation | **Pending (§7)** |

**Deliverables by career value** (adopting the review's order): 1 interactive site · 2 Excel workbook · 3 reproducible Python simulation and tests · 4 executive case-study deck · 5 SQL inventory examples · 6 methodology report · 7 optional AI evaluation.

---

## 6. Registers — Revision 02

### Assumptions register

| Assumption | Risk | Validation | Label |
|---|---|---|---|
| FRN intraday/DOW shapes are useful for a UAE simulation | High | Sensitivity: run with flat shapes and with FRN shapes; report the difference | DERIVED → ASSUMED transfer |
| Intraday profiles transfer across availability conditions | High | Random vs demand-dependent artificial censoring (§3.3) | ASSUMED |
| Remaining shelf life at receipt per SKU | High | Practitioner review; sweep ±30% | ASSUMED |
| Customer picking share p | High | Fixed grid {0, 0.3, 0.6} | ASSUMED |
| Supplier/store lead times | Medium | Operational review; distribution sweep | ASSUMED |
| Case packs, MOQ | Medium | Practitioner review | ASSUMED |
| Unit costs, prices (AED) | High | Transparent ranges; results shown as ratios where possible | ASSUMED |
| Simulated demand distribution (NB dispersion k) | Medium | Poisson vs NB sweep | ASSUMED |
| Lost demand not deferred, no substitution | Medium | Stated limitation; optional 20% substitution scenario | ASSUMED |
| DC supply capacity and reliability | High | Scenario definition only (§3.8) | ASSUMED |
| W_min = 0.35 for M2 fallback | Medium | Frozen; swept 0.2–0.5 | ASSUMED |
| Warm-up = 2 × longest shelf life | Low | Check steady-state plot | ASSUMED |
| Markdown elasticity | High | Optional experiment only | HYPOTHETICAL |

### Unresolved-issues register

| ID | Issue | Severity | Status after Rev 02 |
|---|---|---|---|
| BIS-U01 | Full FreshRetailNet inspection | Critical | **Open.** Script ready; must run on Akash's machine (HF blocked here) |
| BIS-U02 | Master brief missing | High | **Closed:** attached |
| BIS-U03 | Correct inspection script | High | **Closed (code):** v2 + fixture test; final sign-off after its first real run |
| BIS-U04 | Normalised-sales likelihood | Critical | **Closed in design (§3.2)**; confirm the non-integer share in the inspection output |
| BIS-U05 | Financial double-counting | Critical | **Closed in design (§3.6)**; demonstrated in workbook |
| BIS-U06 | Lot and quarantine accounting | High | **Closed in design (§3.4)**; must become simulator invariant tests |
| BIS-U07 | DC vs store boundary | High | **Closed (§3.8)** |
| BIS-U08 | Current UAE date regulations | High | Open: read ADAFSA CoP 5/2019 and in-force GSO 150 |
| BIS-U09 | Practitioner validation | High | Open: ≥2 conversations, outcomes recorded honestly (including "no reply") |
| BIS-U10 | Fair service-matching protocol | High | **Closed in design (§3.5)** |
| BIS-U11 | Independent Excel reproduction | High | Open: Akash rebuilds `FEFO_Ledger` from scratch |
| BIS-U12 | Final product and design approval | Pending | Open |
| BIS-U13 | M2 circularity in simulation | High | **New; closed in design (§4.1)** |
| BIS-U14 | Scope split with The Last Dose agreed in writing | Medium | Open (carried from Rev 01) |

### Decision Gap journal: propositions added (from the review; unproven until experiments run)

1. Inventory quantity omits remaining life.
2. Observations are not the underlying reality.
3. Forecast accuracy may not improve replenishment.
4. Waste reduction may harm availability.
5. Data readiness can outweigh algorithm sophistication.
6. Some constraints must sit outside AI reasoning.
7. AI explanations do not guarantee better decisions.

Plus one from this revision: *8. A model that is evaluated in a world built on its own assumptions will always look right* (§4.1).

---

## 7. Conditions before development is authorised

1. **Run `frn_inspect_v2.py --revision <sha>`** on the full dataset; pass the §3.1 acceptance gate; commit `frn_acceptance.md` and the SHA.
2. **Akash rebuilds** the FEFO ledger and the Accounting identity in Excel from a blank sheet and reproduces AT-01 (and AT-02: receipts in expiry order, FIFO = FEFO).
3. **Read** ADAFSA CoP 5/2019 and, if obtainable, the in-force GSO 150 texts. Record what is binding vs guidance.
4. **Request ≥2 practitioner conversations** (fresh replenishment or category planning in UAE/GCC grocery) and record outcomes, including non-responses.
5. **Freeze** `HYPOTHESES.md`, the assumptions register above, W_min, warm-up, policy tuning grids and seed sets, and hash them.
6. **Agree the scope split** with The Last Dose in writing.
7. **Approve** the six-workspace product structure and design direction.

When 1–7 are done: development authorisation (BIS-D14) can be requested. Expected first build order:
- simulator core with invariant tests (AT-01, AT-02, conservation, cost identity);
- then P0/P2a/P2b;
- then P1/P3;
- then the Frontier;
- the web experience comes last.

---

## Artefacts delivered with this revision

| File | What it is | Verified how |
|---|---|---|
| `frn_inspect_v2.py` | Dataset acceptance script | Synthetic defect fixture: 6/6 injected defects detected; pyflakes clean. **Not yet run on the real data.** |
| `make_frn_fixture.py` | Generates the SYNTHETIC test fixture | Labelled synthetic; mimics schema only |
| `before_it_spoils_worked_examples_rev02.xlsx` | FEFO/FIFO ledgers, unified accounting, double-count demo, newsvendor, order decision, checks | LibreOffice recalculation: 421 formulas, 0 errors; all checks TRUE; tied-expiry stress test conserves units |
| `before_it_spoils_master_brief.md` | Original brief | Copy of the brief as supplied |

*This revision and its responses are AI-generated. They are not independent professional validation, practitioner feedback or regulatory advice.*
