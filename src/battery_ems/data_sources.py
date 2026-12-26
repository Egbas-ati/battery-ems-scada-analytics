"""Documented clients for real published GB/European data series.

Bundled telemetry is synthetic. These helpers let a user replace price,
carbon and solar-resource inputs with published series while preserving
provenance. Network calls are explicit; nothing here runs on import.
"""
from __future__ import annotations
import json
from urllib.parse import urlencode
from urllib.request import Request,urlopen
import pandas as pd

USER_AGENT="battery-ems-scada-analytics/0.1 (portfolio research)"

def _get_json(url,timeout=30):
    req=Request(url,headers={"Accept":"application/json","User-Agent":USER_AGENT})
    with urlopen(req,timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))

def parse_neso_carbon(payload):
    rows=[]
    for item in payload.get("data",[]):
        intensity=item.get("intensity",{})
        rows.append({"timestamp":item.get("from"),"carbon_forecast_g_kwh":intensity.get("forecast"),
                     "carbon_actual_g_kwh":intensity.get("actual"),"carbon_index":intensity.get("index"),
                     "source":"NESO Carbon Intensity API","classification":"published/modelled"})
    return pd.DataFrame(rows)

def fetch_neso_carbon_intensity(start_iso,end_iso):
    """GB half-hourly carbon intensity. Example dates: 2026-06-01T00:00Z."""
    url=f"https://api.carbonintensity.org.uk/intensity/{start_iso}/{end_iso}"
    return parse_neso_carbon(_get_json(url))

def parse_elexon_market_index(payload):
    data=payload.get("data",payload if isinstance(payload,list) else [])
    rows=[]
    for item in data:
        rows.append({"timestamp":item.get("startTime") or item.get("settlementDate"),
                     "settlement_period":item.get("settlementPeriod"),
                     "data_provider":item.get("dataProvider"),
                     "market_index_price_gbp_mwh":item.get("price"),
                     "market_index_volume_mwh":item.get("volume"),
                     "source":"Elexon BMRS Market Index Data","classification":"published market data"})
    return pd.DataFrame(rows)

def fetch_elexon_market_index(start_iso,end_iso):
    params=urlencode({"from":start_iso,"to":end_iso})
    url=f"https://data.elexon.co.uk/bmrs/api/v1/balancing/pricing/market-index?{params}"
    return parse_elexon_market_index(_get_json(url))

def fetch_pvgis_pvcalc(latitude,longitude,peak_power_kw=10000,loss_pct=14,angle=25,aspect=0):
    """PVGIS modelled PV yield estimate; not measured plant output."""
    params=urlencode({"lat":latitude,"lon":longitude,"peakpower":peak_power_kw,"loss":loss_pct,
                      "angle":angle,"aspect":aspect,"outputformat":"json"})
    url=f"https://re.jrc.ec.europa.eu/api/v5_3/PVcalc?{params}"
    payload=_get_json(url)
    return {"source":"European Commission JRC PVGIS","classification":"modelled resource estimate",
            "latitude":latitude,"longitude":longitude,"raw":payload}
