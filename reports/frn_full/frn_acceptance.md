# FreshRetailNet-50K acceptance report (frn_inspect_v3)

- **Overall: PASS**  ·  scope: FULL
- Revision: `c374e85975c82816c495acfa904cc55ab14a47d3`  ·  licence: cc-by-4.0
- Generated (UTC): 2026-11-27T15:07:23Z  ·  script v3.0.0 sha256 `3f174d44e2a591ea…`

## Mandatory gates

| Gate | Criterion | Result |
|---|---|---|
| G01_SNAPSHOT_VERIFIED | manifest complete; every file present with matching size and sha256; no extra files | PASS |
| G02_REVISION_PINNED | revision is a 40-hex commit SHA | PASS |
| G03_FULL_SCOPE | all manifest files inspected (no --max-files) | PASS |
| G04_SCHEMA | all required columns present in every file with identical types across files | PASS |
| G05_SPLITS_PRESENT | exactly train and eval splits identified; no unclassified parquet files | PASS |
| G06_KEYS_UNIQUE | 0 duplicate store–product–date keys | PASS |
| G07_NO_SPLIT_KEY_OVERLAP | 0 store–product–date keys present in both splits | PASS |
| G08_TEMPORAL_ORDER | max(train dt) < min(eval dt) | PASS |
| G09_NO_COLD_START | eval-only series ≤ 0.1% of eval series | PASS |
| G10_ROW_VALIDITY | rows excluded from analysis ≤ 0.1% of rows (per split) | PASS |
| G11_NO_NONFINITE_REQUIRED | 0 NaN/±inf values in required numeric fields | PASS |
| G12_FLAGS_BINARY | 0 stock-status cells outside {0,1} | PASS |
| G13_HOURLY_DAILY_RECON | hourly-vs-daily sales mismatch ≤ 0.1% of reconcilable rows | PASS |
| G14_STOCKOUT_COUNT_RECON | stock_hour6_22_cnt matches flags under one window definition for ≥ 99.9% of rows | PASS |
| G15_FLAG_POLARITY | P(sale>0 | flag=1) < 0.5 × P(sale>0 | flag=0) | PASS |
| G16_NONNEGATIVE | 0 negative daily or hourly sales | PASS |
| G17_COVERAGE | series with missing days inside their split's calendar ≤ 1% (each split) | PASS |
| G18_KEY_RANGE | store_id and product_id integers in [0, 100000); dt parseable and non-null | PASS |

## Key rates (numerator / denominator)

### train

- rows 4,500,000; analysable 4,500,000; excluded 0
- days with any stockout 06–21: {'numerator': 1992006, 'denominator': 4500000, 'value': 0.442668}
- days fully out of stock 06–21: {'numerator': 181791, 'denominator': 4500000, 'value': 0.040398}
- positive sales | flagged hour: {'numerator': 772426, 'denominator': 26876404, 'value': 0.02873993113066763}
- zero sales | fully available day: {'numerator': 46944, 'denominator': 2507994, 'value': 0.01871774812858404}
- non-integer daily sales: {'numerator': 4036741, 'denominator': 4500000, 'value': 0.8970535555555555}

### eval

- rows 350,000; analysable 350,000; excluded 0
- days with any stockout 06–21: {'numerator': 143438, 'denominator': 350000, 'value': 0.40982285714285716}
- days fully out of stock 06–21: {'numerator': 12541, 'denominator': 350000, 'value': 0.03583142857142857}
- positive sales | flagged hour: {'numerator': 59300, 'denominator': 1913065, 'value': 0.03099737855221856}
- zero sales | fully available day: {'numerator': 3792, 'denominator': 206562, 'value': 0.018357684375635404}
- non-integer daily sales: {'numerator': 312215, 'denominator': 350000, 'value': 0.8920428571428571}

Full machine-readable output: `frn_acceptance.json`.