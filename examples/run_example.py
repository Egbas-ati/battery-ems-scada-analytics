import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from battery_ems.config import SiteConfig
from battery_ems.simulation import simulate_all,build_alarm_events,build_asset_health
from battery_ems.analytics import strategy_kpis
from battery_ems.database import build_database,qa_checks,run_query

ROOT=Path(__file__).resolve().parents[1]
cfg=SiteConfig(); telemetry=simulate_all(cfg); alarms=build_alarm_events(telemetry); health=build_asset_health(telemetry,alarms,cfg)
kpis=strategy_kpis(telemetry,cfg)
print(kpis[["strategy_name","charged_mwh","discharged_mwh","curtailment_mwh","net_value_gbp","incremental_value_vs_no_battery_gbp"]].to_string(index=False))
con=build_database(ROOT/"battery_ems_demo.db",telemetry,alarms,health,cfg)
print("\nQA checks:",qa_checks(con))
print("\nTop strategy query:\n",run_query(con,"01_strategy_value_ranking").to_string(index=False))
kpis.to_csv(ROOT/"examples/default_strategy_kpis.csv",index=False)
