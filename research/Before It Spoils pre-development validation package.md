# Before It Spoils — Pre-Development Validation Package

**Project 06 of The Intelligent Chain · Validation package v1.0 · 27 November 2026**

Prepared in the role of senior technical architect and independent validation engineer. Builds on the master brief, Research Revision 01, Research Revision 02, the worked-examples workbook, `frn_inspect.py` (v1), `frn_inspect_v2.py` and the independent critical review.

> **STOP CONDITION.** This package authorises nothing. Website and production simulator work stay blocked until (1) the FreshRetailNet-50K inspection has been run and its results reviewed, (2) the open conditions in §9 are closed, and (3) Akash gives explicit written authorisation (BIS-D14).

> **Provenance.** Every number in this package is labelled REAL (observed), DERIVED (computed from identified inputs), ASSUMED (a documented modelling choice), SIMULATED, or SYNTHETIC (test fixture only). There are **no REAL dataset observations in this package**, because the dataset could not be downloaded from this environment (§8). Nothing here is practitioner or professional validation.

---

## 1. What is in the package, and what was actually executed

| Artefact | Purpose | Executed here? | Result |
|---|---|---|---|
| `frn_inspect_v3.py` | Dataset acceptance inspection with 18 mandatory gates | On SYNTHETIC fixtures only | Passes all gates on a clean fixture; each gate fails on its targeted defect |
| `tests/test_frn_inspect_v3.py` | 37 fixture tests covering every gate, denominators, leakage, snapshots | Yes | All pass; mutation checks below |
| `reference_ledger.py` | Small oracle implementing the frozen ledger equations and the R-CP rounding rule | Yes | — |
| `tests/test_reference_ledger.py` | Acceptance tests AT-01…AT-09 (518 cases incl. randomised properties) | Yes | All pass |
| `tests/test_frozen_config.py` | Consistency of the frozen policy and experiment configs (7 tests) | Yes | All pass |
| `config/policies_frozen_v1.json`, `config/experiment_frozen_v1.json`, `config/FROZEN_HASHES.txt` | The five frozen policies and the evaluation protocol, hash-locked | `freeze_check.py` | OK |
| `before_it_spoils_worked_examples_rev03.xlsx` | Rev 02 workbook plus the R-CP rule as live formulas | LibreOffice recalculation | 429 formulas, 0 errors; R-CP agrees with Python in 6/6 scenarios |
| `README_VALIDATION.md` | Exact macOS commands | **Not run on macOS** | — |
| `tests/make_scale_fixture.py` | Synthetic 1.02M-row performance fixture | Yes | 3.2 s, peak 401 MB RSS (SYNTHETIC) |

**Whole suite:** `562 passed` in a fresh virtual environment built from `requirements-validation.txt` (numpy 2.5.5, pyarrow 26.0.1, huggingface_hub 2.5.0, openpyxl 3.1.5, pytest 9.2.0; Python 3.13, Linux).

**Mutation checks.** To show the tests can actually fail, each of these was injected into a copy of the code and the suite re-run. Every mutation was caught:

| Mutation | Caught by |
|---|---|
| G13 hourly/daily gate forced to pass | 1 failing test |
| G08 temporal gate forced to pass | 2 failing tests |
| G01 snapshot gate forced to pass | 5 failing tests |
| G11 non-finite gate forced to pass | 3 failing tests |
| Infinite values not masked | Every test failed (36 of 36 in the suite at that point) |
| Series selection computed from **eval** statistics (leakage) | `test_series_selection_ignores_eval_outcomes` |
| Selection no longer requires eval presence | `test_selection_requires_eval_presence` |
| FEFO key without tie-break | AT-03, after the test was hardened. The first version passed because Python's stable sort hid the defect; it now inserts lots in reverse order |
| Found stock made directly sellable | 82 failing cases |
| Cap tolerance widened to 5 packs | 30 failing cases |
| Waste write-off double-counted in contribution | 2 failing cases |
| Out-of-date stock releasable | 1 failing case |

**About "the latest independent audit".** No audit document newer than the review already answered in Revision 02 was supplied. The defect classes named in the request (train/evaluation leakage, incomplete snapshots, null and infinite values, incorrect denominators, mandatory gates) were therefore used as the audit's findings. I also audited v2 line by line; the results are in §2.1.

---

## 2. Dataset inspection: `frn_inspect_v3.py`

### 2.1 Defect traceability: v1 → v2 → v3

| ID | Defect | v1 | v2 | v3 fix | Test |
|---|---|---|---|---|---|
| D01 | Split chosen as "first two files" | ✗ | Fixed (path regex) | Kept; unclassified files fail G05 | `test_unclassifiable_file_fails_splits`, `test_split_classifier` |
| D02 | Whole file read into memory | ✗ | Fixed (batches) | Kept; column projection added | scale fixture |
| D03 | Array length / nulls assumed | ✗ | Partial (NaN only) | Null list, wrong length, null element, ±inf coded per row | 3 tests |
| D04 | Flag polarity assumed | ✗ | Advisory | Gate G15 per split | `test_reversed_polarity_fails` |
| D05 | No duplicate check | ✗ | Fixed | Gate G06 | 2 tests |
| D06 | No hourly/daily reconciliation | ✗ | Fixed | Gate G13 with tolerance; no false alarm at 1e-9 | 2 tests |
| D07 | No stockout-count reconciliation | ✗ | Fixed | Gate G14; same window definition required in both splits | 1 test |
| D08 | Positive sales in flagged hours unexamined | ✗ | Fixed | Kept, by hour, informational | denominators test |
| D09 | Revision not pinned | ✗ | HF only | Gate G02; local runs take the revision from the manifest | `test_unpinned_revision_fails_g02` |
| D10 | Shard vs dataset scope blurred | ✗ | Labelled | Gate G03 fails any partial run | `test_partial_scope_fails_g03` |
| **D11** | **Series selection used both splits (leakage)** | — | ✗ | Train-only statistics; eval used only for presence | 2 tests + mutation |
| **D12** | **No temporal-order check** | — | ✗ | Gate G08 | 2 tests |
| **D13** | **Cold-start eval series unchecked** | — | ✗ | Gate G09 | 1 test |
| **D14** | **Snapshot completeness unverified** | — | ✗ | Manifest of names, sizes and LFS sha256; re-hash every file; missing, extra, altered or sha-less files fail G01 | 5 tests + fake-API test |
| **D15** | **`sale_amount` NaN/±inf unchecked; ±inf in arrays undetected (np.isnan)** | — | ✗ | Per-column null/NaN/inf counts; Gate G11 on required fields | 4 tests |
| **D16** | **Mixed denominators** (numerator over "flags binary" rows, denominator over "arrays valid" rows) | — | ✗ | One analysable-row mask per split; every rate emitted as {numerator, denominator, value} | hand-computed `test_denominators_are_explicit_and_correct` |
| **D17** | **Gates advisory; exit code always 0** | — | ✗ | 18 mandatory gates; exit 0 / 2 / 1 (pass / fail / crash) | baseline + crash test |
| D18 | Statistics pooled across splits | — | ✗ | Per split | denominators test |
| D19 | Schema drift across files unchecked | — | ✗ | Gate G04 type-consistency | `test_type_conflict_across_files_fails_schema` |
| D20 | Composite key could collide (unbounded IDs, negative offsets) | — | ✗ | Gate G18 range check; epoch-day offset | 2 tests |
| D21 | Coverage pooled across splits | — | Partial | Per-split calendars; duplicates cannot mask gaps | 2 tests |
| D22 | Python per-row loops (slow on 4.85M rows) | — | ✗ | Vectorised list handling and run-length episodes | `test_runs_stats_multiple_episodes`; scale run |
| D23 | Episodes truncated at window edges unreported | — | ✗ | Reported share | — |
| D24 | Optional-column quality unreported | — | ✗ | Reported, not gated | `test_optional_column_nulls_reported_not_gated` |

### 2.2 Mandatory acceptance gates (thresholds ASSUMED, frozen)

| Gate | Criterion |
|---|---|
| G01 Snapshot verified | Manifest complete; every file present with matching size and sha256; no extra files |
| G02 Revision pinned | 40-hex commit SHA |
| G03 Full scope | No `--max-files` |
| G04 Schema | Required columns present in every file; identical types across files |
| G05 Splits present | Exactly train and eval; no unclassified parquet |
| G06 Keys unique | 0 duplicate store–product–date keys |
| G07 No split key overlap | 0 keys in both splits |
| G08 Temporal order | max(train dt) < min(eval dt) |
| G09 No cold start | Eval-only series ≤ 0.1% |
| G10 Row validity | Excluded rows ≤ 0.1% per split |
| G11 No non-finite required values | 0 NaN/±inf/null in required numeric fields |
| G12 Flags binary | 0 cells outside {0,1} |
| G13 Hourly–daily reconciliation | Mismatch ≤ 0.1% (abs tol 1e-6, rel tol 1e-4) |
| G14 Stockout count reconciliation | ≥ 99.9% match under one window, the same in both splits |
| G15 Flag polarity | P(sale>0 \| flag=1) < 0.5 × P(sale>0 \| flag=0), each split |
| G16 Non-negative | 0 negative daily or hourly sales |
| G17 Coverage | Series with missing days ≤ 1% per split |
| G18 Key range | IDs integer in [0, 100000); dates parseable and non-null |

**If a gate fails on the real data**, that is a finding, not a bug to tune away. The remedy is a logged decision, not editing the threshold. Possible decisions: exclude the defect with justification, re-scope, or drop FreshRetailNet as the anchor (BIS-D03).

**Analytical outputs (all train-split-first, all with explicit denominators):**
- days with any stockout, and days fully out of stock (06:00–21:59);
- hourly stockout share;
- first-stockout-hour distribution, episodes per day and episode lengths;
- positive sales in flagged hours, by hour;
- zero sales on fully available days;
- non-integer sales share (confirms the normalised-sales layer; feeds BIS-D07);
- discount range;
- category representation;
- a reproducible 60-series analysis subset (`selected_series.csv`), stratified by category × train stockout-rate tercile, using a salted hash.

### 2.3 macOS commands

The exact sequence is in `README_VALIDATION.md`. In short:

```bash
mkdir -p ~/BeforeItSpoils && cd ~/BeforeItSpoils && unzip -o ~/Downloads/before_it_spoils_validation_package.zip && cd bis_validation
python3 -m venv .venv && source .venv/bin/activate
python -m pip install --upgrade pip && python -m pip install -r requirements-validation.txt
python -m pytest -q tests/ && python -I freeze_check.py
python -I frn_inspect_v3.py resolve | tee frn_revision.txt
REV="$(cat frn_revision.txt)"
caffeinate -i python -I frn_inspect_v3.py run --revision "$REV" --out reports/frn_full; echo "exit code: $?"
open reports/frn_full/frn_acceptance.md
```

---

## 3. Corrected lot-level inventory and financial ledger (frozen)

Notation: lot b (one SKU at one store), day t. Unit cost c_b is fixed per lot. All flows are non-negative integers. Each unit is in exactly one state: **Sellable (S)**, **Hold (Q)**, **Disposed** or **Exited**.

### 3.1 Flows

| Symbol | Flow | From → to |
|---|---|---|
| R⁺ | Receipt passing the eligibility gate | outside → S |
| R⁻ | Receipt failing the gate | outside → Q |
| T^in / T^out | Transfer in / out (disabled in v1; kept for completeness) | outside ↔ S |
| SOLD | Issued to demand | S → Exited |
| W | Expiry waste | S → Disposed |
| H | Moved to hold (QA concern) | S → Q |
| REL | QA release (named human, still in date) | Q → S |
| REJ | QA reject (named human) | Q → Disposed |
| A⁺ | Positive count correction | outside → Q (synthetic lot, §3.4) |
| A⁻ | Negative count correction | S → outside |

### 3.2 State equations

- S_{b,t}^{close} = S_{b,t}^{open} + R⁺ + T^in + REL − SOLD − T^out − W − H − A⁻
- Q_{b,t}^{close} = Q_{b,t}^{open} + R⁻ + H + A⁺ − REL − REJ
- Disposed_{b} (cumulative) = Σ W + Σ REJ (never re-enters)
- S^{open}_{b,t+1} = S^{close}_{b,t}, and likewise for Q

The review's formula put A⁺ in the sellable ledger. Here A⁺ lands in **Hold**, so found stock can never silently become sellable (BIS-D18).

### 3.3 Constraints

1. SOLD + T^out + W + H + A⁻ ≤ S^{open} + R⁺ + T^in + REL (no negative state)
2. SOLD_{b,t} > 0 only if last_sellable_day_b ≥ t
3. W_{b,t} = S remaining after issue if last_sellable_day_b = t, else 0
4. REL only if last_sellable_day_b ≥ t and a named approver is recorded; REJ requires a named approver
5. Σ_b SOLD_{b,t} = min(D_t, Σ_b eligible S_{b,t}); lost units U_t = D_t − Σ_b SOLD_{b,t} (lost, not deferred; not inventory)

**Lot invariant (tested every day for every lot):**

  R⁺ + R⁻ + ΣT^in + ΣA⁺ = ΣSOLD + ΣT^out + ΣW + ΣREJ + ΣA⁻ + S^{close} + Q^{close}

### 3.4 Rules

- **Event order:** receipt → eligibility gate → issue → expiry → replenishment decision → ageing. Robustness variant: pull lots at the start of their last sellable day.
- **Issuing:** sort sellable, in-date lots by a unique key. FEFO uses (last_sellable_day, receipt_day, receipt_seq, lot_id); FIFO uses (receipt_day, receipt_seq, lot_id). For the lot at position r: issued_r = min(S_r, (D − Σ_{j<r} issued_j)⁺). Customer picking share p takes the freshest lots first for a fraction p of demand (scenario grid).
- **A⁻ convention:** remove units in issuing order (documented convention).
- **A⁺ attribution:** create a synthetic lot that copies the earliest last-sellable-day and unit cost among the SKU's open lots, and route it to Hold.

### 3.5 Financial ledger

- **Cost identity (tested every run):**
  Σ_b c_b·S^{open}_{b,0} + Σ_b c_b·(R⁺+R⁻) + Σ_b c_b·A⁺ = COGS + Write-off + Reject@cost + Σ_b c_b·A⁻ + Σ_b c_b·(S^{close}+Q^{close})_{b,T}
  - COGS = Σ c_b·SOLD
  - Write-off = Σ c_b·W
  - Reject@cost = Σ c_b·REJ
- **Contribution (the only commercial objective):**
  Contribution = Revenue − COGS − Write-off − Reject@cost − Disposal − Holding − Logistics
  - Revenue = Σ price·SOLD
  - Disposal = d·(ΣW + ΣREJ)
  - Holding = h·Σ_t Σ_b c_b·(S+Q)^{close}_{b,t}
- **Memo only (never deducted):** lost-sales margin Σ(p − c)·U, and markdown revenue reduction (markdown is out of the MVP).
- **Procurement:** ordered, received and paid quantities are kept separately. Only received units enter the identity.
- **Terminal stock** is carried at cost and reported. It is never a cost and never waste.
- **The withdrawn Revision 01 cost function** (c·q + w·W with w ∋ c) double-counts. AT-07 shows an over-statement of exactly wasted units × c: AED 120 in the FIFO worked case, AED 0 under FEFO.

### 3.6 Metric definitions

All metrics are measured over the window after the 42-day warm-up.

| Metric | Numerator | Denominator | Unit |
|---|---|---|---|
| Waste rate (primary) | ΣW | S^{open} at window start + ΣR | % units |
| Unit fill rate | ΣSOLD | ΣD | % units |
| Lost units | ΣU | — | units |
| Remaining life at sale | Σ_sold (last_sellable_day − t + 1) | ΣSOLD | days |
| Contribution | §3.5 | — | AED |
| Cap overrides | count of CAP_OVERRIDE orders | orders | count, % |
| Pack/MOQ-attributed waste | waste from override units (§4.3) | ΣW | % |

---

## 4. Case-pack and MOQ conflicts with the freshness cap: rule R-CP (frozen)

### 4.1 The conflict

The freshness cap can ask for less than one case pack or less than the MOQ. Revision 02 rounded up anyway, so its cap was decorative: in the workbook, a 2-day incoming lot gave cap 10.24, rounded up to 12 and flagged as a breach. On the other hand, always rounding down can starve a store.

### 4.2 The rule

Feasible quantities are F = {0} ∪ {n·CP : n·CP ≥ MOQ}. Define q_hi = min{f ∈ F : f ≥ q_raw} and q_lo = max{f ∈ F : f ≤ q_raw}.

1. If q_raw ≤ 0, order 0 (`NO_NEED`).
2. **Uncapped policies (P0, P1, P2a):** order q_hi (`PACK_ROUND_UP` / `MOQ_ROUND_UP`). This is standard service-first practice and is the baseline's behaviour.
3. **Capped policies (P2b, P3):**
   - If q_hi ≤ Cap + τ·CP with τ = 0.5, order q_hi (`WITHIN_CAP` / `WITHIN_CAP_TOLERANCE`). This is round-to-nearest-pack when the cap binds.
   - Else, if q_lo > 0, order q_lo (`ROUNDED_DOWN_BY_CAP`).
   - Else, if projected sellable stock at the new lot's arrival is below 1.0 × that day's mean demand (cover floor, ASSUMED), order q_hi (`CAP_OVERRIDE_FOR_AVAILABILITY`).
   - Else, order 0 (`DEFERRED_BY_CAP`).

τ and the cover floor are fixed, not tuned, so the capped policies get no extra tuning knobs (equal tuning budget).

### 4.3 Attribution

Units ordered above the cap under an override are tagged. Waste later drawn from those units is attributed to **"MOQ / case-pack"** in Waste Anatomy, so a supplier constraint is never blamed on forecasting.

### 4.4 Worked cases

All cases are HYPOTHETICAL inputs, computed in the rev03 workbook by LibreOffice and independently by `round_order()`. They agree in all six.

| Incoming lot life | MOQ | Stock ahead at arrival | Cap | q_raw | R-CP order | Reason |
|---|---|---|---|---|---|---|
| 3 days | 0 | 69.76 | 50.24 | 45.24 | 48 | WITHIN_CAP |
| 2 days | 0 | 69.76 | 10.24 | 10.24 | 12 | WITHIN_CAP_TOLERANCE |
| 2 days | 24 | 69.76 | 10.24 | 10.24 | 0 | DEFERRED_BY_CAP |
| 2 days | 96 | 69.76 | 10.24 | 10.24 | 0 | DEFERRED_BY_CAP |
| 2 days | 96 | 0.00 | 80.00 | 80.00 | 96 | CAP_OVERRIDE_FOR_AVAILABILITY |
| 2 days | 24 | 0.00 | 80.00 | 80.00 | 84 | WITHIN_CAP_TOLERANCE |

On the same base position, P0 orders 36 and P2a orders 48. Properties tested across 300 random cases:
- every result is feasible;
- capped results stay within cap + 0.5 CP unless the order is an override;
- uncapped policies never under-order.

---

## 5. Frozen policies and evaluation methodology

Hashes (SHA-256) are in `config/FROZEN_HASHES.txt`. `freeze_check.py` exits 2 if either file changes.

| File | SHA-256 |
|---|---|
| `policies_frozen_v1.json` | `03de17e42a3cd5d0445ae2299665ebaf23c8dc682190170861cedd25a8d7afa8` |
| `experiment_frozen_v1.json` | `6170404252bd31eb996b17c0cc625c32686e1dacbd007f335d7490fcd655d597` |

### 5.1 The five policies

Everything not listed is identical across policies: FEFO issuing, the same order-up-to formula S = μ(R+E[L]) + z_α·σ_RL, R = 1 day, position = sellable on hand + pipeline, the same demand, lead-time and remaining-life draws per seed.

| ID | Forecast input | Position adjustment | Cap | Rounding |
|---|---|---|---|---|
| P0 Competent baseline | Raw observed (censored) sales, DOW mean over 28 days | none | none | R-CP uncapped |
| P1 Demand-adjusted | M2-v2 stockout-time-adjusted sales (W_min 0.35; pooled fallback; availability windows) | none | none | R-CP uncapped |
| P2a Outdating-adjusted | Raw sales | + expected outdating before arrival (cohort projection, 200 internal paths, separate RNG stream) | none | R-CP uncapped |
| P2b Freshness-constrained | Raw sales | as P2a | E[demand over new lot's life] − E[stock issued ahead of it] | R-CP capped |
| P3 Combined | as P1 | as P2a | as P2b | R-CP capped |

FIFO is a teaching benchmark only (AT-01/AT-02). No policy is described as optimal.

### 5.2 Evaluation protocol

- **Network:** 3 stores (scale 1.0 / 0.6 / 1.4) × 6 SKUs. DC as a controlled source. All parameters ASSUMED (§6.1).
- **Horizon:** 42-day warm-up (2 × the longest remaining life at receipt, 21 days) + 91-day measurement window.
- **Seeds:**
  - calibration 1–30;
  - holdout 1001–1100;
  - stress 1001–1050;
  - common random numbers across policies;
  - bootstrap seed 20261127.
- **Calibration (the only tuning):** for each policy × SKU × store, the smallest α on the grid 0.500:0.005:0.995 whose mean achieved fill on calibration seeds is ≥ target, with targets 0.90 / **0.95** / 0.98. The grid is identical for every policy. α is frozen before the holdout is opened.
- **Headline:** paired per-seed differences against P0 at matched achieved fill 0.95, per SKU-store (18 cells) and network. Secondary: holdout frontier interpolation at matched fill and at matched waste.
- **Statistics:** 95% percentile bootstrap over seeds with 10,000 resamples. Holm correction across the confirmatory family {H2, H4, H6}. Practical thresholds: 1.0 percentage point of waste rate; 1.0% of contribution.
- **Stress scenarios (fixed parameters, all policies):**
  - demand ±30% step;
  - supplier delay;
  - remaining life at receipt −1 and −2 days;
  - inventory record error;
  - doubled MOQ;
  - storage cap;
  - high customer picking;
  - transport disruption;
  - shelf-life misinformation.
- **Sensitivities:** customer picking p ∈ {0, 0.3, 0.6}; NB dispersion ∈ {Poisson, 10, 3}; demand-dependent intraday shift ∈ {0 h, 2 h}; flat vs FRN-derived shapes; event-order variant.
- **No retuning after the holdout is opened.** Any revision is labelled EXPLORATORY and re-run on new seeds 2001–2100.
- **Every hypothesis is reported whatever the outcome.**

---

## 6. Final registers

### 6.1 Assumptions register (all frozen in `policies_frozen_v1.json`)

| ID | Assumption | Value | Risk | Validation |
|---|---|---|---|---|
| A01 | FRN shapes transfer to a UAE simulation | DOW and intraday shapes only | High | Flat-shape sensitivity |
| A02 | Intraday profile transfers across availability | — | High | Random vs demand-dependent censoring; 2 h shift scenario |
| A03 | Remaining life at receipt | strawberries 3–5 d; milk 6–8; salad 3–5; yoghurt 14–21; tomatoes 5–7 (quality life); bread 1 | High | Practitioner review; −1/−2 day stress |
| A04 | Mean daily demand per SKU (store scale 1.0) | 30 / 60 / 25 / 40 / 50 / 45 units | High | Results reported as ratios as well as units |
| A05 | Demand CV | 0.45 / 0.25 / 0.40 / 0.30 / 0.35 / 0.30 | Medium | Dispersion grid |
| A06 | Prices and costs (AED) | 15/9; 6.5/4.6; 9/5.4; 4/2.6; 7/4.2; 5/3 | High | Ranges; ratio reporting |
| A07 | Case packs and MOQ | CP 8/12/6/12/5/10; MOQ 0/24/0/24/0/0 | Medium | Practitioner review; doubled-MOQ stress |
| A08 | Lead time | 1–2 days per SKU distribution | Medium | Supplier-delay stress |
| A09 | Customer picking share | 0.3 primary; grid 0/0.3/0.6 | High | Grid (no calibration possible) |
| A10 | Lost demand not deferred, no substitution | — | Medium | 20% substitution sensitivity |
| A11 | DC supply unconstrained except lead time and life | — | High | Scope statement on every waste result |
| A12 | Disposal cost / holding rate | AED 0.30/unit; 0.05% of cost per day | Low | Sweep |
| A13 | M2-v2 fallback threshold | W_min 0.35 | Medium | 0.2–0.5 sweep |
| A14 | R-CP tolerance and cover floor | τ 0.5 pack; 1.0 day | Medium | Report override counts |
| A15 | Gate thresholds | §2.2 | Medium | Logged decision required to change |
| A16 | Practical significance | 1.0 pp waste; 1.0% contribution | Medium | Stated in advance |

### 6.2 Hypotheses register (pre-registered; no results exist yet)

| ID | Type | Statement | Test and decision rule |
|---|---|---|---|
| H1 | Control | FIFO = FEFO when receipts arrive in expiry order; FEFO waste ≤ FIFO when they do not | Deterministic AT-01/AT-02 (passed in the reference oracle) and simulator replication |
| H2 | Confirmatory | At matched fill 0.95, P2b has a lower waste rate than P0 | Network paired difference ≤ −1.0 pp with Holm-adjusted 95% CI excluding 0. Report the count of 18 SKU-store cells in each direction |
| H3 | Mechanism | P2a orders more than P0 on days with expected outdating > 0 | Descriptive share of days; any contrary days listed |
| H4 | Confirmatory, two-sided | At matched fill 0.95, P1 changes waste vs P0, with a smaller benefit under the 2 h demand-dependent shift | Holm-adjusted CI per shift level; the sign is not presumed |
| H5 | Decision Gap | Forecast accuracy ranking ≠ contribution ranking across policies × SKUs | Spearman ρ with bootstrap CI; ρ < 1 counts as support |
| H6 | Confirmatory, two-sided | P3 vs P2b contribution at matched fill | Holm-adjusted CI; interaction reported either way |
| H7 | Stress | P2b's waste advantage over P2a grows as remaining life at receipt shrinks | Trend across 0 / −1 / −2 days; descriptive |

### 6.3 Decision register

| ID | Decision | Status |
|---|---|---|
| BIS-D01 | Age-structured perishable inventory as primary scope | Adopted |
| BIS-D02 | Hidden demand as supporting layer (M2-v2 only) | Adopted |
| BIS-D03 | FreshRetailNet-50K as real-data anchor | **Conditional on all 18 gates passing** |
| BIS-D04 | Freshness Clock as signature interaction | Adopted |
| BIS-D05 | Matched-service Waste–Availability Frontier, per SKU-store | Adopted |
| BIS-D06 | Competent FEFO baseline P0, α calibrated to achieved fill | Adopted |
| BIS-D07 | Two-layer demand model; no count likelihood on FRN | Adopted; confirm with the non-integer share output |
| BIS-D08 | Single contribution objective; Rev 01 cost function withdrawn | Adopted; AT-07 |
| BIS-D09 | Markdown out of MVP | Adopted |
| BIS-D10 | Excel workbook as core deliverable | rev03 delivered; Akash's rebuild pending |
| BIS-D11 | No RL, no model bake-off, KM deferred, GenAI decision test dropped | Adopted |
| BIS-D12 | Fresh Intelligence art direction; six workspaces | **Preserved unchanged (§7)** |
| BIS-D13 | Conservative demonstration eligibility constraints | Mandatory boundary |
| BIS-D14 | **Development authorisation** | **PENDING — explicit approval from Akash required** |
| BIS-D15 | Five policies P0, P1, P2a, P2b, P3 | Frozen (hash) |
| BIS-D16 | DC = controlled supply source in v1 | Adopted |
| BIS-D17 | Hourly simulated demand with demand-dependent profile shift | Adopted |
| BIS-D18 | A⁺ → earliest-expiry synthetic lot in Hold | Adopted; AT-05 |
| BIS-D19 | v3 acceptance gates are mandatory; exit 2 blocks development | Adopted |
| BIS-D20 | R-CP order-rounding rule (τ 0.5, cover floor 1 day) | Frozen; AT-08 |
| BIS-D21 | Frozen configs locked by SHA-256 | Adopted |
| BIS-D22 | Warm-up 42 days, measurement 91 days | Frozen |
| BIS-D23 | 30 calibration / 100 holdout seeds; Holm across H2, H4, H6 | Frozen |
| BIS-D24 | `reference_ledger.py` is the acceptance oracle the simulator must match on AT-01…AT-08 | Adopted |

### 6.4 Unresolved-issues register

| ID | Issue | Severity | Status | Owner / next action |
|---|---|---|---|---|
| BIS-U01 | Full FreshRetailNet-50K inspection | Critical | **Open: cannot run here** | Akash runs README steps 3–6 |
| BIS-U08 | In-force UAE date-marking text | High | Open | Read ADAFSA CoP 5/2019; obtain GSO 150-1/150-2 |
| BIS-U09 | Practitioner validation of A03–A08 | High | Open | ≥2 conversations; record outcomes honestly |
| BIS-U11 | Independent Excel reproduction | High | Open | Akash rebuilds `FEFO_Ledger` from a blank sheet |
| BIS-U12 | Final product and design approval | Pending | Open | Akash |
| BIS-U14 | Scope split with The Last Dose in writing | Medium | Open | Akash |
| BIS-U15 | Real FRN file layout and column types | High | Open | Untested against real files; G04/G05 will report any mismatch |
| BIS-U16 | All SKU parameters are assumptions | High | Open | Tied to BIS-U09 |
| BIS-U17 | macOS commands not executed on macOS | Medium | Open | First run on Akash's Mac |
| BIS-U18 | Workbook values computed by LibreOffice, not Excel | Low | Open | Confirm in Excel (AT-09 re-check) |
| BIS-U19 | The "latest independent audit" document was not supplied | Medium | Open | Supply it if it contains defects beyond §2.1 |
| BIS-U02, U03, U04, U05, U06, U07, U10, U13 | Brief, script, likelihood, double count, ledger, DC boundary, service matching, circularity | — | Closed in design and tests | — |

---

## 7. Fresh Intelligence art direction and six-workspace structure (preserved unchanged)

**Art direction:** Botanical Pop × Commercial Intelligence. Nothing in this package alters it.

### 7.1 Palette

| Colour | Hex | Directional share |
|---|---|---|
| Deep Forest | `#173F2B` | 35% |
| Cotton White | `#FAFBF5` | 30% |
| Electric Lime | `#D9F36A` | 20%, accent and fill only, never text on light |
| Buttercream | `#FFF4C9` | 10% |
| Apricot | `#F9A65A` | 5% |
| Botanical Slate | `#52615B` | — |

Accessible inks carried from Revision 01 contrast work: Lime Ink `#4F6B00`, Apricot Ink `#9A4A00`, Spoiled Red `#A3271F`, At-Risk Amber `#8A5A00`, Fresh Green `#2E7D46`. Deep Forest and Slate are never adjacent data categories (1.81:1).

### 7.2 Type and design language

- **Type:** Bricolage Grotesque (display) and Plus Jakarta Sans (body and data), with `font-variant-numeric: tabular-nums` on tables, KPIs and axes. Fonts are self-hosted and subset (~80 KB).
- **Design language:**
  - organic compositions and generous curves;
  - product-led navigation;
  - modern botanical illustration that carries information;
  - batch-level visualisations and purposeful time-based interaction;
  - light analytical surfaces with expressive forest-and-lime editorial moments.
- **Avoid:**
  - aerospace blueprint, iridescent purple AI, industrial orange maritime and burgundy pharmaceutical styling;
  - generic sustainability dashboards and ecommerce carts;
  - excessive gradients, cartoonish environmental imagery and decorative leaves;
  - repeated dashboard templates.

### 7.3 Status and safety semantics

Every status uses icon + pattern + label, never colour alone. **Green never means safe or eligible.** Eligibility language is "conservative demonstration constraint", never "safe". Ageing illustrations are labelled illustrative, not quality assessment.

### 7.4 Accessibility

WCAG 2.2 AA:
- targets ≥ 24×24 px;
- visible, unobscured focus;
- full keyboard operation;
- `prefers-reduced-motion` honoured (the Freshness Clock steps instead of animating).

### 7.5 The six workspaces (no additions before these are complete and defensible)

| # | Workspace | Purpose |
|---|---|---|
| 1 | Exhibition | Opening frame: Store A vs Store B, same count, different life, different decision. 60-second recruiter path |
| 2 | Stockout Hours | REAL FRN observations (only after the gates pass), clearly labelled China / online grocery / normalised |
| 3 | Freshness Clock (signature) | Lots ageing, FEFO consumption, receipts, expiry; FEFO vs FIFO; place vs withhold an order |
| 4 | Planning Studio | P0 vs P2a vs P2b decisions with the R-CP reason code; must show both "order more" and "order less" cases |
| 5 | Waste–Availability Frontier | Matched-service comparison per SKU-store with paired CIs; negative results shown |
| 6 | Research & Evidence | Sources, registers, gates report, hashes, limitations |

---

## 8. Checks that could not be executed

| Check | Why not | What closes it |
|---|---|---|
| Any gate on the real FreshRetailNet-50K files | Hugging Face blocked from this environment (HTTP 403, re-tested 27 Nov 2026) | Akash runs `frn_inspect_v3.py run --revision <sha>` |
| Live Hub manifest retrieval and LFS hash comparison | Same | Same run; logic is unit-tested with a fake API object |
| Real file layout, column types, date encoding | Same | G04/G05/G18 on the real run |
| macOS command sequence | No Mac available | First run on Akash's MacBook Air (M4) |
| Excel-native recalculation of the workbook | LibreOffice used | Open in Excel; Checks sheet all TRUE |
| Any simulation result for H2–H7 | Simulator deliberately not built (stop condition) | After BIS-D14 |
| Practitioner confirmation of any assumption | None obtained; none invented | BIS-U09 |

---

## 9. Conditions for requesting development authorisation (BIS-D14)

1. `pytest` shows 562 passed and `freeze_check.py` passes on Akash's Mac.
2. `frn_inspect_v3.py` full run with a pinned SHA **exits 0**, or every failed gate has a logged decision accepted in review. The reports and evidence hashes are committed.
3. The validation results are reviewed, by the independent reviewer if available.
4. Akash rebuilds the FEFO ledger in Excel and reproduces AT-01 and AT-02.
5. UAE date-marking sources are read and recorded as binding vs guidance.
6. At least two practitioner contacts are requested, with outcomes recorded (including no reply).
7. The scope split with The Last Dose is agreed in writing.
8. **Akash states explicitly that development is authorised.**

Until all eight hold, the correct next action is validation, not code.

*This package is AI-generated engineering work. It is not professional, practitioner, regulatory or independent validation.*
