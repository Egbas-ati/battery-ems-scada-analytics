"""ETL: generate synthetic SCADA data, load SQLite star schema, run QA."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from battery_ems.config import SiteConfig
from battery_ems.simulation import simulate_all,build_alarm_events,build_asset_health
from battery_ems.database import build_database,qa_checks,parse_named_queries,run_query
ROOT=Path(__file__).resolve().parents[1]
cfg=SiteConfig(); telemetry=simulate_all(cfg); alarms=build_alarm_events(telemetry); health=build_asset_health(telemetry,alarms,cfg)
con=build_database(ROOT/"battery_ems_demo.db",telemetry,alarms,health,cfg)
print("Loaded",ROOT/"battery_ems_demo.db")
print("QA:",qa_checks(con))
for name in parse_named_queries():
    result=run_query(con,name); print(name,len(result),"rows")
