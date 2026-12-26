import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import pandas as pd
from battery_ems.config import SiteConfig,STRATEGIES
from battery_ems.simulation import simulate_all,build_alarm_events,build_asset_health
from battery_ems.analytics import strategy_kpis,daily_kpis,alarm_summary
from battery_ems.reporting import write_excel,write_pdf
ROOT=Path(__file__).resolve().parents[1]; cfg=SiteConfig()
telemetry=simulate_all(cfg); alarms=build_alarm_events(telemetry); health=build_asset_health(telemetry,alarms,cfg)
kpis=strategy_kpis(telemetry,cfg); daily=daily_kpis(telemetry,cfg)
(ROOT/"sample_data/powerbi").mkdir(parents=True,exist_ok=True)
telemetry[telemetry.strategy=="value_stack"].to_csv(ROOT/"sample_data/value_stack_telemetry_30d.csv",index=False)
daily.to_csv(ROOT/"sample_data/daily_kpis.csv",index=False); kpis.to_csv(ROOT/"sample_data/strategy_kpis.csv",index=False)
alarms.to_csv(ROOT/"sample_data/alarm_events.csv",index=False); health.to_csv(ROOT/"sample_data/asset_health_daily.csv",index=False)
# Power BI star-schema exports
dates=pd.to_datetime(telemetry.timestamp).dt.normalize().drop_duplicates().sort_values()
pd.DataFrame({"date_key":[int(d.strftime('%Y%m%d')) for d in dates],"date":[str(d.date()) for d in dates],
 "year":dates.dt.year,"month":dates.dt.month,"month_name":dates.dt.month_name(),"day":dates.dt.day,
 "weekday_name":dates.dt.day_name(),"is_weekend":(dates.dt.dayofweek>=5).astype(int)}).to_csv(ROOT/"sample_data/powerbi/dim_date.csv",index=False)
pd.DataFrame([{"strategy":k,"strategy_name":v} for k,v in STRATEGIES.items()]).to_csv(ROOT/"sample_data/powerbi/dim_strategy.csv",index=False)
assets=sorted(set(health.asset_id)|set(alarms.asset_id))
pd.DataFrame({"asset_id":assets,"asset_type":["battery_container" if x.startswith('BESS-C') else "power_conversion_system" if x.startswith('PCS') else "battery_system" for x in assets]}).to_csv(ROOT/"sample_data/powerbi/dim_asset.csv",index=False)
fact=telemetry[telemetry.strategy=="value_stack"].copy(); fact["date_key"]=pd.to_datetime(fact.timestamp).dt.strftime('%Y%m%d').astype(int)
fact.to_csv(ROOT/"sample_data/powerbi/fact_telemetry.csv",index=False)
daily.to_csv(ROOT/"sample_data/powerbi/fact_daily_kpi.csv",index=False)
alarms.to_csv(ROOT/"sample_data/powerbi/fact_alarm.csv",index=False)
health.to_csv(ROOT/"sample_data/powerbi/fact_asset_health.csv",index=False)
write_excel(Path.home()/"workspace/your_files/battery_ems_scada_report.xlsx",telemetry,alarms,health,cfg)
write_pdf(Path.home()/"workspace/your_files/battery_ems_scada_report.pdf",telemetry,alarms,health,cfg)

def esc(x): return str(x).replace('&','&amp;')
vs=kpis[kpis.strategy=='value_stack'].iloc[0]
# README hero fallback: clean vector site + KPI strip (not a fake screenshot).
svg=f'''<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900" viewBox="0 0 1600 900">
<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#bae6fd"/><stop offset="1" stop-color="#ecfeff"/></linearGradient></defs>
<rect width="1600" height="900" fill="url(#sky)"/><rect y="610" width="1600" height="290" fill="#86a860"/>
<g fill="#1e3a5f" stroke="#93c5fd">{''.join(f'<rect x="{90+i*92}" y="{500+(i%2)*28}" width="82" height="58" transform="skewX(-18)"/>' for i in range(8))}</g>
<g fill="#f8fafc" stroke="#64748b" stroke-width="3">{''.join(f'<rect x="{180+i*210}" y="650" width="180" height="105" rx="8"/><path d="M{205+i*210} 650v105M{300+i*210} 650v105" stroke="#cbd5e1"/>' for i in range(4))}</g>
<rect x="1120" y="585" width="330" height="170" rx="12" fill="#334155"/><rect x="1150" y="620" width="270" height="82" fill="#0f172a"/>
<polyline points="1165,680 1210,650 1255,665 1300,635 1345,655 1400,628" fill="none" stroke="#2dd4bf" stroke-width="6"/>
<text x="80" y="105" font-family="Arial" font-size="58" font-weight="700" fill="#0f172a">Battery EMS &amp; SCADA Analytics</text>
<text x="82" y="155" font-family="Arial" font-size="30" fill="#155e75">UK solar + BESS dispatch • SQL • Power BI-ready reporting</text>
<g font-family="Arial"><rect x="80" y="205" width="330" height="105" rx="14" fill="white" opacity=".92"/><text x="105" y="245" font-size="24" fill="#475569">Incremental value / 30d</text><text x="105" y="290" font-size="42" font-weight="700" fill="#0f766e">£{vs.incremental_value_vs_no_battery_gbp:,.0f}</text>
<rect x="440" y="205" width="330" height="105" rx="14" fill="white" opacity=".92"/><text x="465" y="245" font-size="24" fill="#475569">Discharged</text><text x="465" y="290" font-size="42" font-weight="700" fill="#0369a1">{vs.discharged_mwh:,.1f} MWh</text>
<rect x="800" y="205" width="330" height="105" rx="14" fill="white" opacity=".92"/><text x="825" y="245" font-size="24" fill="#475569">Availability</text><text x="825" y="290" font-size="42" font-weight="700" fill="#7c3aed">{vs.availability_pct:.1f}%</text></g>
<text x="82" y="855" font-family="Arial" font-size="24" fill="white">Synthetic SCADA data — analytics demonstration, not plant control</text></svg>'''
(ROOT/"assets/battery_ems_scada_hero.svg").write_text(svg)
# Results chart SVG
maxv=max(kpis.incremental_value_vs_no_battery_gbp.max(),1); bars=''
for i,r in kpis.iterrows():
    y=130+i*92; w=max(0,r.incremental_value_vs_no_battery_gbp/maxv*760)
    bars+=f'<text x="40" y="{y+28}" font-family="Arial" font-size="24">{esc(r.strategy_name)}</text><rect x="560" y="{y}" width="{w:.0f}" height="42" rx="6" fill="#0f766e"/><text x="{575+w:.0f}" y="{y+29}" font-family="Arial" font-size="24">£{r.incremental_value_vs_no_battery_gbp:,.0f}</text>'
(ROOT/"assets/default_strategy_results.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="760"><rect width="1600" height="760" fill="white"/><text x="40" y="65" font-family="Arial" font-size="40" font-weight="700">Incremental EMS value vs solar-only baseline (30 days)</text>{bars}<text x="40" y="725" font-family="Arial" font-size="22" fill="#64748b">Includes assumed reserve availability revenue and degradation cost. Synthetic prices/data.</text></svg>')
# Power BI dashboard mock/blueprint visual
pages=["Executive Overview","EMS Dispatch","Battery Health","SCADA Alarms","Revenue & Carbon","Data Quality"]
cards=''.join(f'<g><rect x="{70+(i%3)*500}" y="{190+(i//3)*300}" width="450" height="240" rx="18" fill="white" stroke="#cbd5e1"/><text x="{100+(i%3)*500}" y="{245+(i//3)*300}" font-family="Arial" font-size="30" font-weight="700" fill="#0f172a">{p}</text><rect x="{100+(i%3)*500}" y="{280+(i//3)*300}" width="390" height="18" fill="#ccfbf1"/><rect x="{100+(i%3)*500}" y="{320+(i//3)*300}" width="300" height="18" fill="#e0f2fe"/><rect x="{100+(i%3)*500}" y="{360+(i//3)*300}" width="340" height="18" fill="#ede9fe"/></g>' for i,p in enumerate(pages))
(ROOT/"assets/powerbi_dashboard_blueprint.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900"><rect width="1600" height="900" fill="#f1f5f9"/><rect width="1600" height="130" fill="#0f172a"/><text x="70" y="82" font-family="Arial" font-size="44" font-weight="700" fill="white">Power BI Dashboard Blueprint — 6 Pages</text>{cards}<text x="70" y="860" font-family="Arial" font-size="24" fill="#475569">Blueprint/mock visual only; build from supplied CSV star schema + DAX measures.</text></svg>')
print(kpis[["strategy","net_value_gbp","incremental_value_vs_no_battery_gbp"]].to_string(index=False))
print("assets/reports generated")
