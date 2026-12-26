# Data dictionary

| Field | Unit | Type | Meaning |
|---|---:|---|---|
| timestamp | Europe/London | user/simulated | 15-minute interval start |
| strategy | — | simulated | EMS strategy key |
| ems_mode | — | calculated | rule that produced the setpoint |
| irradiance_w_m2 | W/m² | synthetic input | solar irradiance proxy |
| ambient_temp_c | °C | synthetic input | ambient temperature |
| solar_mw | MW | synthetic/clean | solar AC output before battery/export limit |
| auxiliary_load_mw | MW | assumed | site auxiliary load |
| battery_power_mw | MW | calculated | + discharge, − charge |
| charge_mw / discharge_mw | MW | calculated | non-negative AC charge/discharge |
| soc_pct / soh_pct | % | calculated | state of charge / health |
| export_mw / import_mw | MW | calculated | grid export/import after dispatch |
| curtailment_mw | MW | calculated | solar/battery energy above export limit |
| reserve_ready_mw | MW | assumed/calculated | reserve capacity held ready |
| grid_price_gbp_mwh | £/MWh | synthetic input | energy price signal |
| carbon_intensity_g_kwh | gCO₂e/kWh | synthetic input | grid carbon intensity |
| inverter_availability | fraction | synthetic input | PCS availability/derating factor |
| container_temp_c | °C | calculated proxy | representative container temperature |
| dc_voltage_v / dc_current_a | V / A | calculated proxy | illustrative DC electrical values |
| energy_revenue_gbp | £/interval | calculated | export value − import cost |
| reserve_revenue_gbp | £/interval | assumed/calculated | availability payment |
| degradation_cost_gbp | £/interval | assumed/calculated | throughput wear cost |
| net_value_gbp | £/interval | calculated | energy + reserve − degradation |
| throughput_mwh | MWh | calculated | charge + discharge energy |
| equivalent_full_cycles | cycles | calculated | throughput / (2 × 10 MWh) |
| solar_mw_raw / soc_pct_raw / container_temp_c_raw | mixed | synthetic raw SCADA | values before QA, may contain defects |
| data_quality_flag | — | calculated | good, missing, stale or outlier |
| alarm_code / alarm_severity | — | calculated | SCADA alarm classification |

Alarm codes: `INV_TRIP`, `BESS_HIGH_TEMP`, `SOC_LIMIT`, `COMMS_DROPOUT`, `TEMP_SENSOR_DRIFT`.
