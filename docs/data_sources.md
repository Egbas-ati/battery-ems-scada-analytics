# Data sources and provenance

Accessed: **2026-12-26**. Classification is explicit so measured, published, modelled and synthetic values are never confused.

| Source | Publisher | URL | Value / series used or supported | Geography / period | Licence / notes | Classification |
|---|---|---|---|---|---|---|
| Carbon Intensity API | National Energy System Operator (NESO) | https://www.carbonintensity.org.uk/ | Half-hourly GB carbon intensity forecast/actual and generation mix; client supports `/intensity/{from}/{to}` | Great Britain; forecast and historical series | API stated as CC BY 4.0 on source site; attribute NESO | Published/modelled grid data; **not bundled as measured plant data** |
| NESO applications, portals and APIs | NESO | https://www.neso.energy/applications-portals-and-apis | Directory confirming Carbon Intensity and Data Portal API routes | Great Britain | Follow each dataset licence | Published reference |
| Elexon Insights / BMRS Market Index Data | Elexon | https://bmrs.elexon.co.uk/api-documentation/endpoint/balancing/pricing/market-index | Half-hourly Market Index Price/volume; client supports `/balancing/pricing/market-index` | Great Britain settlement periods | BMRS data terms/attribution apply; check current Elexon licence before redistribution | Published market data; bundled prices remain synthetic unless replaced via client |
| PVGIS non-interactive API | European Commission Joint Research Centre | https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis/using-pvgis-5/api-non-interactive-service_en | PVcalc/seriescalc solar resource and PV yield estimates by latitude/longitude | UK location selectable; historical/TMY databases | Check JRC reuse terms; API rate limit documented as 30 calls/s/IP | Modelled resource estimate, not plant measurement |
| Greenhouse gas reporting: conversion factors 2026 | DESNZ / GOV.UK | https://www.gov.uk/government/publications/greenhouse-gas-reporting-conversion-factors-2026 | UK electricity 0.13096 kgCO₂e/kWh generated; T&D losses 0.01299; natural gas 0.18231 kgCO₂e/kWh gross CV | UK; 2026 reporting factors | Open Government Licence; annual factor, not half-hourly marginal intensity | Published conversion factor / benchmark |
| Bundled SCADA telemetry | This project | `sample_data/` | Solar, battery, SOC/SOH, alarms, prices, carbon, temperatures, quality defects | Synthetic site; 1–30 June 2026; 15-minute | MIT project licence | **Synthetic**, deterministic and calibrated to realistic operating ranges |
| Hero image | Generated for this project | `assets/battery_ems_scada_hero.jpg` | 2048×1152 illustrative UK solar + BESS site | Generic UK setting | Project asset | Illustrative render, not a real site photograph |
| Animated energy-flow visual | This project | `assets/ems_energy_flow_animated.svg` | Solar → EMS → battery/grid/control-room flow | Generic | Project asset | Illustrative diagram |

## Real-data import path
`src/battery_ems/data_sources.py` provides documented clients/parsers for:
- NESO Carbon Intensity (`fetch_neso_carbon_intensity`)
- Elexon Market Index (`fetch_elexon_market_index`)
- PVGIS PVcalc (`fetch_pvgis_pvcalc`)

The bundled sample does **not** claim those APIs were used to generate plant telemetry. To use real series, fetch them, save raw responses with retrieval timestamp and licence attribution, resample half-hourly market/carbon data to the model interval, and replace the corresponding synthetic columns. Battery SOC, alarms, temperatures and availability still require site SCADA/historian data; no public source can substitute for those.

## Benchmark ranges used for calibration
- DESNZ 2026 annual electricity factor: **130.96 gCO₂e/kWh** generated, or **143.96 gCO₂e/kWh** including T&D losses. Synthetic half-hourly carbon values vary around a plausible GB range and should be replaced with NESO series for empirical work.
- Market prices in the sample are synthetic £/MWh profiles with solar-period dips, evening peaks and occasional spikes. Elexon Market Index is the recommended published replacement.
- Solar output is a synthetic clear-sky/cloud profile for a 10 MWp array. PVGIS is the recommended location-specific resource/yield replacement.
