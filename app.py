import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/"src"))
import streamlit as st
from battery_ems.config import SiteConfig,STRATEGIES
from battery_ems.simulation import simulate_all,build_alarm_events,build_asset_health
from battery_ems.analytics import strategy_kpis,daily_kpis,alarm_summary,maintenance_priorities
from battery_ems.database import build_database,parse_named_queries,run_query,qa_checks
from battery_ems.visualisation import dispatch_chart,price_soc_chart,strategy_value_chart,soc_heatmap,alarm_chart

st.set_page_config(page_title="Battery EMS & SCADA Analytics",layout="wide")
ROOT=Path(__file__).parent

@st.cache_data
def load_data(days,seed):
    cfg=SiteConfig(days=days,seed=seed)
    telemetry=simulate_all(cfg); alarms=build_alarm_events(telemetry); health=build_asset_health(telemetry,alarms,cfg)
    return cfg,telemetry,alarms,health

st.title("Battery EMS & SCADA Analytics for Renewable Energy")
st.caption("Synthetic UK solar + BESS site • EMS dispatch • SCADA alarms • SQL • Power BI-ready model")
st.warning("Synthetic data only. Not connected to real plant and not a control, protection or safety system.")
hero=ROOT/"assets/battery_ems_scada_hero.jpg"
if not hero.exists(): hero=ROOT/"assets/battery_ems_scada_hero.svg"
if hero.exists(): st.image(str(hero),caption="Illustrative photorealistic render of an unbranded UK solar + battery storage site.",use_container_width=True)

with st.sidebar:
    st.header("Scenario")
    days=st.slider("Simulation days",7,90,30)
    seed=st.number_input("Random seed",value=42,step=1)
    strategy=st.selectbox("EMS strategy",list(STRATEGIES),index=5,format_func=lambda x:STRATEGIES[x])
cfg,telemetry,alarms,health=load_data(days,int(seed))
kpis=strategy_kpis(telemetry,cfg); row=kpis[kpis.strategy==strategy].iloc[0]
df=telemetry[telemetry.strategy==strategy]
dates=sorted(df.timestamp.dt.date.unique())
selected=st.slider("Date range",min_value=dates[0],max_value=dates[-1],value=(dates[0],dates[min(6,len(dates)-1)]))
view=df[(df.timestamp.dt.date>=selected[0])&(df.timestamp.dt.date<=selected[1])]

c=st.columns(6)
c[0].metric("Net value",f"£{row.net_value_gbp:,.0f}")
c[1].metric("Incremental value",f"£{row.incremental_value_vs_no_battery_gbp:,.0f}")
c[2].metric("Discharged",f"{row.discharged_mwh:,.1f} MWh")
c[3].metric("Curtailment avoided",f"{row.curtailment_avoided_mwh:,.1f} MWh")
c[4].metric("Availability",f"{row.availability_pct:.1f}%")
c[5].metric("Data completeness",f"{row.data_completeness_pct:.2f}%")

tab1,tab2,tab3,tab4,tab5=st.tabs(["EMS Dispatch","Strategy Comparison","Battery Health","SCADA Alarms","SQL Explorer"])
with tab1:
    st.plotly_chart(dispatch_chart(view),use_container_width=True)
    st.plotly_chart(price_soc_chart(view),use_container_width=True)
    st.plotly_chart(soc_heatmap(df),use_container_width=True)
with tab2:
    st.plotly_chart(strategy_value_chart(kpis),use_container_width=True)
    st.dataframe(kpis,use_container_width=True)
with tab3:
    st.dataframe(health,use_container_width=True)
    st.write(f"End SOH: **{row.soh_end_pct:.3f}%** • Equivalent full cycles: **{row.equivalent_full_cycles:.2f}** • Degradation cost: **£{row.degradation_cost_gbp:,.0f}**")
with tab4:
    st.plotly_chart(alarm_chart(alarm_summary(alarms)),use_container_width=True)
    st.dataframe(alarms,use_container_width=True)
    st.subheader("Maintenance priorities"); st.dataframe(maintenance_priorities(alarms,health),use_container_width=True)
with tab5:
    con=build_database(ROOT/"battery_ems_demo.db",telemetry,alarms,health,cfg)
    st.json(qa_checks(con))
    queries=parse_named_queries(); name=st.selectbox("Analyst query",list(queries))
    st.code(queries[name],language="sql")
    st.dataframe(run_query(con,name),use_container_width=True)

st.download_button("Download daily KPIs CSV",daily_kpis(telemetry,cfg).to_csv(index=False),"daily_kpis.csv","text/csv")
st.download_button("Download selected telemetry CSV",df.to_csv(index=False),f"{strategy}_telemetry.csv","text/csv")
st.caption("Power BI pack: see powerbi/ for star schema, DAX measures, theme and dashboard blueprint. No .pbix is claimed.")
