# Before It Spoils — validation package: macOS run guide

Validation only. This does **not** build the website or the production simulator (BIS-D14 is pending).

Tested on Linux with Python 3.13 in a fresh virtual environment. **These macOS commands have not been run on a Mac**: report any difference you see.

## 0. One-time prerequisites

```bash
python3 --version          # needs 3.10 or newer
# If it is older or missing, install Homebrew Python:
#   /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
#   brew install python@3.12
```

## 1. Unpack and create an isolated environment

```bash
mkdir -p ~/BeforeItSpoils && cd ~/BeforeItSpoils
unzip -o ~/Downloads/before_it_spoils_validation_package.zip
cd bis_validation
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-validation.txt
```

## 2. Run the automated tests (synthetic fixtures only, about 2 seconds)

```bash
python -m pytest -q tests/
python -I freeze_check.py          # must print OK twice and exit 0
```

Expected result: `562 passed`. Any failure means stop and report it. Do not inspect the real dataset with a failing suite.

## 3. Pin the dataset revision

```bash
python -I frn_inspect_v3.py resolve | tee frn_revision.txt
REV="$(cat frn_revision.txt)"; echo "$REV"     # a 40-character commit SHA
```

## 4. Full FreshRetailNet-50K inspection (about 120 MB download; RAM well under 2 GB)

```bash
caffeinate -i python -I frn_inspect_v3.py run --revision "$REV" --out reports/frn_full
echo "exit code: $?"         # 0 = all 18 gates passed, 2 = at least one gate failed, 1 = crash
open reports/frn_full/frn_acceptance.md
```

A synthetic file of 1.02 million rows took about 3 seconds and about 400 MB of RAM in testing. The real dataset is about 4.85 million rows, so expect roughly 15–30 seconds after the download.

## 5. Optional: re-run offline from the verified snapshot

```bash
python -I frn_inspect_v3.py run --local-dir reports/frn_full/data \
  --manifest reports/frn_full/snapshot_manifest.json --out reports/frn_rerun
echo "exit code: $?"
```

## 6. Record the evidence

```bash
shasum -a 256 frn_inspect_v3.py reports/frn_full/frn_acceptance.json reports/frn_full/selected_series.csv \
  | tee reports/frn_full/EVIDENCE_SHA256.txt
```

Send back: `frn_acceptance.md`, `frn_acceptance.json`, `snapshot_manifest.json`, `selected_series.csv`, `EVIDENCE_SHA256.txt` and the terminal output.

## If something goes wrong

| Symptom | Meaning / action |
|---|---|
| `CRASH:` with exit 1 | Script error, not a gate result. Send the full message. |
| `G05_SPLITS_PRESENT` fails with unclassified files | The Hub file layout differs from `train`/`eval` naming. Do not rename files; report the names. |
| `G04_SCHEMA` fails | Column names or types differ from the documented schema. Report `schema_by_file` from the JSON. |
| HTTP 401/403 from the Hub | Dataset access changed. Run `hf auth login` (free account) and retry. |
| Any other gate fails | That is a finding. Do not change thresholds; report it. |

## 7. Excel workbook

Open `before_it_spoils_worked_examples_rev03.xlsx` in Excel. Every value on the `Checks` sheet must read TRUE.

Its cached values were computed with LibreOffice, not Excel, so confirm they are unchanged after Excel recalculates. Then rebuild `FEFO_Ledger` yourself from a blank sheet (condition BIS-U11).
