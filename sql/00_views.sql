-- Views over the Parquet tables written by `./bis sql` (path substituted at run time).
-- run_records: one row per (task, seed) from calibration / holdout / stress. All values SIMULATED (fictional network).
CREATE OR REPLACE VIEW run_records AS SELECT * FROM read_parquet('${TABLES}/run_records.parquet');
-- lots: every inventory lot in the exported decision traces (first holdout seed, primary target).
CREATE OR REPLACE VIEW lots AS SELECT * FROM read_parquet('${TABLES}/lots.parquet');
-- lot_events: auditable movement history (RECEIVED_*, SOLD, EXPIRED, EXPIRED_IN_HOLD, COUNT_ADJUST_*, ...).
CREATE OR REPLACE VIEW lot_events AS SELECT * FROM read_parquet('${TABLES}/lot_events.parquet');
-- daily: day-level latent demand, observed sales, lost units, M2-v2 estimate.
CREATE OR REPLACE VIEW daily AS SELECT * FROM read_parquet('${TABLES}/daily.parquet');
-- decisions: every replenishment decision with standard / age-adjusted proposals and the R-CP reason code.
CREATE OR REPLACE VIEW decisions AS SELECT * FROM read_parquet('${TABLES}/decisions.parquet');
