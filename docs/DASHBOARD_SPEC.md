# Executive BI Dashboard Spec (Looker Studio / Power BI)

Use this 3-page layout when connecting Looker Studio or Power BI to the BigQuery views in `supply_analytics`.

---

## Page 1 — Executive Supply Overview (WBR View)
**Audience:** VP Operations, Head of Supply, Founders  
**Global Filters:** Date Range, Region, Supply Tier

- **Top Scorecards (5):**
  1. Total New Supply Leads
  2. End-to-End Activation Rate (%)
  3. Overall SLA Compliance (%)
  4. Demand Fulfillment Rate (%)
  5. Active `CRITICAL_SPIKE` Alerts (Count)
- **Visual 1 (Combo Chart):** Weekly Demand vs. Active Supply Capacity + Fulfillment Rate % line (`v_capacity_forecast_4w`).
- **Visual 2 (Horizontal Funnel Bar):** Stage-by-stage volume & drop-off % (`lead_created` → `docs_submitted` → `verification_passed` → `supply_activated`).

---

## Page 2 — Funnel & SLA Tail-Latency Diagnostics
**Audience:** Supply Team Leads & Operations Analysts

- **Visual 1 (Grouped Bar / Box-style Comparison):** Mean TAT vs. **P50 TAT** vs. **P90 TAT** vs. SLA Target by Stage (`v_stage_tat_percentiles`).
  - *Why this impresses interviewers:* Shows you understand skewed operational distributions and never manage SLAs off averages alone.
- **Visual 2 (Cohort Heatmap Table):** Monthly `end_to_end_activation_pct` by Region (`v_funnel_cohort_metrics`) with conditional formatting (Red < 35%, Amber 35–45%, Green > 45%).
- **Visual 3 (Table):** Top SLA-Breaching Regions & Stages sorted by `sla_compliance_pct` ascending.

---

## Page 3 — Statistical Anomaly Alerts & 4-Week Capacity Forecast
**Audience:** Capacity Planning & Strategy Teams

- **Visual 1 (Alert Table):** Filtered to `alert_status IN ('CRITICAL_SPIKE', 'WATCH')` from `v_sla_anomaly_alerts` showing `breach_z_score` vs. trailing 8-week baseline.
  - *Built-in demo moment:* In the generated dataset, **Mumbai `verification_passed` in October 2026** triggers a clear `CRITICAL_SPIKE` (`z >= 2.0`)—perfect for walking an interviewer through an RCA story live.
- **Visual 2 (Area / Line Chart):** `rolling_4w_demand_forecast` vs. `rolling_4w_capacity_baseline` and `projected_weekly_surplus_or_deficit` by Region.
