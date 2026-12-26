import pandas as pd
from .config import SiteConfig

def strategy_kpis(telemetry: pd.DataFrame, cfg: SiteConfig = SiteConfig()) -> pd.DataFrame:
    rows=[]; baseline=None
    for strategy,g in telemetry.groupby("strategy", sort=False):
        dt=cfg.dt_h
        charged=g.charge_mw.sum()*dt; discharged=g.discharge_mw.sum()*dt
        export=g.export_mw.sum()*dt; imported=g.import_mw.sum()*dt
        solar=g.solar_mw.sum()*dt; curtail=g.curtailment_mw.sum()*dt
        net_carbon_t=(((g.import_mw-g.export_mw)*dt*g.carbon_intensity_g_kwh).sum())/1000
        row={
            "strategy":strategy,"strategy_name":g.strategy_name.iloc[0],
            "solar_generation_mwh":solar,"charged_mwh":charged,"discharged_mwh":discharged,
            "apparent_round_trip_efficiency_pct":(discharged/charged*100 if charged else 0),
            "soc_start_pct":cfg.soc_initial_pct,"soc_end_pct":g.soc_pct.iloc[-1],
            "equivalent_full_cycles":g.equivalent_full_cycles.iloc[-1],
            "export_mwh":export,"import_mwh":imported,"curtailment_mwh":curtail,
            "peak_export_mw":g.export_mw.max(),"peak_import_mw":g.import_mw.max(),
            "availability_pct":g.inverter_availability.mean()*100,
            "capacity_factor_pct":discharged/(cfg.battery_power_mw*len(g)*dt)*100,
            "energy_revenue_gbp":g.energy_revenue_gbp.sum(),
            "reserve_revenue_gbp":g.reserve_revenue_gbp.sum(),
            "degradation_cost_gbp":g.degradation_cost_gbp.sum(),
            "net_value_gbp":g.net_value_gbp.sum(),
            "net_grid_carbon_tco2e":net_carbon_t,
            "soh_end_pct":g.soh_pct.iloc[-1],"soh_loss_pp":cfg.initial_soh_pct-g.soh_pct.iloc[-1],
            "data_completeness_pct":(g.data_quality_flag=="good").mean()*100,
            "alarm_intervals":int((g.alarm_code!="").sum()),
        }
        if strategy=="no_battery": baseline=row
        rows.append(row)
    out=pd.DataFrame(rows)
    if baseline:
        out["incremental_value_vs_no_battery_gbp"]=out.net_value_gbp-baseline["net_value_gbp"]
        out["curtailment_avoided_mwh"]=baseline["curtailment_mwh"]-out.curtailment_mwh
        out["peak_export_reduction_mw"]=baseline["peak_export_mw"]-out.peak_export_mw
        out["carbon_saved_vs_no_battery_tco2e"]=baseline["net_grid_carbon_tco2e"]-out.net_grid_carbon_tco2e
    return out.round(3)

def daily_kpis(telemetry: pd.DataFrame, cfg: SiteConfig = SiteConfig()) -> pd.DataFrame:
    df=telemetry.copy(); df["date"]=pd.to_datetime(df.timestamp).dt.date
    g=df.groupby(["date","strategy","strategy_name"],as_index=False).agg(
        solar_mwh=("solar_mw",lambda x:x.sum()*cfg.dt_h),
        charged_mwh=("charge_mw",lambda x:x.sum()*cfg.dt_h),
        discharged_mwh=("discharge_mw",lambda x:x.sum()*cfg.dt_h),
        export_mwh=("export_mw",lambda x:x.sum()*cfg.dt_h),
        import_mwh=("import_mw",lambda x:x.sum()*cfg.dt_h),
        curtailment_mwh=("curtailment_mw",lambda x:x.sum()*cfg.dt_h),
        peak_export_mw=("export_mw","max"), mean_soc_pct=("soc_pct","mean"),
        min_soc_pct=("soc_pct","min"), max_soc_pct=("soc_pct","max"),
        availability_pct=("inverter_availability",lambda x:x.mean()*100),
        net_value_gbp=("net_value_gbp","sum"), reserve_revenue_gbp=("reserve_revenue_gbp","sum"),
        degradation_cost_gbp=("degradation_cost_gbp","sum"),
        mean_price_gbp_mwh=("grid_price_gbp_mwh","mean"),
        alarm_intervals=("alarm_code",lambda x:int((x!="").sum())),
        data_completeness_pct=("data_quality_flag",lambda x:(x=="good").mean()*100),
    )
    g["round_trip_efficiency_pct"]=g.apply(lambda r:r.discharged_mwh/r.charged_mwh*100 if r.charged_mwh else 0,axis=1)
    return g.round(3)

def alarm_summary(alarms: pd.DataFrame) -> pd.DataFrame:
    if alarms.empty: return alarms
    return alarms.groupby(["alarm_code","severity","root_cause_category"],as_index=False).agg(
        events=("alarm_id","count"),total_duration_h=("duration_h","sum"),
        mean_duration_h=("duration_h","mean"),max_duration_h=("duration_h","max")).round(2)

def maintenance_priorities(alarms: pd.DataFrame, health: pd.DataFrame) -> pd.DataFrame:
    rows=[]
    if len(alarms):
        s=alarm_summary(alarms).sort_values(["total_duration_h","events"],ascending=False)
        for _,r in s.iterrows():
            rows.append({"priority":"P1" if r.severity=="major" else "P2" if r.severity=="warning" else "P3",
                         "asset_or_system":r.root_cause_category,"issue":r.alarm_code,
                         "evidence":f"{int(r.events)} events; {r.total_duration_h:.2f} h total",
                         "recommended_action":"Review event log, inspect asset, verify sensor/control settings, close with root-cause code."})
    if len(health):
        worst=health.sort_values("availability_pct").iloc[0]
        rows.append({"priority":"P2","asset_or_system":worst.asset_id,"issue":"Lowest daily availability",
                     "evidence":f"{worst.availability_pct:.1f}% on {worst.date}",
                     "recommended_action":"Correlate PCS alarms, derating and export loss; schedule inspection if repeated."})
    return pd.DataFrame(rows)
