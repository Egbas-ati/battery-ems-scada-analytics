-- Analyst query library. Each query starts with a -- name: marker used by
-- the Streamlit SQL explorer and automated tests.

-- name: 01_strategy_value_ranking
-- Business question: which EMS strategy creates most net value?
SELECT strategy_name, ROUND(net_value_gbp,2) AS net_value_gbp,
 ROUND(net_value_gbp-(SELECT net_value_gbp FROM vw_strategy_summary WHERE strategy='no_battery'),2)
   AS incremental_value_gbp, ROUND(curtailment_mwh,2) AS curtailment_mwh
FROM vw_strategy_summary ORDER BY net_value_gbp DESC;

-- name: 02_daily_revenue_trend
-- Business question: how does value-stacking revenue vary by day?
SELECT date, ROUND(net_value_gbp,2) AS net_value_gbp,
 ROUND(AVG(net_value_gbp) OVER(ORDER BY date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW),2) AS rolling_7d_avg_gbp
FROM fact_daily_kpi WHERE strategy='value_stack' ORDER BY date;

-- name: 03_best_and_worst_days
-- Business question: which days deserve operational review?
WITH ranked AS (
 SELECT *, RANK() OVER(ORDER BY net_value_gbp DESC) AS best_rank,
 RANK() OVER(ORDER BY net_value_gbp ASC) AS worst_rank
 FROM fact_daily_kpi WHERE strategy='value_stack')
SELECT date,net_value_gbp,solar_mwh,availability_pct,alarm_intervals
FROM ranked WHERE best_rank<=3 OR worst_rank<=3 ORDER BY net_value_gbp DESC;

-- name: 04_alarm_pareto
-- Business question: which alarms consume most operator/maintenance time?
SELECT alarm_code,severity,events,ROUND(total_duration_h,2) AS total_duration_h,
 ROUND(100.0*total_duration_h/SUM(total_duration_h) OVER(),1) AS pct_duration
FROM vw_alarm_summary ORDER BY total_duration_h DESC;

-- name: 05_asset_availability_ranking
-- Business question: which assets are least available?
SELECT asset_id,asset_type,ROUND(avg_availability_pct,2) AS avg_availability_pct,
 ROUND(min_availability_pct,2) AS min_availability_pct,ROUND(max_temp_c,1) AS max_temp_c
FROM vw_asset_health ORDER BY avg_availability_pct ASC;

-- name: 06_soc_limit_exposure
-- Business question: how often does EMS operation hit SOC boundaries?
SELECT strategy,COUNT(*) AS intervals_at_limit,
 ROUND(100.0*COUNT(*)/(SELECT COUNT(*) FROM fact_telemetry t2 WHERE t2.strategy=t.strategy),2) AS pct_intervals
FROM fact_telemetry t WHERE soc_pct<=10.01 OR soc_pct>=89.99
GROUP BY strategy ORDER BY intervals_at_limit DESC;

-- name: 07_price_capture
-- Business question: does the battery charge cheap and discharge expensive?
SELECT strategy,
 ROUND(SUM(CASE WHEN charge_mw>0 THEN grid_price_gbp_mwh*charge_mw END)/NULLIF(SUM(charge_mw),0),2) AS avg_charge_price,
 ROUND(SUM(CASE WHEN discharge_mw>0 THEN grid_price_gbp_mwh*discharge_mw END)/NULLIF(SUM(discharge_mw),0),2) AS avg_discharge_price
FROM fact_telemetry GROUP BY strategy ORDER BY avg_discharge_price DESC;

-- name: 08_curtailment_by_strategy
-- Business question: how much solar curtailment does each strategy avoid?
SELECT strategy_name,ROUND(curtailment_mwh,2) AS curtailment_mwh,
 ROUND((SELECT curtailment_mwh FROM vw_strategy_summary WHERE strategy='no_battery')-curtailment_mwh,2) AS avoided_mwh
FROM vw_strategy_summary ORDER BY curtailment_mwh ASC;

-- name: 09_data_quality_profile
-- Business question: can analysts trust the SCADA feed?
SELECT * FROM vw_data_quality ORDER BY strategy,pct_of_intervals DESC;

-- name: 10_temperature_anomalies
-- Business question: where do container temperatures look abnormal?
SELECT timestamp,strategy,container_temp_c,ambient_temp_c,battery_power_mw,alarm_code
FROM fact_telemetry WHERE strategy='value_stack' AND container_temp_c>=34
ORDER BY container_temp_c DESC LIMIT 50;

-- name: 11_ems_mode_mix
-- Business question: what is the EMS actually doing most of the time?
SELECT ems_mode,COUNT(*) AS intervals,ROUND(COUNT(*)*0.25,2) AS hours,
 ROUND(SUM(net_value_gbp),2) AS net_value_gbp
FROM fact_telemetry WHERE strategy='value_stack'
GROUP BY ems_mode ORDER BY intervals DESC;

-- name: 12_degradation_efficiency
-- Business question: what value is earned per unit of battery throughput?
SELECT strategy_name,ROUND(charged_mwh+discharged_mwh,2) AS throughput_mwh,
 ROUND(degradation_cost_gbp,2) AS degradation_cost_gbp,
 ROUND(net_value_gbp/NULLIF(charged_mwh+discharged_mwh,0),2) AS net_value_per_throughput_mwh
FROM vw_strategy_summary ORDER BY net_value_per_throughput_mwh DESC;

-- name: 13_hourly_dispatch_profile
-- Business question: what does a typical dispatch day look like?
SELECT CAST(strftime('%H',timestamp) AS INTEGER) AS hour,
 ROUND(AVG(solar_mw),2) AS avg_solar_mw,ROUND(AVG(battery_power_mw),2) AS avg_battery_mw,
 ROUND(AVG(soc_pct),1) AS avg_soc_pct,ROUND(AVG(grid_price_gbp_mwh),1) AS avg_price
FROM fact_telemetry WHERE strategy='value_stack' GROUP BY hour ORDER BY hour;

-- name: 14_availability_loss_days
-- Business question: which days combine low availability with high alarms?
SELECT date,availability_pct,alarm_intervals,net_value_gbp,curtailment_mwh
FROM fact_daily_kpi WHERE strategy='value_stack'
ORDER BY availability_pct ASC,alarm_intervals DESC LIMIT 10;

-- name: 15_reserve_readiness
-- Business question: how often is reserve actually available?
SELECT strategy,COUNT(*) AS intervals,ROUND(AVG(reserve_ready_mw),2) AS avg_reserve_ready_mw,
 ROUND(SUM(reserve_revenue_gbp),2) AS reserve_revenue_gbp
FROM fact_telemetry GROUP BY strategy ORDER BY reserve_revenue_gbp DESC;
