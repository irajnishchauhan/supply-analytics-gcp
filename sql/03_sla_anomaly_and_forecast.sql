-- ============================================================================
-- 03_sla_anomaly_and_forecast.sql
-- Statistical Z-score anomaly alerts + 4-week rolling capacity gap forecast
-- ============================================================================

CREATE OR REPLACE VIEW `your_gcp_project.supply_analytics.v_sla_anomaly_alerts` AS
WITH weekly_sla AS (
  SELECT
    DATE_TRUNC(event_date, WEEK(MONDAY)) AS week_start,
    region,
    stage,
    COUNT(*) AS events_count,
    ROUND(SAFE_DIVIDE(COUNTIF(sla_breached), COUNT(*)) * 100, 2) AS sla_breach_rate_pct,
    ROUND(AVG(tat_hours_from_prev_stage), 2) AS avg_tat_hours
  FROM `your_gcp_project.supply_analytics.supply_funnel_events`
  WHERE stage != 'lead_created'
  GROUP BY 1, 2, 3
),
stats AS (
  SELECT
    *,
    AVG(sla_breach_rate_pct) OVER (
      PARTITION BY region, stage
      ORDER BY week_start
      ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING
    ) AS trailing_8w_mean_breach_pct,
    STDDEV_SAMP(sla_breach_rate_pct) OVER (
      PARTITION BY region, stage
      ORDER BY week_start
      ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING
    ) AS trailing_8w_std_breach_pct
  FROM weekly_sla
)
SELECT
  week_start,
  region,
  stage,
  events_count,
  sla_breach_rate_pct,
  ROUND(trailing_8w_mean_breach_pct, 2) AS baseline_breach_pct,
  ROUND(
    SAFE_DIVIDE(
      sla_breach_rate_pct - trailing_8w_mean_breach_pct,
      NULLIF(trailing_8w_std_breach_pct, 0)
    ),
    2
  ) AS breach_z_score,
  CASE
    WHEN SAFE_DIVIDE(
      sla_breach_rate_pct - trailing_8w_mean_breach_pct,
      NULLIF(trailing_8w_std_breach_pct, 0)
    ) >= 2.0 THEN 'CRITICAL_SPIKE'
    WHEN SAFE_DIVIDE(
      sla_breach_rate_pct - trailing_8w_mean_breach_pct,
      NULLIF(trailing_8w_std_breach_pct, 0)
    ) >= 1.25 THEN 'WATCH'
    ELSE 'NORMAL'
  END AS alert_status
FROM stats;


CREATE OR REPLACE VIEW `your_gcp_project.supply_analytics.v_capacity_forecast_4w` AS
WITH weekly_balance AS (
  SELECT
    DATE_TRUNC(metric_date, WEEK(MONDAY)) AS week_start,
    region,
    SUM(demand_requests) AS weekly_demand,
    SUM(active_supply_capacity) AS weekly_capacity,
    SUM(unfulfilled_requests) AS weekly_unfulfilled,
    ROUND(SAFE_DIVIDE(SUM(fulfilled_requests), SUM(demand_requests)) * 100, 2) AS fulfillment_rate_pct
  FROM `your_gcp_project.supply_analytics.daily_demand_capacity`
  GROUP BY 1, 2
)
SELECT
  week_start,
  region,
  weekly_demand,
  weekly_capacity,
  weekly_unfulfilled,
  fulfillment_rate_pct,
  ROUND(
    AVG(weekly_demand) OVER (
      PARTITION BY region
      ORDER BY week_start
      ROWS BETWEEN 3 PRECEDING AND CURRENT ROW
    ),
    0
  ) AS rolling_4w_demand_forecast,
  ROUND(
    AVG(weekly_capacity) OVER (
      PARTITION BY region
      ORDER BY week_start
      ROWS BETWEEN 3 PRECEDING AND CURRENT ROW
    ),
    0
  ) AS rolling_4w_capacity_baseline,
  ROUND(
    AVG(weekly_capacity - weekly_demand) OVER (
      PARTITION BY region
      ORDER BY week_start
      ROWS BETWEEN 3 PRECEDING AND CURRENT ROW
    ),
    0
  ) AS projected_weekly_surplus_or_deficit
FROM weekly_balance;
