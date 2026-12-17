# Before It Spoils
**Freshness is a resource. Time is its currency.** — Project 06 of *The Intelligent Chain* (Akash Gajjar)

Age-structured perishable inventory intelligence: lot-level ledger, FEFO, five frozen replenishment policies,
matched-service experiments, real FreshRetailNet-50K demand shapes, Excel + SQL deliverables and a static website.

## Prerequisites (macOS, Apple Silicon)
- Python 3.13 (`brew install python@3.13`) — 3.11+ works
- ~1 GB free disk; internet access to huggingface.co for the dataset step

## Commands, in order
```bash
cd ~/BeforeItSpoils && unzip -o ~/Downloads/before-it-spoils.zip && cd before-it-spoils
./bis setup                 # creates .venv, installs pinned requirements
./bis test                  # validation suite (562) + project tests
./bis smoke-test            # SYNTHETIC end-to-end check (labelled; not research), then ./bis preview
./bis validate              # Stage A
./bis inspect-data          # Stage A: pins revision, runs all 18 gates (exit 0 pass / 2 fail / 1 error)
./bis decisions list        # review DEC-001..DEC-017; accept: ./bis decisions accept DEC-001 --by "Akash Gajjar"
./bis authorize             # Stage B: manual record — never automatic
./bis run-all               # Stage C+D: real-data → calibrate → holdout → stress → analyze → export → build (resumable)
./bis preview               # http://localhost:8000
```
Individual stages: `./bis real-data | calibrate | run-holdout | run-stress-tests | analyze | export | build`.
Interrupted runs resume automatically (completed tasks are checkpointed in `outputs/research/*/tasks/`).
`--quick` on any Stage C command = EXPLORATORY reduced run, labelled, never a substitute for research.
`./bis demo` builds a full SYNTHETIC demonstration site (every screen bannered SYNTHETIC).

## Stop conditions (fail-closed)
- any validation test or frozen-hash failure → stop
- any of the 18 dataset gates fails → stop (resolution needs an APPROVED file in `config/authorization/gate_resolutions/<GATE>.json`)
- no valid `config/authorization/AUTHORIZATION.json`, or evidence changed after authorization → stop
- any pending implementation decision (DEC-001..DEC-017) → research stages stop

## Outputs
| What | Where |
|---|---|
| Dataset evidence | `reports/frn_full/` (frn_acceptance.md/json, snapshot_manifest.json, selected_series.csv, EVIDENCE_SHA256.txt, frn_revision.txt) |
| Train-only profiles | `data/processed/profiles_train.json` |
| Real-data observatory | `outputs/research/real/` |
| Calibration / holdout / stress | `outputs/research/{calibration,holdout,stress}/` (+ `calibrated_params.json`, traces) |
| Analysis (H1–H7, frontier, failures) | `outputs/research/analysis/analysis.json` |
| Excel workbook | `deliverables/before_it_spoils_planning_workbook.xlsx` (Rev-03 reference workbook also in `deliverables/`) |
| SQL results | `reports/sql/research/*.csv` (queries in `sql/`) |
| Decision Gap findings | `outputs/research/decision_gap/` |
| Run manifest | `outputs/research/run_manifest.json` |
| Website (December 2026) | `site_fresh/` → published to GitHub Pages by `.github/workflows/pages.yml` when `main` changes (the earlier `site/` is kept for reference) |

## December 2026 revision (release rc-dec17.1)
Release rc-dec17.1 (17 December 2026) corrects wording and presentation in release rc-dec17. No model, data or result changed.
- Diagnostic checks and the reconciled bread figures: `research/RESEARCH_V2_NOTES.md`.
- Get the code: `git clone https://github.com/akashgajjar07-hue/before-it-spoils.git && cd before-it-spoils`, then `./bis setup` (creates `.venv` with the pinned packages).
- Rebuild the website's data from the saved results: `PYTHONPATH=src .venv/bin/python tools/build_fresh_data.py` (writes `site_fresh/data/fresh.json`; it should be byte-identical to the committed file). The file includes an `all_usable` cross-check for each product, which compares the stores' own 95% settings with all 99 usable settings tested rather than the 22 shown on the site.
- View the site locally: `cd site_fresh && python3 -m http.server 8000`, then open http://localhost:8000.
- Run the tests: `PYTHONPATH=src .venv/bin/python -m pytest -q`.
- Rollback points: tags `rc-dec17` (the release this one corrects), `rc-dec16-master` (earlier release candidate) and `v1-nov27` (original site).
- Credits and AI assistance are stated on the site's Evidence Room page (`site_fresh/evidence.html#credits`): the research direction and decisions are Akash Gajjar's; Claude (Anthropic) carried out the December revision, its website and its SVG illustrations; ChatGPT was used for planning and review.

## Runtime estimate (not measured on a Mac)
Full calibration grid ≈ 270,000 store-SKU runs at ~0.05–0.1 s each ≈ 5–8 CPU-hours → roughly 45–90 min with 8 workers.

## Decisions you must make (config/decisions/)
Two are genuine contradictions in the frozen package: **DEC-004** (SKU CV vs dispersion k=10) and **DEC-017**
(protection period R+E[L] vs end-of-day ordering timing — as written, the baseline overstocks 1-day bread).
The others fix unspecified details. DEC-007 and DEC-015 are mandated by the brief.

## Provenance
REAL · DERIVED · ASSUMED · SIMULATED · SYNTHETIC · HYPOTHETICAL · EXPLORATORY labels appear on every artefact.
Simulated outcomes describe a fictional Abu Dhabi network — never a real retailer. Eligibility rules are conservative
demonstration constraints, not food-safety determinations. Fonts: SIL OFL 1.1. Code: MIT.
