# Power BI dashboard blueprint

![Blueprint](../assets/powerbi_dashboard_blueprint.svg)

## 1. Executive Overview
KPI cards: Net Value, Incremental Value, Availability, Curtailment, Data Completeness.  
Visuals: strategy value bar, daily net-value trend + 7-day rolling average, alarm severity donut.  
Question: *Is the battery creating value without harming availability or data trust?*

## 2. EMS Dispatch
Visuals: solar/battery/export line chart, SOC line, price vs dispatch, hour-of-day heatmap, EMS-mode mix.  
Slicers: date, strategy, EMS mode.  
Question: *When does the EMS charge/discharge, and does it follow price/export signals?*

## 3. Battery Health
KPI cards: EFC, throughput, SOH end, max temperature, apparent RTE.  
Visuals: container availability, max-temp trend, SOC distribution, degradation cost.  
Question: *What wear is being bought for each £ of value?*

## 4. SCADA Alarms & Availability
Visuals: alarm Pareto by duration, severity matrix, event table with drill-through, availability by asset/day.  
Question: *Which faults matter, how long do they last, and what should maintenance do first?*

## 5. Revenue & Carbon
Visuals: energy vs reserve revenue waterfall, charge/discharge price capture, curtailment avoided, net grid carbon.  
Question: *Which value stream drives performance, and what assumptions dominate?*

## 6. Data Quality
Visuals: completeness KPI, quality-flag breakdown, missing/stale/outlier table, QA check status.  
Question: *Can operations and commercial teams trust the numbers?*

## KPI definitions
- **Net value** = energy revenue + assumed reserve availability revenue − degradation cost.
- **Incremental value** = strategy net value − solar-only net value.
- **Apparent RTE** = discharged/charged over the window; boundary SOC affects it.
- **Availability** = mean inverter availability factor (derating-aware), not simply uptime.
- **Data completeness** = good-quality intervals / all intervals.
- **EFC** = throughput / (2 × nameplate energy).
