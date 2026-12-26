"""Deterministic synthetic SCADA generation and rule-based EMS dispatch.

This is an analytics/screening model. It is not connected to plant, is not a
protection or safety system, and must not be used to control a real BESS.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from .config import SiteConfig, STRATEGIES


def generate_exogenous(cfg: SiteConfig = SiteConfig()) -> pd.DataFrame:
    rng = np.random.default_rng(cfg.seed)
    periods = cfg.days * 24 * 60 // cfg.interval_minutes
    ts = pd.date_range(cfg.start_date, periods=periods, freq=f"{cfg.interval_minutes}min", tz="Europe/London")
    hour = ts.hour + ts.minute / 60
    day = np.arange(periods) // (24 * 60 // cfg.interval_minutes)
    # UK summer solar shape with day-to-day cloudiness and intra-day variability.
    daylight = np.clip(np.sin(np.pi * (hour - 5.0) / 15.5), 0, None) ** 1.35
    cloud_day = rng.uniform(0.45, 1.0, cfg.days)[day]
    cloud_step = np.clip(rng.normal(1, 0.13, periods), 0.45, 1.15)
    irradiance = 980 * daylight * cloud_day * cloud_step
    solar = np.clip(cfg.solar_capacity_mwp * irradiance / 1000 * 0.92, 0, cfg.solar_capacity_mwp)
    ambient = 15 + 5.5 * np.sin(2*np.pi*(hour-9)/24) + rng.normal(0, 1.1, periods) + rng.uniform(-2,2,cfg.days)[day]
    # Price: overnight trough, solar cannibalisation dip, evening peak, occasional spikes.
    price = (72 + 28*np.exp(-((hour-18.5)**2)/4.5) + 12*np.exp(-((hour-8)**2)/3)
             - 34*np.exp(-((hour-13)**2)/7) + rng.normal(0, 7, periods))
    spike = rng.random(periods) < 0.006
    price += spike * rng.uniform(90, 260, periods)
    price = np.clip(price, 5, 420)
    carbon = np.clip(210 - 95*daylight*cloud_day + 45*np.exp(-((hour-18.5)**2)/5) + rng.normal(0,12,periods), 35, 360)
    # Inverter availability derating, including one longer outage.
    availability = np.ones(periods)
    availability[day == 12] = 0.75
    availability[(day == 21) & (hour >= 10) & (hour < 14)] = 0.5
    return pd.DataFrame({
        "timestamp": ts, "irradiance_w_m2": irradiance.round(1),
        "ambient_temp_c": ambient.round(2), "solar_mw": solar.round(4),
        "auxiliary_load_mw": cfg.auxiliary_load_mw,
        "grid_price_gbp_mwh": price.round(2),
        "carbon_intensity_g_kwh": carbon.round(1),
        "inverter_availability": availability,
    })


def _desired_power(row, strategy, soc, cfg):
    """Positive = discharge, negative = charge (MW at AC terminals)."""
    hour = row.timestamp.hour + row.timestamp.minute/60
    surplus = max(row.solar_mw - row.auxiliary_load_mw, 0)
    if strategy == "no_battery":
        return 0.0, "solar_only"
    if strategy == "solar_smoothing":
        if surplus > cfg.export_limit_mw: return -(surplus-cfg.export_limit_mw), "absorb_export_excess"
        if 10 <= hour < 15 and surplus > 4: return -min(3.0, surplus-3.5), "store_midday_solar"
        if 17 <= hour < 21: return 3.5, "evening_discharge"
        return 0.0, "standby"
    if strategy == "arbitrage":
        if row.grid_price_gbp_mwh < 55: return -cfg.battery_power_mw, "charge_low_price"
        if row.grid_price_gbp_mwh > 105: return cfg.battery_power_mw, "discharge_high_price"
        return 0.0, "price_standby"
    if strategy == "peak_shaving":
        if surplus > cfg.peak_export_target_mw: return -(surplus-cfg.peak_export_target_mw), "shave_export_peak"
        if 17.5 <= hour < 20.5: return 2.5, "release_peak_energy"
        return 0.0, "peak_standby"
    if strategy == "reserve":
        # Hold a usable SOC band; deterministic small response events.
        minute_of_day = row.timestamp.hour*60 + row.timestamp.minute
        if minute_of_day in (17*60+30, 18*60+15) and row.timestamp.day % 3 == 0:
            return cfg.reserve_power_mw, "reserve_response_event"
        if soc < 48: return -1.5, "restore_reserve_soc"
        if soc > 62: return 1.0, "trim_reserve_soc"
        return 0.0, "reserve_ready"
    if strategy == "value_stack":
        if surplus > cfg.export_limit_mw: return -(surplus-cfg.export_limit_mw), "export_limit_priority"
        if row.grid_price_gbp_mwh > 115 and soc > cfg.reserve_soc_min_pct: return cfg.battery_power_mw, "value_discharge"
        if 10 <= hour < 15 and surplus > 3.5: return -min(4.0, surplus-3.0), "store_solar_value"
        if row.grid_price_gbp_mwh < 45: return -3.0, "charge_very_low_price"
        if 17 <= hour < 21 and soc > cfg.reserve_soc_min_pct: return 3.5, "evening_value_discharge"
        if soc < cfg.reserve_soc_min_pct: return -1.5, "restore_reserve_floor"
        return 0.0, "value_standby"
    raise ValueError(f"Unknown strategy: {strategy}")


def simulate_strategy(exog: pd.DataFrame, strategy: str, cfg: SiteConfig = SiteConfig()) -> pd.DataFrame:
    if strategy not in STRATEGIES: raise ValueError(strategy)
    soc = cfg.soc_initial_pct
    soh = cfg.initial_soh_pct
    prev_power = 0.0
    cumulative_throughput = 0.0
    rows = []
    for _, row in exog.iterrows():
        desired, mode = _desired_power(row, strategy, soc, cfg)
        available_power = cfg.battery_power_mw * row.inverter_availability
        power = float(np.clip(desired, -available_power, available_power))
        power = float(np.clip(power, prev_power-cfg.ramp_mw_per_interval, prev_power+cfg.ramp_mw_per_interval))
        # SOC-feasible power. Stored energy change accounts for efficiency.
        if power < 0:  # charge: AC energy in, stored = in * eta_c
            max_charge = (cfg.soc_max_pct-soc)/100*cfg.battery_energy_mwh/(cfg.dt_h*cfg.charge_efficiency)
            power = -min(-power, max(0.0, max_charge))
            stored_delta = -power*cfg.dt_h*cfg.charge_efficiency
        elif power > 0:  # discharge: AC out, stored removed = out / eta_d
            floor = cfg.reserve_soc_min_pct if strategy in ("reserve", "value_stack") and mode not in ("reserve_response_event",) else cfg.soc_min_pct
            # Value-stack high-value discharge may use energy down to reserve floor only.
            max_discharge = (soc-floor)/100*cfg.battery_energy_mwh*cfg.discharge_efficiency/cfg.dt_h
            power = min(power, max(0.0, max_discharge))
            stored_delta = -power*cfg.dt_h/cfg.discharge_efficiency
        else:
            stored_delta = 0.0
        soc = float(np.clip(soc + stored_delta/cfg.battery_energy_mwh*100, cfg.soc_min_pct, cfg.soc_max_pct))
        charge_mw, discharge_mw = max(-power,0), max(power,0)
        surplus = max(row.solar_mw-row.auxiliary_load_mw, 0)
        charge_from_solar = min(charge_mw, surplus)
        grid_charge = charge_mw-charge_from_solar
        raw_export = surplus-charge_from_solar+discharge_mw
        export = min(raw_export, cfg.export_limit_mw)
        curtailment = max(raw_export-cfg.export_limit_mw, 0)
        import_mw = max(row.auxiliary_load_mw-row.solar_mw,0)+grid_charge
        throughput = (charge_mw+discharge_mw)*cfg.dt_h
        cumulative_throughput += throughput
        efc = cumulative_throughput/(2*cfg.battery_energy_mwh)
        soh = cfg.initial_soh_pct - efc*cfg.soh_loss_pct_per_efc
        reserve_ready_mw = 0.0
        if strategy in ("reserve","value_stack") and soc >= cfg.reserve_soc_min_pct:
            reserve_ready_mw = min(cfg.reserve_power_mw, available_power)
        energy_revenue = (export-import_mw)*cfg.dt_h*row.grid_price_gbp_mwh
        reserve_revenue = reserve_ready_mw*cfg.dt_h*cfg.reserve_price_gbp_per_mw_h
        degradation_cost = throughput*cfg.degradation_cost_gbp_per_mwh_throughput
        container_temp = row.ambient_temp_c + 4 + 10*abs(power)/cfg.battery_power_mw
        rows.append({
            **row.to_dict(), "strategy": strategy, "strategy_name": STRATEGIES[strategy],
            "ems_mode": mode, "ems_setpoint_mw": round(desired,4), "battery_power_mw": round(power,4),
            "charge_mw": round(charge_mw,4), "discharge_mw": round(discharge_mw,4),
            "charge_from_solar_mw": round(charge_from_solar,4), "grid_charge_mw": round(grid_charge,4),
            "soc_pct": round(soc,3), "soh_pct": round(soh,4),
            "export_mw": round(export,4), "import_mw": round(import_mw,4),
            "curtailment_mw": round(curtailment,4), "reserve_ready_mw": reserve_ready_mw,
            "energy_revenue_gbp": round(energy_revenue,2), "reserve_revenue_gbp": round(reserve_revenue,2),
            "degradation_cost_gbp": round(degradation_cost,2),
            "net_value_gbp": round(energy_revenue+reserve_revenue-degradation_cost,2),
            "container_temp_c": round(container_temp,2),
            "dc_voltage_v": round(1180 + 2.2*soc,1),
            "dc_current_a": round(power*1e6/(1180+2.2*soc),1) if power else 0.0,
            "throughput_mwh": round(throughput,5), "equivalent_full_cycles": round(efc,5),
        })
        prev_power = power
    df = pd.DataFrame(rows)
    return add_scada_quality_and_alarms(df, cfg)


def add_scada_quality_and_alarms(df: pd.DataFrame, cfg: SiteConfig) -> pd.DataFrame:
    """Overlay deterministic raw-SCADA imperfections and alarm codes.

    Clean engineering values remain available; *_raw fields show what an
    operator/analyst might receive before QA.
    """
    out = df.copy()
    n = len(out); idx = np.arange(n)
    out["solar_mw_raw"] = out["solar_mw"]
    out["soc_pct_raw"] = out["soc_pct"]
    out["container_temp_c_raw"] = out["container_temp_c"]
    out["data_quality_flag"] = "good"
    out["alarm_code"] = ""
    out["alarm_severity"] = ""
    # Missing solar samples.
    missing = idx % 997 == 0
    out.loc[missing, "solar_mw_raw"] = np.nan
    out.loc[missing, "data_quality_flag"] = "missing"
    # Stale SOC (repeated value) and a temperature sensor outlier.
    stale_start = min(1500, max(0, n-8))
    stale = (idx >= stale_start) & (idx < stale_start+8)
    out.loc[stale, "soc_pct_raw"] = out.loc[stale_start, "soc_pct"]
    out.loc[stale, "data_quality_flag"] = "stale"
    outlier = idx == min(2100, n-1)
    out.loc[outlier, "container_temp_c_raw"] = 82.0
    out.loc[outlier, "data_quality_flag"] = "outlier"
    # Alarm overlays aligned with availability/temperature/SOC conditions.
    trip = out["inverter_availability"] < 1
    out.loc[trip, ["alarm_code","alarm_severity"]] = ["INV_TRIP","major"]
    hot = out["container_temp_c"] >= 34
    out.loc[hot & ~trip, ["alarm_code","alarm_severity"]] = ["BESS_HIGH_TEMP","warning"]
    soc_lim = (out["soc_pct"] >= cfg.soc_max_pct-0.01) & (out["curtailment_mw"] > 0)
    out.loc[soc_lim & (out["alarm_code"]==""), ["alarm_code","alarm_severity"]] = ["SOC_LIMIT","info"]
    comms = stale
    out.loc[comms, ["alarm_code","alarm_severity"]] = ["COMMS_DROPOUT","major"]
    out.loc[outlier, ["alarm_code","alarm_severity"]] = ["TEMP_SENSOR_DRIFT","warning"]
    return out


def simulate_all(cfg: SiteConfig = SiteConfig()) -> pd.DataFrame:
    exog = generate_exogenous(cfg)
    return pd.concat([simulate_strategy(exog,s,cfg) for s in STRATEGIES], ignore_index=True)


def build_alarm_events(telemetry: pd.DataFrame) -> pd.DataFrame:
    """Collapse consecutive alarm intervals into events for the selected
    operational strategy (value_stack) to avoid counting every SCADA scan."""
    df = telemetry[telemetry.strategy=="value_stack"].copy().reset_index(drop=True)
    events=[]; start=None; code=None
    root = {"INV_TRIP":"Inverter / power conversion","BESS_HIGH_TEMP":"Thermal management",
            "SOC_LIMIT":"EMS operating limit","COMMS_DROPOUT":"SCADA communications",
            "TEMP_SENSOR_DRIFT":"Sensor / instrumentation"}
    action = {"INV_TRIP":"Inspect inverter logs; confirm derating cause before reset",
              "BESS_HIGH_TEMP":"Check HVAC, filters and container airflow",
              "SOC_LIMIT":"Review EMS limits and dispatch headroom",
              "COMMS_DROPOUT":"Check network switch, gateway and timestamp synchronisation",
              "TEMP_SENSOR_DRIFT":"Calibrate/replace sensor; quarantine suspect data"}
    for i,row in df.iterrows():
        current = row.alarm_code or None
        if current != code:
            if code:
                end=df.loc[i-1,"timestamp"]; begin=df.loc[start,"timestamp"]
                events.append((code,df.loc[start,"alarm_severity"],begin,end))
            start,code=i,current
    if code:
        events.append((code,df.loc[start,"alarm_severity"],df.loc[start,"timestamp"],df.loc[len(df)-1,"timestamp"]))
    rows=[]
    for j,(code,sev,begin,end) in enumerate(events,1):
        duration=(pd.Timestamp(end)-pd.Timestamp(begin)).total_seconds()/3600+0.25
        rows.append({"alarm_id":f"ALM-{j:04d}","asset_id":"BESS-01" if code!="INV_TRIP" else "PCS-02",
                     "alarm_code":code,"severity":sev,"start_time":begin,"end_time":end,
                     "duration_h":round(duration,2),"root_cause_category":root.get(code,"Other"),
                     "recommended_action":action.get(code,"Investigate"),
                     "status":"closed","maintenance_priority":"P1" if sev=="major" and duration>=2 else "P2" if sev in ("major","warning") else "P3"})
    return pd.DataFrame(rows)


def build_asset_health(telemetry: pd.DataFrame, alarms: pd.DataFrame, cfg: SiteConfig) -> pd.DataFrame:
    df=telemetry[telemetry.strategy=="value_stack"].copy()
    df["date"]=pd.to_datetime(df.timestamp).dt.date
    rows=[]
    for date,g in df.groupby("date"):
        for c in range(1,cfg.containers+1):
            # Deterministic container variation around site average.
            offset=(c-2.5)*0.7
            rows.append({"date":date,"asset_id":f"BESS-C{c:02d}","asset_type":"battery_container",
                         "availability_pct":round(g.inverter_availability.mean()*100-(0.4 if c==2 else 0),2),
                         "max_temp_c":round(g.container_temp_c.max()+offset,2),
                         "mean_soc_pct":round(g.soc_pct.mean()+offset/2,2),
                         "throughput_mwh":round(g.throughput_mwh.sum()/cfg.containers,3),
                         "soh_pct":round(g.soh_pct.iloc[-1]-(c-1)*0.01,4),
                         "alarm_count":int(((pd.to_datetime(alarms.start_time).dt.date==date)).sum()) if len(alarms) else 0})
        rows.append({"date":date,"asset_id":"PCS-02","asset_type":"power_conversion_system",
                     "availability_pct":round(g.inverter_availability.mean()*100,2),
                     "max_temp_c":round(g.ambient_temp_c.max()+18,2),"mean_soc_pct":None,
                     "throughput_mwh":round(g.throughput_mwh.sum(),3),"soh_pct":None,
                     "alarm_count":int(((pd.to_datetime(alarms.start_time).dt.date==date)&(alarms.asset_id=="PCS-02")).sum()) if len(alarms) else 0})
    return pd.DataFrame(rows)
