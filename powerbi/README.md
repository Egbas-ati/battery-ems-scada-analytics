# Power BI pack

This folder provides a **Power BI-ready semantic model**, not a fabricated `.pbix` file. Build the report in Power BI Desktop from the supplied CSV star schema, DAX measures, theme and dashboard blueprint.

## Import steps
1. Open Power BI Desktop → **Get data → Text/CSV**.
2. Import every CSV in `../sample_data/powerbi/`.
3. In Power Query, set `dim_date[date]` and fact date/timestamp columns to Date/DateTime; set MW, MWh, £ and % fields to Decimal Number.
4. Create relationships (single direction, dimension → fact):
   - `dim_date[date_key]` → `fact_telemetry[date_key]`
   - `dim_date[date]` → `fact_daily_kpi[date]`, `fact_asset_health[date]`
   - `dim_strategy[strategy]` → `fact_telemetry[strategy]`, `fact_daily_kpi[strategy]`
   - `dim_asset[asset_id]` → `fact_alarm[asset_id]`, `fact_asset_health[asset_id]`
5. Mark `dim_date` as the date table using `dim_date[date]`.
6. Create a blank `_Measures` table and add measures from `dax_measures.dax`.
7. Apply `theme.json` via **View → Themes → Browse for themes**.
8. Build the six pages in `dashboard_blueprint.md`; use `../assets/powerbi_dashboard_blueprint.svg` as a layout mock.
9. Add slicers for date, strategy, asset, severity and EMS mode. Add drill-through from alarm summary to alarm detail.
10. Validate totals against `sample_data/strategy_kpis.csv` and SQL query `01_strategy_value_ranking`.

## Refresh path
For a real deployment, replace CSVs with a governed SQL database/view connection, incremental refresh by timestamp, row-level security by site, and data-quality alerts. Never connect Power BI directly to a safety/control network without OT security review and a historian/DMZ architecture.
