-- ============================================================================
-- 02_funnel_cohort_analytics.sql
-- Stage-by-stage cohort conversion & P50/P90 Turnaround Time (TAT) views
-- ============================================================================

CREATE OR REPLACE VIEW `your_gcp_project.supply_analytics.v_funnel_cohort_metrics` AS
WITH partner_stages AS (
  SELECT
    p.partner_id,
    DATE_TRUNC(p.created_date, MONTH) AS cohort_month,
    p.region,
    p.supply_tier,
    p.acquisition_channel,
    MAX(IF(e.stage = 'lead_created', 1, 0)) AS reached_lead,
    MAX(IF(e.stage = 'docs_submitted', 1, 0)) AS reached_docs,
    MAX(IF(e.stage = 'verification_passed', 1, 0)) AS reached_verification,
    MAX(IF(e.stage = 'supply_activated', 1, 0)) AS reached_activated
  FROM `your_gcp_project.supply_analytics.supply_partners` p
  LEFT JOIN `your_gcp_project.supply_analytics.supply_funnel_events` e
    ON p.partner_id = e.partner_id
  GROUP BY 1, 2, 3, 4, 5
)
SELECT
  cohort_month,
  region,
  supply_tier,
  COUNT(*) AS total_leads,
  SUM(reached_docs) AS docs_submitted,
  SUM(reached_verification) AS verification_passed,
  SUM(reached_activated) AS supply_activated,
  ROUND(SAFE_DIVIDE(SUM(reached_docs), COUNT(*)) * 100, 2) AS lead_to_docs_pct,
  ROUND(SAFE_DIVIDE(SUM(reached_verification), SUM(reached_docs)) * 100, 2) AS docs_to_verif_pct,
  ROUND(SAFE_DIVIDE(SUM(reached_activated), SUM(reached_verification)) * 100, 2) AS verif_to_active_pct,
  ROUND(SAFE_DIVIDE(SUM(reached_activated), COUNT(*)) * 100, 2) AS end_to_end_activation_pct
FROM partner_stages
GROUP BY 1, 2, 3;


CREATE OR REPLACE VIEW `your_gcp_project.supply_analytics.v_stage_tat_percentiles` AS
SELECT
  DATE_TRUNC(event_date, MONTH) AS event_month,
  region,
  stage,
  COUNT(*) AS stage_events,
  ROUND(AVG(tat_hours_from_prev_stage), 2) AS mean_tat_hours,
  ROUND(APPROX_QUANTILES(tat_hours_from_prev_stage, 100)[OFFSET(50)], 2) AS p50_tat_hours,
  ROUND(APPROX_QUANTILES(tat_hours_from_prev_stage, 100)[OFFSET(90)], 2) AS p90_tat_hours,
  MAX(sla_target_hours) AS sla_target_hours,
  ROUND(SAFE_DIVIDE(COUNTIF(NOT sla_breached), COUNT(*)) * 100, 2) AS sla_compliance_pct
FROM `your_gcp_project.supply_analytics.supply_funnel_events`
WHERE stage != 'lead_created'
GROUP BY 1, 2, 3;
