#!/usr/bin/env bash
set -euo pipefail

# Deploy the Marketplace Supply Analytics dataset, tables, and SQL views to BigQuery.
# Usage: ./scripts/deploy_bigquery.sh <YOUR_GCP_PROJECT_ID>

PROJECT_ID="${1:-}"
if [[ -z "${PROJECT_ID}" ]]; then
  echo "Usage: $0 <YOUR_GCP_PROJECT_ID>"
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "${SCRIPT_DIR}")"
DATASET="supply_analytics"
LOCATION="asia-south1"

echo "==> Creating BigQuery dataset ${PROJECT_ID}:${DATASET} in ${LOCATION}..."
bq --project_id="${PROJECT_ID}" mk --location="${LOCATION}" --dataset --label datacloud:antigravity "${PROJECT_ID}:${DATASET}" 2>/dev/null || echo "Dataset already exists, continuing..."

echo "==> Loading CSVs into BigQuery..."
bq --project_id="${PROJECT_ID}" load --source_format=CSV --skip_leading_rows=1 --autodetect --replace --label datacloud:antigravity \
  "${DATASET}.supply_partners" "${PROJECT_ROOT}/data/supply_partners.csv"

bq --project_id="${PROJECT_ID}" load --source_format=CSV --skip_leading_rows=1 --autodetect --replace --label datacloud:antigravity \
  "${DATASET}.supply_funnel_events" "${PROJECT_ROOT}/data/supply_funnel_events.csv"

bq --project_id="${PROJECT_ID}" load --source_format=CSV --skip_leading_rows=1 --autodetect --replace --label datacloud:antigravity \
  "${DATASET}.daily_demand_capacity" "${PROJECT_ROOT}/data/daily_demand_capacity.csv"

echo "==> Creating analytical & statistical SQL views..."
sed "s/your_gcp_project/${PROJECT_ID}/g" "${PROJECT_ROOT}/sql/02_funnel_cohort_analytics.sql" | \
  bq --project_id="${PROJECT_ID}" query --use_legacy_sql=false --label datacloud:antigravity

sed "s/your_gcp_project/${PROJECT_ID}/g" "${PROJECT_ROOT}/sql/03_sla_anomaly_and_forecast.sql" | \
  bq --project_id="${PROJECT_ID}" query --use_legacy_sql=false --label datacloud:antigravity

echo "Done! All 3 tables and 4 views are live in ${PROJECT_ID}.${DATASET}."
