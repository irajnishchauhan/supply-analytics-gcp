-- ============================================================================
-- 01_create_tables.sql
-- BigQuery DDL for Marketplace Supply Analytics (Partitioned & Clustered)
-- Replace `your_gcp_project` with your actual GCP Project ID.
-- ============================================================================

CREATE SCHEMA IF NOT EXISTS `your_gcp_project.supply_analytics`
OPTIONS(
  location = "asia-south1", -- Mumbai region for low-latency India ops
  description = "Supply Operations & BI Analytics warehouse for two-sided marketplace"
);

CREATE TABLE IF NOT EXISTS `your_gcp_project.supply_analytics.supply_partners` (
  partner_id STRING NOT NULL,
  region STRING NOT NULL,
  supply_tier STRING NOT NULL,
  acquisition_channel STRING NOT NULL,
  created_date DATE NOT NULL
)
PARTITION BY created_date
CLUSTER BY region, supply_tier;

CREATE TABLE IF NOT EXISTS `your_gcp_project.supply_analytics.supply_funnel_events` (
  event_id STRING NOT NULL,
  partner_id STRING NOT NULL,
  region STRING NOT NULL,
  supply_tier STRING NOT NULL,
  stage STRING NOT NULL,
  event_timestamp TIMESTAMP NOT NULL,
  event_date DATE NOT NULL,
  tat_hours_from_prev_stage FLOAT64,
  sla_target_hours FLOAT64,
  sla_breached BOOL
)
PARTITION BY event_date
CLUSTER BY region, stage;

CREATE TABLE IF NOT EXISTS `your_gcp_project.supply_analytics.daily_demand_capacity` (
  metric_date DATE NOT NULL,
  region STRING NOT NULL,
  demand_requests INT64 NOT NULL,
  active_supply_capacity INT64 NOT NULL,
  fulfilled_requests INT64 NOT NULL,
  unfulfilled_requests INT64 NOT NULL
)
PARTITION BY metric_date
CLUSTER BY region;
