# Methodology

## Purpose
Compare rule-based EMS strategies for a representative UK solar + battery site and turn synthetic SCADA telemetry into operational, commercial and maintenance insight using Python, SQL and Power BI-ready modelling.

## Site and data
- 10 MWp solar, 5 MW / 10 MWh BESS, four containers, 8 MW export limit, 0.15 MW auxiliary load.
- 30 days from 1 June 2026, 15-minute resolution, Europe/London timestamps, deterministic seed 42.
- Solar, price, carbon intensity, temperature and availability are synthetic profiles, not metered data.
- Raw SCADA fields include deterministic missing, stale and outlier examples; clean fields are retained for engineering calculations and quality flags make the distinction auditable.

## EMS strategies
1. **No battery** — solar-only baseline with export-limit curtailment.
2. **Solar smoothing** — absorb export excess/midday solar, discharge in the evening.
3. **Arbitrage** — charge below £55/MWh, discharge above £105/MWh.
4. **Peak shaving** — hold export near a 7 MW target, release energy in the evening.
5. **Reserve readiness** — hold SOC band and earn an assumed availability payment.
6. **Value stacking** — export-limit priority, solar storage, high-price/evening discharge and a 35% reserve SOC floor.

## Constraints and equations
- SOC 10–90%; initial SOC 50%; reserve floor 35% where applicable.
- AC power limit 5 MW × inverter availability; ramp limit 2.5 MW per 15 minutes.
- Round-trip efficiency 88%, split equally into charge/discharge efficiency.
- Charge stored energy = AC charge × √0.88; discharge stored-energy removal = AC discharge / √0.88.
- Export is capped at 8 MW; excess is recorded as curtailment.
- Net value = export/import energy value + reserve availability revenue − degradation cost.
- Reserve revenue assumption: 2 MW × £8/MW/h when ready. This is illustrative, not a market forecast or contracted revenue.
- Degradation cost assumption: £12/MWh throughput. SOH loss: 0.004 percentage points per equivalent full cycle.
- Carbon uses synthetic time-varying grid intensity; export is treated as displaced grid energy. This is a screening indicator, not a verified emissions claim.

## SQL and BI design
SQLite schema separates staging, dimensions, facts, indexes and KPI views. The same grains are exported as Power BI CSVs. DAX measures and SQL queries intentionally mirror KPI definitions. See `sql/`, `powerbi/` and `docs/data_dictionary.md`.

## Validation
Automated tests check SOC/power/export constraints, energy accounting, KPI identities, alarm collapsing, data-quality flags, SQL schema/views/queries and report generation. QA checks reject SOC/export breaches and duplicate daily keys.

## Limitations and safety
- Synthetic data; no real plant, historian, PLC, BMS, PCS or market connection.
- Rule-based dispatch, not optimisation, forecasting, protection, frequency-response qualification or safety control.
- No cell electrochemistry, thermal runaway, fire, grid-code, warranty, tax, financing or settlement modelling.
- Reserve price, degradation and carbon assumptions dominate some rankings; sensitivity analysis is essential before investment decisions.
- Do not use this project to control a real BESS. Real deployment requires OEM limits, protection studies, cybersecurity/OT segregation, competent engineering review and regulatory/market compliance.
