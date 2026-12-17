#!/usr/bin/env python3
"""
Generate a realistic 12-month two-sided marketplace supply operations dataset.
Zero external dependencies (Python 3 standard library only).

Outputs in ./data/:
  - supply_partners.csv
  - supply_funnel_events.csv
  - daily_demand_capacity.csv
"""

from __future__ import annotations

import csv
import math
import os
import random
from datetime import date, datetime, timedelta

SEED = 42
random.seed(SEED)

REGIONS = ["Mumbai", "Bengaluru", "Delhi-NCR", "Pune", "Hyderabad"]
TIERS = ["Tier-1 Enterprise", "Tier-2 Mid-Market", "Tier-3 Long-Tail"]
CHANNELS = ["Direct Outbound", "Inbound Web", "Partner Referral", "Field Ops"]
STAGES = ["lead_created", "docs_submitted", "verification_passed", "supply_activated"]

# Stage SLA targets in hours
STAGE_SLA_HOURS = {
    "docs_submitted": 48.0,
    "verification_passed": 36.0,
    "supply_activated": 24.0,
}


def seasonal_multiplier(d: date) -> float:
    """Simulate realistic marketplace peak cycles (e.g., Q1 & Q3 admission/demand surges)."""
    day_of_year = d.timetuple().tm_yday
    return 1.0 + 0.30 * math.sin(2 * math.pi * (day_of_year - 30) / 182.5)


def generate_dataset(output_dir: str) -> None:
    os.makedirs(output_dir, exist_ok=True)

    end_date = date(2026, 12, 15)
    start_date = end_date - timedelta(days=364)

    partners_rows = []
    events_rows = []
    daily_rows = []

    partner_id_counter = 10000
    event_id_counter = 500000

    for day_offset in range(365):
        cur_date = start_date + timedelta(days=day_offset)
        season = seasonal_multiplier(cur_date)

        # Daily partner signups (12-28/day modulated by seasonality)
        daily_leads = max(6, int(round(random.gauss(16 * season, 3.0))))

        # Inject a realistic operational bottleneck in Mumbai verification during Oct 2026
        mumbai_bottleneck = cur_date.year == 2026 and cur_date.month == 10

        for _ in range(daily_leads):
            partner_id_counter += 1
            pid = f"SUP-{partner_id_counter}"
            region = random.choices(REGIONS, weights=[0.28, 0.25, 0.22, 0.13, 0.12])[0]
            tier = random.choices(TIERS, weights=[0.20, 0.45, 0.35])[0]
            channel = random.choices(CHANNELS, weights=[0.35, 0.30, 0.20, 0.15])[0]

            created_ts = datetime.combine(cur_date, datetime.min.time()) + timedelta(
                hours=random.uniform(8.5, 19.5)
            )
            partners_rows.append(
                {
                    "partner_id": pid,
                    "region": region,
                    "supply_tier": tier,
                    "acquisition_channel": channel,
                    "created_date": cur_date.isoformat(),
                }
            )

            # Stage 1: lead_created
            event_id_counter += 1
            events_rows.append(
                {
                    "event_id": f"EVT-{event_id_counter}",
                    "partner_id": pid,
                    "region": region,
                    "supply_tier": tier,
                    "stage": "lead_created",
                    "event_timestamp": created_ts.strftime("%Y-%m-%d %H:%M:%S"),
                    "event_date": created_ts.date().isoformat(),
                    "tat_hours_from_prev_stage": 0.0,
                    "sla_target_hours": 0.0,
                    "sla_breached": False,
                }
            )

            # Stage 2: docs_submitted (72% conversion)
            if random.random() > 0.72:
                continue
            docs_tat = max(2.0, random.lognormvariate(math.log(24.0), 0.65))
            docs_ts = created_ts + timedelta(hours=docs_tat)
            event_id_counter += 1
            events_rows.append(
                {
                    "event_id": f"EVT-{event_id_counter}",
                    "partner_id": pid,
                    "region": region,
                    "supply_tier": tier,
                    "stage": "docs_submitted",
                    "event_timestamp": docs_ts.strftime("%Y-%m-%d %H:%M:%S"),
                    "event_date": docs_ts.date().isoformat(),
                    "tat_hours_from_prev_stage": round(docs_tat, 2),
                    "sla_target_hours": STAGE_SLA_HOURS["docs_submitted"],
                    "sla_breached": docs_tat > STAGE_SLA_HOURS["docs_submitted"],
                }
            )

            # Stage 3: verification_passed (78% conversion, drops to 58% during Mumbai bottleneck)
            verif_conv = 0.58 if (mumbai_bottleneck and region == "Mumbai") else 0.78
            if random.random() > verif_conv:
                continue
            verif_base = 52.0 if (mumbai_bottleneck and region == "Mumbai") else 18.0
            verif_tat = max(1.5, random.lognormvariate(math.log(verif_base), 0.55))
            verif_ts = docs_ts + timedelta(hours=verif_tat)
            event_id_counter += 1
            events_rows.append(
                {
                    "event_id": f"EVT-{event_id_counter}",
                    "partner_id": pid,
                    "region": region,
                    "supply_tier": tier,
                    "stage": "verification_passed",
                    "event_timestamp": verif_ts.strftime("%Y-%m-%d %H:%M:%S"),
                    "event_date": verif_ts.date().isoformat(),
                    "tat_hours_from_prev_stage": round(verif_tat, 2),
                    "sla_target_hours": STAGE_SLA_HOURS["verification_passed"],
                    "sla_breached": verif_tat > STAGE_SLA_HOURS["verification_passed"],
                }
            )

            # Stage 4: supply_activated (86% conversion)
            if random.random() > 0.86:
                continue
            act_tat = max(1.0, random.lognormvariate(math.log(12.0), 0.50))
            act_ts = verif_ts + timedelta(hours=act_tat)
            event_id_counter += 1
            events_rows.append(
                {
                    "event_id": f"EVT-{event_id_counter}",
                    "partner_id": pid,
                    "region": region,
                    "supply_tier": tier,
                    "stage": "supply_activated",
                    "event_timestamp": act_ts.strftime("%Y-%m-%d %H:%M:%S"),
                    "event_date": act_ts.date().isoformat(),
                    "tat_hours_from_prev_stage": round(act_tat, 2),
                    "sla_target_hours": STAGE_SLA_HOURS["supply_activated"],
                    "sla_breached": act_tat > STAGE_SLA_HOURS["supply_activated"],
                }
            )

        # Daily demand vs active supply capacity per region
        for region in REGIONS:
            base_demand = {"Mumbai": 140, "Bengaluru": 130, "Delhi-NCR": 115, "Pune": 70, "Hyderabad": 65}[region]
            demand_requests = max(20, int(round(random.gauss(base_demand * season, base_demand * 0.08))))
            capacity_factor = 0.82 if (mumbai_bottleneck and region == "Mumbai") else random.uniform(0.95, 1.12)
            active_capacity = max(15, int(round(demand_requests * capacity_factor)))
            fulfilled = min(demand_requests, active_capacity)
            daily_rows.append(
                {
                    "metric_date": cur_date.isoformat(),
                    "region": region,
                    "demand_requests": demand_requests,
                    "active_supply_capacity": active_capacity,
                    "fulfilled_requests": fulfilled,
                    "unfulfilled_requests": demand_requests - fulfilled,
                }
            )

    def write_csv(filename: str, rows: list[dict]) -> None:
        path = os.path.join(output_dir, filename)
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print(f"Wrote {len(rows):,} rows -> {path}")

    write_csv("supply_partners.csv", partners_rows)
    write_csv("supply_funnel_events.csv", events_rows)
    write_csv("daily_demand_capacity.csv", daily_rows)


if __name__ == "__main__":
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    generate_dataset(os.path.join(project_root, "data"))
