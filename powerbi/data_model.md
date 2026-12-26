# Power BI / SQL star-schema data model

```mermaid
erDiagram
  DIM_DATE ||--o{ FACT_TELEMETRY : date_key
  DIM_DATE ||--o{ FACT_DAILY_KPI : date
  DIM_DATE ||--o{ FACT_ASSET_HEALTH : date
  DIM_STRATEGY ||--o{ FACT_TELEMETRY : strategy
  DIM_STRATEGY ||--o{ FACT_DAILY_KPI : strategy
  DIM_ASSET ||--o{ FACT_ALARM : asset_id
  DIM_ASSET ||--o{ FACT_ASSET_HEALTH : asset_id
```

| Table | Grain | Purpose |
|---|---|---|
| `dim_date` | one row/day | calendar, weekend, rolling periods |
| `dim_strategy` | one row/EMS strategy | strategy labels and comparison |
| `dim_asset` | one row/asset | containers, PCS, battery system |
| `fact_telemetry` | 15-min interval × strategy (sample: value-stack) | dispatch, SOC, price, carbon, alarms, quality |
| `fact_daily_kpi` | day × strategy | executive trends and strategy ranking |
| `fact_alarm` | alarm event | duration, severity, root cause, action |
| `fact_asset_health` | day × asset | availability, temperature, throughput, SOH |

Design choices: conformed dimensions, explicit grains, measures in DAX rather than calculated columns, no bi-directional filters by default, and SQL views mirroring the same KPI definitions to prevent dashboard/database drift.
