# Marketplace Supply Funnel, SLA & Forecasting Analytics (GCP / BigQuery)

An end-to-end **Business Intelligence & Supply Operations Analytics** case study built on **Google Cloud Platform (BigQuery)**, **SQL**, **Python**, and **Looker Studio / Power BI**.

> **Live Executive Dashboard (Powered by BigQuery):** [https://irajnishchauhan.github.io/supply-analytics-gcp/](https://irajnishchauhan.github.io/supply-analytics-gcp/)

![Executive Supply Funnel, SLA & Forecasting Dashboard](./docs/dashboard-preview.png)

Designed to mirror real-world two-sided marketplace challenges: **supply onboarding bottlenecks, SLA/TAT tail latency (P50 vs. P90), seasonal demand spikes, and automated statistical anomaly detection**.

---

## Business Problem

In high-growth two-sided marketplaces (EdTech, Mobility, Local Services, Quick Commerce), supply operations teams commonly face three blind spots:
1. **Averages hide bottlenecks:** Mean turnaround time (TAT) looks acceptable while P90 tail delays quietly break partner SLAs.
2. **Fragmented manual reporting:** Analysts spend hours stitching spreadsheets instead of diagnosing *why* supply conversion dropped.
3. **Reactive capacity planning:** Teams discover supply shortfalls *after* seasonal demand peaks hit rather than 2–3 weeks in advance.

---

## Architecture

```mermaid
flowchart LR
    A[Marketplace Operational Data<br/>CSV / CRM / App DB] --> B[Python Generator / Ingestion<br/>scripts/generate_supply_data.py]
    B --> C[(BigQuery Raw Layer<br/>Partitioned & Clustered)]
    C --> D[BigQuery Analytics Layer<br/>Funnel Cohorts & P50/P90 TAT]
    C --> E[Statistical Layer<br/>SLA Breaches, Z-Score Anomalies<br/>& 4-Week Rolling Forecast]
    D --> F[Executive BI Dashboard<br/>Looker Studio / Power BI]
    E --> F
```

---

## Repository Structure

| Path | Description |
| :--- | :--- |
| [`scripts/generate_supply_data.py`](./scripts/generate_supply_data.py) | Zero-dependency Python script generating 12 months of realistic two-sided marketplace supply data (partners, stage events, daily demand/capacity) with seasonality and injected bottlenecks. |
| [`sql/01_create_tables.sql`](./sql/01_create_tables.sql) | BigQuery DDL with date partitioning and regional/tier clustering for query cost optimization. |
| [`sql/02_funnel_cohort_analytics.sql`](./sql/02_funnel_cohort_analytics.sql) | Stage-to-stage funnel conversion, monthly cohort activation, and `APPROX_QUANTILES` P50/P90 turnaround times. |
| [`sql/03_sla_anomaly_and_forecast.sql`](./sql/03_sla_anomaly_and_forecast.sql) | SLA compliance tracking, statistical **Z-score anomaly detection** (`|z| >= 2.0`), and a 4-week rolling supply-demand capacity gap forecast. |
| [`docs/DASHBOARD_SPEC.md`](./docs/DASHBOARD_SPEC.md) | 3-page Looker Studio / Power BI wireframe, KPI definitions, and Weekly Business Review (WBR) narrative guide. |

---

## Quick Start (Local + GCP BigQuery)

### 1. Generate the 12-Month Marketplace Dataset
```bash
python3 scripts/generate_supply_data.py
```
Outputs 3 clean CSV files in `data/`:
- `data/supply_partners.csv`
- `data/supply_funnel_events.csv`
- `data/daily_demand_capacity.csv`

### 2. Load into BigQuery
Create a dataset `supply_analytics` in your GCP project and load the three CSVs (via BigQuery Console or `bq load`), then run:
1. `sql/01_create_tables.sql` (schema reference / partitioned tables)
2. `sql/02_funnel_cohort_analytics.sql` (creates `v_funnel_cohort_metrics` & `v_stage_tat_percentiles`)
3. `sql/03_sla_anomaly_and_forecast.sql` (creates `v_sla_anomaly_alerts` & `v_capacity_forecast_4w`)

### 3. Connect Looker Studio or Power BI
Connect directly to the BigQuery views (`v_funnel_cohort_metrics`, `v_stage_tat_percentiles`, `v_sla_anomaly_alerts`, `v_capacity_forecast_4w`) and follow [`docs/DASHBOARD_SPEC.md`](./docs/DASHBOARD_SPEC.md) to build the 3-page executive dashboard.

---

## Author
**Rajnish Singh Chauhan** — Supply Operations & BI Analytics Lead | B.Sc. Statistics (University of Mumbai)  
[LinkedIn](https://www.linkedin.com/in/rajnish-chauhan/) · [GitHub](https://github.com/irajnishchauhan)
