# Battery EMS & SCADA Analytics for Renewable Energy

A purpose-driven portfolio project simulating a UK solar + battery energy storage site, comparing EMS dispatch strategies, analysing SCADA-style telemetry and alarms, and delivering the results through **Python, SQL, Streamlit and a Power BI-ready semantic model**.

![Battery EMS and SCADA hero](assets/battery_ems_scada_hero.svg)

*Photorealistic illustrative render embedded for GitHub display; the downloadable package also includes the 2048×1152 HD JPG. It is not a photograph of a real site.*



**▶ Watch the narrated HD project presentation — professional audio explains the engineering work, methods and headline results.**

https://github.com/user-attachments/assets/4fce2cc8-77e1-4646-8286-c1fb190499b9



![Animated EMS energy flow](assets/ems_energy_flow_animated.svg)

> **Data honesty:** bundled SCADA telemetry, alarms and prices are synthetic and deterministic. They are calibrated to realistic ranges, not measured plant data. Real published series can be imported from NESO, Elexon and PVGIS using the documented clients in `src/battery_ems/data_sources.py`. See [`docs/data_sources.md`](docs/data_sources.md).

## Business questions
- Which EMS strategy creates most value after degradation cost?
- How much solar curtailment and peak export can storage avoid?
- Does the battery charge at low prices and discharge at high prices?
- Which alarms and assets consume maintenance time?
- How much battery throughput and SOH loss buys each £ of value?
- Can operators trust the SCADA data quality?

## Skills demonstrated for UK graduate roles
| Role area | Evidence in this project |
|---|---|
| Battery / EMS engineering | SOC, power, ramp, efficiency, reserve floor, export-limit and degradation constraints |
| SCADA / asset performance | telemetry QA, alarm events, severity, duration, root-cause categories, maintenance priorities |
| SQL analytics | star schema, staging/facts/dimensions, indexes, views, CTEs, window functions, ranking, rolling averages |
| Power BI | CSV star schema, relationships, 30+ DAX measures, theme, six-page dashboard blueprint |
| Python data engineering | deterministic simulation, ETL to SQLite, QA checks, Plotly/Streamlit dashboard, PDF/Excel reports |
| Renewable operations | solar curtailment, availability, reserve readiness, carbon and revenue value stacking |

## Architecture
```mermaid
flowchart LR
  A[Synthetic SCADA generator] --> B[EMS dispatch engine]
  R[NESO / Elexon / PVGIS clients] -. real published series .-> B
  B --> C[(SQLite star schema)]
  C --> D[SQL analyst queries]
  C --> E[Streamlit dashboard]
  C --> F[Power BI CSV + DAX model]
  B --> G[PDF / Excel reports]
```

## Default scenario
- 10 MWp solar + 5 MW / 10 MWh BESS, four containers
- 8 MW export limit, 0.15 MW auxiliary load
- 30 days, 15-minute resolution, Europe/London, seed 42
- SOC 10–90%, reserve floor 35%, round-trip efficiency 88%
- Assumed reserve availability value: 2 MW × £8/MW/h
- Assumed degradation cost: £12/MWh throughput

| EMS strategy | Charged MWh | Discharged MWh | Curtailment MWh | Net value £ | Incremental value £ |
|---|---:|---:|---:|---:|---:|
| No battery | 0.0 | 0.0 | 13.72 | 105,357 | 0 |
| Solar smoothing | 215.6 | 193.5 | 1.36 | 109,100 | 3,744 |
| Price arbitrage | 75.3 | 63.1 | 14.78 | 108,297 | 2,940 |
| Peak-export shaving | 53.5 | 50.8 | 0.00 | 107,197 | 1,840 |
| Reserve readiness | 8.4 | 7.5 | 13.72 | 116,594 | 11,237 |
| **Combined value stacking** | **171.8** | **152.6** | **10.69** | **118,829** | **13,472** |

![Default strategy results](assets/default_strategy_results.svg)

### Key findings
1. **Value stacking wins on net value**, but the assumed reserve availability payment (£11,520) dominates; sensitivity to reserve price is essential.
2. **Solar smoothing is best for curtailment reduction among high-throughput strategies**, avoiding 12.36 MWh, while peak shaving eliminates curtailment and cuts peak export by 0.86 MW.
3. **Arbitrage can increase curtailment** if grid charging fills the battery before solar peaks — a realistic EMS coordination lesson.
4. Value stacking completes **16.22 equivalent full cycles** in 30 days, ends at **97.94% SOH**, and incurs **£3,892** assumed degradation cost.
5. Availability is **98.89%** on a derating-aware basis; data completeness is **99.58%** after injected missing/stale/outlier defects.
6. Alarm Pareto: inverter-trip events total **28.0 h**, SOC-limit/curtailment events **16.25 h**, communications dropout **2.0 h**.

## Run the dashboard
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Run the example, ETL and tests
```bash
python examples/run_example.py
python examples/etl_to_sqlite.py
python examples/generate_assets.py
python -m unittest discover -s tests -v
```
24 automated tests cover dispatch constraints, SOC/export limits, energy/value identities, degradation, alarms, data quality, SQL schema/views/queries, real-data parsers and report generation.

## SQL
- `sql/schema.sql` — staging, dimensions, facts, indexes and KPI views
- `sql/queries.sql` — 15 named analyst queries with business questions
- SQLite locally; portability notes included for PostgreSQL/SQL Server

## Power BI
No `.pbix` is claimed. The `powerbi/` folder provides a buildable Power BI pack:
- star-schema CSVs in `sample_data/powerbi/`
- relationships and grains in `powerbi/data_model.md`
- 30+ measures in `powerbi/dax_measures.dax`
- theme in `powerbi/theme.json`
- six-page blueprint in `powerbi/dashboard_blueprint.md`

![Power BI dashboard blueprint](assets/powerbi_dashboard_blueprint.svg)

## Project structure
```text
app.py                         Streamlit dashboard + SQL explorer
src/battery_ems/
  config.py                    site/strategy assumptions
  simulation.py                synthetic SCADA + EMS dispatch + alarms
  analytics.py                 KPIs, daily metrics, maintenance priorities
  database.py                  SQLite ETL, QA, named-query runner
  data_sources.py              NESO/Elexon/PVGIS clients and parsers
  reporting.py                 PDF/Excel sample reports
  visualisation.py             Plotly charts
sql/                           schema + analyst queries
powerbi/                       DAX, model, theme, dashboard blueprint
sample_data/                   synthetic telemetry/KPI/alarm CSVs
docs/                          methodology, data dictionary, data sources
tests/                         24 automated tests
```

## Limitations and safety
This is an analytics and portfolio screening model. It is **not connected to real plant**, is not a BMS/PCS/protection/safety system, and must not control a real battery. Dispatch is rule-based, not market optimisation or frequency-response qualification. Reserve revenue, degradation, prices, carbon and alarms are assumptions/synthetic unless replaced with verified site and market data.

## Author
Atigbi Egbaseimokumor — Marine & Renewable Energy Engineer

## Licence
MIT
