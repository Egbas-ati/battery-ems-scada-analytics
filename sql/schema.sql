-- Battery EMS & SCADA Analytics: SQLite implementation.
-- Portability: types are intentionally simple. For PostgreSQL replace
-- INTEGER PRIMARY KEY with BIGINT GENERATED ALWAYS AS IDENTITY where needed;
-- for SQL Server use DATETIME2/DECIMAL and bracket-quote [timestamp] if retained.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS dim_date (
  date_key INTEGER PRIMARY KEY, date TEXT NOT NULL UNIQUE, year INTEGER, month INTEGER,
  day INTEGER, weekday_name TEXT, is_weekend INTEGER
);
CREATE TABLE IF NOT EXISTS dim_strategy (
  strategy TEXT PRIMARY KEY, strategy_name TEXT NOT NULL, description TEXT
);
CREATE TABLE IF NOT EXISTS dim_asset (
  asset_id TEXT PRIMARY KEY, asset_type TEXT NOT NULL, site_name TEXT NOT NULL,
  rated_power_mw REAL, rated_energy_mwh REAL
);
CREATE TABLE IF NOT EXISTS staging_telemetry (
  timestamp TEXT, strategy TEXT, solar_mw REAL, battery_power_mw REAL, soc_pct REAL,
  export_mw REAL, import_mw REAL, grid_price_gbp_mwh REAL, data_quality_flag TEXT,
  alarm_code TEXT, loaded_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS fact_telemetry (
  telemetry_id INTEGER PRIMARY KEY, timestamp TEXT NOT NULL, date_key INTEGER NOT NULL,
  strategy TEXT NOT NULL, ems_mode TEXT, irradiance_w_m2 REAL, ambient_temp_c REAL,
  solar_mw REAL, auxiliary_load_mw REAL, battery_power_mw REAL, charge_mw REAL,
  discharge_mw REAL, soc_pct REAL, soh_pct REAL, export_mw REAL, import_mw REAL,
  curtailment_mw REAL, reserve_ready_mw REAL, grid_price_gbp_mwh REAL,
  carbon_intensity_g_kwh REAL, inverter_availability REAL, container_temp_c REAL,
  energy_revenue_gbp REAL, reserve_revenue_gbp REAL, degradation_cost_gbp REAL,
  net_value_gbp REAL, throughput_mwh REAL, data_quality_flag TEXT, alarm_code TEXT,
  alarm_severity TEXT,
  FOREIGN KEY(date_key) REFERENCES dim_date(date_key),
  FOREIGN KEY(strategy) REFERENCES dim_strategy(strategy)
);
CREATE TABLE IF NOT EXISTS fact_daily_kpi (
  date TEXT NOT NULL, strategy TEXT NOT NULL, strategy_name TEXT, solar_mwh REAL,
  charged_mwh REAL, discharged_mwh REAL, export_mwh REAL, import_mwh REAL,
  curtailment_mwh REAL, peak_export_mw REAL, mean_soc_pct REAL, min_soc_pct REAL,
  max_soc_pct REAL, availability_pct REAL, net_value_gbp REAL,
  reserve_revenue_gbp REAL, degradation_cost_gbp REAL, mean_price_gbp_mwh REAL,
  alarm_intervals INTEGER, data_completeness_pct REAL, round_trip_efficiency_pct REAL,
  PRIMARY KEY(date,strategy), FOREIGN KEY(strategy) REFERENCES dim_strategy(strategy)
);
CREATE TABLE IF NOT EXISTS fact_alarm (
  alarm_id TEXT PRIMARY KEY, asset_id TEXT, alarm_code TEXT, severity TEXT,
  start_time TEXT, end_time TEXT, duration_h REAL, root_cause_category TEXT,
  recommended_action TEXT, status TEXT, maintenance_priority TEXT,
  FOREIGN KEY(asset_id) REFERENCES dim_asset(asset_id)
);
CREATE TABLE IF NOT EXISTS fact_asset_health (
  date TEXT NOT NULL, asset_id TEXT NOT NULL, asset_type TEXT, availability_pct REAL,
  max_temp_c REAL, mean_soc_pct REAL, throughput_mwh REAL, soh_pct REAL,
  alarm_count INTEGER, PRIMARY KEY(date,asset_id),
  FOREIGN KEY(asset_id) REFERENCES dim_asset(asset_id)
);
CREATE INDEX IF NOT EXISTS ix_telemetry_strategy_time ON fact_telemetry(strategy,timestamp);
CREATE INDEX IF NOT EXISTS ix_telemetry_alarm ON fact_telemetry(alarm_code,timestamp);
CREATE INDEX IF NOT EXISTS ix_daily_strategy_date ON fact_daily_kpi(strategy,date);
CREATE INDEX IF NOT EXISTS ix_alarm_start ON fact_alarm(start_time,severity);

CREATE VIEW IF NOT EXISTS vw_daily_kpi AS
SELECT * FROM fact_daily_kpi;
CREATE VIEW IF NOT EXISTS vw_strategy_summary AS
SELECT strategy, strategy_name, COUNT(*) AS days, SUM(solar_mwh) AS solar_mwh,
 SUM(charged_mwh) AS charged_mwh, SUM(discharged_mwh) AS discharged_mwh,
 SUM(export_mwh) AS export_mwh, SUM(import_mwh) AS import_mwh,
 SUM(curtailment_mwh) AS curtailment_mwh, MAX(peak_export_mw) AS peak_export_mw,
 AVG(availability_pct) AS availability_pct, SUM(net_value_gbp) AS net_value_gbp,
 SUM(reserve_revenue_gbp) AS reserve_revenue_gbp,
 SUM(degradation_cost_gbp) AS degradation_cost_gbp,
 AVG(data_completeness_pct) AS data_completeness_pct
FROM fact_daily_kpi GROUP BY strategy,strategy_name;
CREATE VIEW IF NOT EXISTS vw_asset_health AS
SELECT asset_id, asset_type, AVG(availability_pct) AS avg_availability_pct,
 MIN(availability_pct) AS min_availability_pct, MAX(max_temp_c) AS max_temp_c,
 SUM(throughput_mwh) AS throughput_mwh, MIN(soh_pct) AS min_soh_pct,
 SUM(alarm_count) AS alarm_count
FROM fact_asset_health GROUP BY asset_id,asset_type;
CREATE VIEW IF NOT EXISTS vw_alarm_summary AS
SELECT alarm_code, severity, root_cause_category, COUNT(*) AS events,
 SUM(duration_h) AS total_duration_h, AVG(duration_h) AS mean_duration_h,
 MAX(duration_h) AS max_duration_h
FROM fact_alarm GROUP BY alarm_code,severity,root_cause_category;
CREATE VIEW IF NOT EXISTS vw_revenue_daily AS
SELECT date,strategy,net_value_gbp,reserve_revenue_gbp,degradation_cost_gbp,
 net_value_gbp-reserve_revenue_gbp+degradation_cost_gbp AS energy_revenue_gbp
FROM fact_daily_kpi;
CREATE VIEW IF NOT EXISTS vw_data_quality AS
SELECT strategy,data_quality_flag,COUNT(*) AS intervals,
 100.0*COUNT(*)/SUM(COUNT(*)) OVER(PARTITION BY strategy) AS pct_of_intervals
FROM fact_telemetry GROUP BY strategy,data_quality_flag;
