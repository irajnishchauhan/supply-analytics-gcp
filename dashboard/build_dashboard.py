#!/usr/bin/env python3
"""
Build an executive BI dashboard (HTML + inline vector SVG charts) directly from
live BigQuery JSON exports (funnel.json, tat.json, anomalies.json, forecast.json).
"""

from __future__ import annotations

import json
import os
from collections import defaultdict


def load_json(path: str) -> list[dict]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def build_html(dashboard_dir: str) -> str:
    funnel = load_json(os.path.join(dashboard_dir, "funnel.json"))
    tat = load_json(os.path.join(dashboard_dir, "tat.json"))
    anomalies = load_json(os.path.join(dashboard_dir, "anomalies.json"))
    forecast = load_json(os.path.join(dashboard_dir, "forecast.json"))

    # Aggregate top-level KPIs from live BigQuery data
    total_leads = sum(int(r["total_leads"]) for r in funnel)
    total_docs = sum(int(r["docs_submitted"]) for r in funnel)
    total_verif = sum(int(r["verification_passed"]) for r in funnel)
    total_active = sum(int(r["supply_activated"]) for r in funnel)
    e2e_activation = round(total_active / total_leads * 100, 1) if total_leads else 0.0

    total_events = sum(int(r["stage_events"]) for r in tat)
    weighted_sla = (
        round(
            sum(float(r["sla_compliance_pct"]) * int(r["stage_events"]) for r in tat)
            / total_events,
            1,
        )
        if total_events
        else 0.0
    )

    total_demand = sum(int(r["weekly_demand"]) for r in forecast)
    total_unfulfilled = sum(int(r["weekly_unfulfilled"]) for r in forecast)
    fulfillment_rate = (
        round((total_demand - total_unfulfilled) / total_demand * 100, 1)
        if total_demand
        else 0.0
    )

    critical_count = sum(1 for r in anomalies if r.get("alert_status") == "CRITICAL_SPIKE")

    # Regional activation breakdown
    region_stats = defaultdict(lambda: [0, 0])
    for r in funnel:
        region_stats[r["region"]][0] += int(r["total_leads"])
        region_stats[r["region"]][1] += int(r["supply_activated"])
    region_bars = sorted(
        [
            (reg, leads, act, round(act / leads * 100, 1) if leads else 0.0)
            for reg, (leads, act) in region_stats.items()
        ],
        key=lambda x: x[3],
        reverse=True,
    )

    # Stage TAT P50 vs P90 vs SLA Target (weighted avg across months/regions)
    stage_order = ["docs_submitted", "verification_passed", "supply_activated"]
    stage_labels = {
        "docs_submitted": "Docs Submitted",
        "verification_passed": "Verification Passed",
        "supply_activated": "Supply Activated",
    }
    stage_agg = defaultdict(lambda: [0.0, 0.0, 0.0, 0, 0.0])
    for r in tat:
        st = r["stage"]
        n = int(r["stage_events"])
        stage_agg[st][0] += float(r["p50_tat_hours"]) * n
        stage_agg[st][1] += float(r["p90_tat_hours"]) * n
        stage_agg[st][2] = max(stage_agg[st][2], float(r["sla_target_hours"]))
        stage_agg[st][3] += n
        stage_agg[st][4] += float(r["sla_compliance_pct"]) * n

    tat_rows = []
    for st in stage_order:
        s0, s1, target, n, sla_sum = stage_agg[st]
        if n:
            tat_rows.append(
                {
                    "stage": stage_labels[st],
                    "p50": round(s0 / n, 1),
                    "p90": round(s1 / n, 1),
                    "target": round(target, 0),
                    "sla": round(sla_sum / n, 1),
                }
            )

    # Weekly Demand vs Capacity (last 20 weeks aggregated across regions)
    week_agg = defaultdict(lambda: [0, 0])
    for r in forecast:
        week_agg[r["week_start"]][0] += int(r["weekly_demand"])
        week_agg[r["week_start"]][1] += int(r["weekly_capacity"])
    weeks_sorted = sorted(week_agg.items())[-20:]

    # Build SVG for Demand vs Capacity line chart
    svg_w, svg_h = 620, 200
    pad_l, pad_r, pad_t, pad_b = 44, 16, 16, 30
    plot_w = svg_w - pad_l - pad_r
    plot_h = svg_h - pad_t - pad_b
    max_val = max(max(v[0], v[1]) for _, v in weeks_sorted) * 1.08
    min_val = min(min(v[0], v[1]) for _, v in weeks_sorted) * 0.88

    def xy(idx: int, val: float) -> tuple[float, float]:
        x = pad_l + (idx / max(1, len(weeks_sorted) - 1)) * plot_w
        y = pad_t + plot_h - ((val - min_val) / max(1, max_val - min_val)) * plot_h
        return round(x, 1), round(y, 1)

    demand_pts = " ".join(f"{xy(i, v[0])[0]},{xy(i, v[0])[1]}" for i, (_, v) in enumerate(weeks_sorted))
    cap_pts = " ".join(f"{xy(i, v[1])[0]},{xy(i, v[1])[1]}" for i, (_, v) in enumerate(weeks_sorted))

    x_labels_svg = []
    for i in range(0, len(weeks_sorted), 4):
        x, _ = xy(i, min_val)
        lbl = weeks_sorted[i][0][5:]
        x_labels_svg.append(
            f'<text x="{x}" y="{svg_h - 8}" text-anchor="middle" fill="#64748b" font-size="10">{lbl}</text>'
        )

    y_grid_svg = []
    for step in range(4):
        val = min_val + (max_val - min_val) * (step / 3)
        _, y = xy(0, val)
        y_grid_svg.append(
            f'<line x1="{pad_l}" y1="{y}" x2="{svg_w - pad_r}" y2="{y}" stroke="#e2e8f0" stroke-dasharray="3,3"/>'
            f'<text x="{pad_l - 6}" y="{y + 3}" text-anchor="end" fill="#64748b" font-size="10">{int(val):,}</text>'
        )

    # Funnel bars HTML
    funnel_stages = [
        ("1. Lead Created", total_leads, 100.0, "#1e3a8a"),
        ("2. Docs Submitted", total_docs, round(total_docs / total_leads * 100, 1), "#2563eb"),
        ("3. Verification Passed", total_verif, round(total_verif / total_leads * 100, 1), "#0284c7"),
        ("4. Supply Activated", total_active, e2e_activation, "#059669"),
    ]
    funnel_html = "\n".join(
        f"""
        <div class="bar-row">
          <div class="bar-meta"><span>{name}</span><strong>{cnt:,} ({pct}%)</strong></div>
          <div class="bar-track"><div class="bar-fill" style="width:{pct}%;background:{color};"></div></div>
        </div>
        """
        for name, cnt, pct, color in funnel_stages
    )

    # TAT comparison HTML
    tat_html = "\n".join(
        f"""
        <tr>
          <td><strong>{r['stage']}</strong></td>
          <td>{r['p50']}h</td>
          <td><span class="pill {'pill-red' if r['p90'] > r['target'] else 'pill-green'}">{r['p90']}h</span></td>
          <td>{int(r['target'])}h</td>
          <td><strong>{r['sla']}%</strong></td>
        </tr>
        """
        for r in tat_rows
    )

    # Regional activation rows
    reg_html = "\n".join(
        f"""
        <div class="bar-row">
          <div class="bar-meta"><span>{reg} ({leads:,} leads)</span><strong>{pct}%</strong></div>
          <div class="bar-track"><div class="bar-fill" style="width:{min(100, pct * 1.8)}%;background:#0f766e;"></div></div>
        </div>
        """
        for reg, leads, _, pct in region_bars
    )

    # Top 6 Anomaly alerts table
    top_anomalies = anomalies[:6]
    anomaly_html = "\n".join(
        f"""
        <tr>
          <td>{r['week_start']}</td>
          <td><strong>{r['region']}</strong></td>
          <td><code>{r['stage']}</code></td>
          <td><strong>{r['sla_breach_rate_pct']}%</strong></td>
          <td>{r['baseline_breach_pct']}%</td>
          <td><strong>{r['breach_z_score']}σ</strong></td>
          <td><span class="pill {'pill-red' if r['alert_status']=='CRITICAL_SPIKE' else 'pill-amber'}">{r['alert_status']}</span></td>
        </tr>
        """
        for r in top_anomalies
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Marketplace Supply Funnel, SLA & Forecasting Analytics — BigQuery BI Dashboard</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      background: #f1f5f9;
      color: #0f172a;
      padding: 24px;
    }}
    .container {{ max-width: 1360px; margin: 0 auto; }}
    .header {{
      background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
      color: #ffffff;
      padding: 22px 28px;
      border-radius: 14px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 18px;
      box-shadow: 0 4px 14px rgba(15, 23, 42, 0.14);
    }}
    .header h1 {{ font-size: 21px; font-weight: 700; margin-bottom: 4px; }}
    .header p {{ font-size: 13px; color: #cbd5e1; }}
    .badge {{
      background: rgba(255,255,255,0.14);
      border: 1px solid rgba(255,255,255,0.25);
      padding: 7px 13px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 600;
      color: #e0f2fe;
    }}
    .kpis {{
      display: grid;
      grid-template-columns: repeat(5, 1fr);
      gap: 14px;
      margin-bottom: 18px;
    }}
    .kpi {{
      background: #ffffff;
      border-radius: 12px;
      padding: 16px 18px;
      border: 1px solid #e2e8f0;
      box-shadow: 0 1px 3px rgba(15,23,42,0.05);
    }}
    .kpi-label {{ font-size: 11.5px; text-transform: uppercase; letter-spacing: 0.5px; color: #64748b; font-weight: 600; margin-bottom: 6px; }}
    .kpi-value {{ font-size: 26px; font-weight: 800; color: #0f172a; }}
    .kpi-sub {{ font-size: 11.5px; color: #475569; margin-top: 4px; }}
    .kpi-alert .kpi-value {{ color: #dc2626; }}
    .grid-2 {{
      display: grid;
      grid-template-columns: 1.15fr 0.85fr;
      gap: 16px;
      margin-bottom: 16px;
    }}
    .grid-2-eq {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 16px;
      margin-bottom: 16px;
    }}
    .card {{
      background: #ffffff;
      border-radius: 12px;
      padding: 18px 20px;
      border: 1px solid #e2e8f0;
      box-shadow: 0 1px 3px rgba(15,23,42,0.05);
    }}
    .card h2 {{ font-size: 14.5px; font-weight: 700; color: #0f172a; margin-bottom: 4px; }}
    .card-sub {{ font-size: 12px; color: #64748b; margin-bottom: 14px; }}
    .bar-row {{ margin-bottom: 11px; }}
    .bar-meta {{ display: flex; justify-content: space-between; font-size: 12.5px; margin-bottom: 4px; color: #334155; }}
    .bar-track {{ background: #e2e8f0; height: 10px; border-radius: 999px; overflow: hidden; }}
    .bar-fill {{ height: 100%; border-radius: 999px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 12.5px; }}
    th {{ text-align: left; font-size: 11px; text-transform: uppercase; letter-spacing: 0.4px; color: #64748b; padding: 8px 10px; border-bottom: 1.5px solid #e2e8f0; }}
    td {{ padding: 9px 10px; border-bottom: 1px solid #f1f5f9; color: #1e293b; }}
    code {{ background: #f1f5f9; padding: 2px 6px; border-radius: 4px; font-size: 11.5px; color: #0f172a; }}
    .pill {{ display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 700; }}
    .pill-red {{ background: #fee2e2; color: #b91c1c; }}
    .pill-amber {{ background: #fef3c7; color: #b45309; }}
    .pill-green {{ background: #dcfce7; color: #15803d; }}
    .legend {{ display: flex; gap: 16px; font-size: 12px; color: #475569; margin-bottom: 6px; }}
    .dot {{ display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 5px; }}
    .footer {{ text-align: center; font-size: 11.5px; color: #64748b; margin-top: 8px; }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <div>
        <h1>Marketplace Supply Funnel, SLA &amp; Forecasting Analytics</h1>
        <p>Live BigQuery Warehouse: <code>project-e563615c-2044-4e0d-ae8.supply_analytics</code> (asia-south1 · Mumbai)</p>
      </div>
      <div class="badge">GCP BigQuery · SQL · Statistical Z-Score Alerts</div>
    </div>

    <div class="kpis">
      <div class="kpi">
        <div class="kpi-label">Total Supply Leads</div>
        <div class="kpi-value">{total_leads:,}</div>
        <div class="kpi-sub">12-month cohort across 5 regions</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">End-to-End Activation</div>
        <div class="kpi-value">{e2e_activation}%</div>
        <div class="kpi-sub">{total_active:,} activated partners</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Overall SLA Compliance</div>
        <div class="kpi-value">{weighted_sla}%</div>
        <div class="kpi-sub">Across {total_events:,} stage transitions</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Demand Fulfillment</div>
        <div class="kpi-value">{fulfillment_rate}%</div>
        <div class="kpi-sub">{total_unfulfilled:,} unfulfilled requests</div>
      </div>
      <div class="kpi kpi-alert">
        <div class="kpi-label">Critical SLA Spikes</div>
        <div class="kpi-value">{critical_count}</div>
        <div class="kpi-sub">Weeks with Z-score &ge; 2.0&sigma;</div>
      </div>
    </div>

    <div class="grid-2">
      <div class="card">
        <h2>Weekly Demand vs. Active Supply Capacity (Last 20 Weeks)</h2>
        <div class="card-sub">Source: <code>v_capacity_forecast_4w</code> — highlights seasonal surge &amp; October capacity pinch</div>
        <div class="legend">
          <span><span class="dot" style="background:#2563eb;"></span>Weekly Demand</span>
          <span><span class="dot" style="background:#10b981;"></span>Active Supply Capacity</span>
        </div>
        <svg viewBox="0 0 {svg_w} {svg_h}" width="100%" height="205">
          {''.join(y_grid_svg)}
          {''.join(x_labels_svg)}
          <polyline fill="none" stroke="#2563eb" stroke-width="2.5" points="{demand_pts}" />
          <polyline fill="none" stroke="#10b981" stroke-width="2.5" points="{cap_pts}" />
        </svg>
      </div>

      <div class="card">
        <h2>End-to-End Supply Onboarding Funnel</h2>
        <div class="card-sub">Source: <code>v_funnel_cohort_metrics</code> — stage-by-stage drop-off</div>
        {funnel_html}
      </div>
    </div>

    <div class="grid-2-eq">
      <div class="card">
        <h2>Stage Turnaround Time: P50 vs. P90 Tail Latency</h2>
        <div class="card-sub">Source: <code>v_stage_tat_percentiles</code> — P90 exposes bottlenecks hidden by median TAT</div>
        <table>
          <thead>
            <tr><th>Stage</th><th>P50 TAT</th><th>P90 TAT</th><th>SLA Target</th><th>SLA Compliance</th></tr>
          </thead>
          <tbody>
            {tat_html}
          </tbody>
        </table>
      </div>

      <div class="card">
        <h2>End-to-End Activation Rate by Region</h2>
        <div class="card-sub">Source: <code>v_funnel_cohort_metrics</code> — regional supply efficiency</div>
        {reg_html}
      </div>
    </div>

    <div class="card">
      <h2>Statistical SLA Anomaly Alerts (Trailing 8-Week Z-Score Model)</h2>
      <div class="card-sub">Source: <code>v_sla_anomaly_alerts</code> — automatically surfaces Mumbai Oct 2026 verification bottleneck (92.31% breach, 10.97&sigma;)</div>
      <table>
        <thead>
          <tr><th>Week Start</th><th>Region</th><th>Stage</th><th>SLA Breach %</th><th>8-Wk Baseline</th><th>Z-Score</th><th>Status</th></tr>
        </thead>
        <tbody>
          {anomaly_html}
        </tbody>
      </table>
    </div>

    <div class="footer">
      Built by Rajnish Singh Chauhan · Supply Operations &amp; BI Analytics Lead (B.Sc. Statistics) · github.com/irajnishchauhan/supply-analytics-gcp
    </div>
  </div>
</body>
</html>
"""


if __name__ == "__main__":
    d = os.path.dirname(os.path.abspath(__file__))
    out_path = os.path.join(d, "index.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(build_html(d))
    print(f"Generated executive dashboard -> {out_path}")
