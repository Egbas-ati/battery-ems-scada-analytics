from __future__ import annotations
import re, sqlite3
from pathlib import Path
import pandas as pd
from .config import STRATEGIES, SiteConfig
from .analytics import daily_kpis

ROOT=Path(__file__).resolve().parents[2]
TELEMETRY_COLUMNS=["timestamp","date_key","strategy","ems_mode","irradiance_w_m2","ambient_temp_c",
"solar_mw","auxiliary_load_mw","battery_power_mw","charge_mw","discharge_mw","soc_pct","soh_pct",
"export_mw","import_mw","curtailment_mw","reserve_ready_mw","grid_price_gbp_mwh",
"carbon_intensity_g_kwh","inverter_availability","container_temp_c","energy_revenue_gbp",
"reserve_revenue_gbp","degradation_cost_gbp","net_value_gbp","throughput_mwh",
"data_quality_flag","alarm_code","alarm_severity"]

def parse_named_queries(path=None):
    text=(Path(path) if path else ROOT/"sql/queries.sql").read_text()
    parts=re.split(r"-- name:\s*(\S+)\s*\n",text)
    return {parts[i]:parts[i+1].strip().rstrip(";") for i in range(1,len(parts),2)}

def build_database(db_path, telemetry, alarms, health, cfg=SiteConfig()):
    db_path=Path(db_path); db_path.parent.mkdir(parents=True,exist_ok=True)
    if db_path.exists(): db_path.unlink()
    con=sqlite3.connect(db_path)
    con.executescript((ROOT/"sql/schema.sql").read_text())
    dates=pd.to_datetime(telemetry.timestamp).dt.normalize().drop_duplicates().sort_values()
    dim_date=pd.DataFrame({"date_key":[int(d.strftime("%Y%m%d")) for d in dates],
        "date":[str(d.date()) for d in dates],"year":dates.dt.year,"month":dates.dt.month,
        "day":dates.dt.day,"weekday_name":dates.dt.day_name(),"is_weekend":(dates.dt.dayofweek>=5).astype(int)})
    dim_date.to_sql("dim_date",con,index=False,if_exists="append")
    pd.DataFrame([{"strategy":k,"strategy_name":v,"description":v} for k,v in STRATEGIES.items()]).to_sql("dim_strategy",con,index=False,if_exists="append")
    assets=[{"asset_id":f"BESS-C{i:02d}","asset_type":"battery_container","site_name":"Synthetic UK Solar + BESS Site",
             "rated_power_mw":cfg.battery_power_mw/cfg.containers,"rated_energy_mwh":cfg.battery_energy_mwh/cfg.containers} for i in range(1,cfg.containers+1)]
    assets += [{"asset_id":"PCS-02","asset_type":"power_conversion_system","site_name":"Synthetic UK Solar + BESS Site","rated_power_mw":cfg.battery_power_mw,"rated_energy_mwh":None},
               {"asset_id":"BESS-01","asset_type":"battery_system","site_name":"Synthetic UK Solar + BESS Site","rated_power_mw":cfg.battery_power_mw,"rated_energy_mwh":cfg.battery_energy_mwh}]
    pd.DataFrame(assets).to_sql("dim_asset",con,index=False,if_exists="append")
    staging=telemetry[["timestamp","strategy","solar_mw","battery_power_mw","soc_pct","export_mw","import_mw","grid_price_gbp_mwh","data_quality_flag","alarm_code"]].copy()
    staging["timestamp"]=staging.timestamp.astype(str); staging.to_sql("staging_telemetry",con,index=False,if_exists="append")
    fact=telemetry.copy(); fact["date_key"]=pd.to_datetime(fact.timestamp).dt.strftime("%Y%m%d").astype(int)
    fact["timestamp"]=fact.timestamp.astype(str)
    fact[TELEMETRY_COLUMNS].to_sql("fact_telemetry",con,index=False,if_exists="append")
    daily=daily_kpis(telemetry,cfg); daily["date"]=daily.date.astype(str)
    daily.to_sql("fact_daily_kpi",con,index=False,if_exists="append")
    a=alarms.copy();
    for c in ("start_time","end_time"): a[c]=a[c].astype(str)
    a.to_sql("fact_alarm",con,index=False,if_exists="append")
    h=health.copy(); h["date"]=h.date.astype(str); h.to_sql("fact_asset_health",con,index=False,if_exists="append")
    con.commit(); return con

def qa_checks(con):
    checks={}
    for name,sql in {
      "telemetry_rows":"SELECT COUNT(*) FROM fact_telemetry",
      "daily_rows":"SELECT COUNT(*) FROM fact_daily_kpi",
      "alarm_events":"SELECT COUNT(*) FROM fact_alarm",
      "soc_out_of_bounds":"SELECT COUNT(*) FROM fact_telemetry WHERE soc_pct<10 OR soc_pct>90",
      "export_limit_breaches":"SELECT COUNT(*) FROM fact_telemetry WHERE export_mw>8.001",
      "missing_strategy":"SELECT COUNT(*) FROM fact_telemetry WHERE strategy IS NULL OR strategy=''",
      "duplicate_daily_keys":"SELECT COUNT(*) FROM (SELECT date,strategy,COUNT(*) c FROM fact_daily_kpi GROUP BY date,strategy HAVING c>1)",
    }.items(): checks[name]=int(con.execute(sql).fetchone()[0])
    checks["passed"]=checks["soc_out_of_bounds"]==0 and checks["export_limit_breaches"]==0 and checks["missing_strategy"]==0 and checks["duplicate_daily_keys"]==0
    return checks

def run_query(con,name):
    queries=parse_named_queries()
    if name not in queries: raise KeyError(name)
    return pd.read_sql_query(queries[name],con)
