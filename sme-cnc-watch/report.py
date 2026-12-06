"""Generate a standalone HTML + inline SVG report for the SME CNC Tool-Wear Monitor."""

from pathlib import Path
from monitor import run_pipeline


def _polyline(pts, color, width=2.5):
    coords = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    return f'<polyline fill="none" stroke="{color}" stroke-width="{width}" points="{coords}"/>'


def build_cost_svg(sweep, best, reactive_cost, fixed_cost):
    w, h, pad = 540, 260, 48
    max_c = max(max(m["cost"] for m in sweep), reactive_cost, fixed_cost) * 1.1
    xs = [pad + (m["thr"] - 0.1) / 0.8 * (w - 2 * pad) for m in sweep]
    ys = [h - pad - (m["cost"] / max_c) * (h - 2 * pad) for m in sweep]
    bx = pad + (best["thr"] - 0.1) / 0.8 * (w - 2 * pad)
    by = h - pad - (best["cost"] / max_c) * (h - 2 * pad)
    fy = h - pad - (fixed_cost / max_c) * (h - 2 * pad)
    return f"""<svg viewBox="0 0 {w} {h}" class="chart">
      <line x1="{pad}" y1="{h-pad}" x2="{w-pad}" y2="{h-pad}" stroke="#94a3b8"/>
      <line x1="{pad}" y1="{pad}" x2="{pad}" y2="{h-pad}" stroke="#94a3b8"/>
      <line x1="{pad}" y1="{fy:.1f}" x2="{w-pad}" y2="{fy:.1f}" stroke="#f97316" stroke-dasharray="5,4"/>
      <text x="{w-pad-4}" y="{fy-6:.1f}" text-anchor="end" fill="#c2410c" font-size="11">Fixed Schedule (${fixed_cost:.0f})</text>
      {_polyline(list(zip(xs, ys)), "#2563eb")}
      <circle cx="{bx:.1f}" cy="{by:.1f}" r="5.5" fill="#16a34a"/>
      <text x="{bx+8:.1f}" y="{by-8:.1f}" fill="#15803d" font-size="11" font-weight="700">Optimal thr={best['thr']} (${best['cost']:.0f})</text>
      <text x="{w/2}" y="{h-12}" text-anchor="middle" fill="#475569" font-size="12">Fault Probability Threshold</text>
      <text x="16" y="{h/2}" transform="rotate(-90 16 {h/2})" text-anchor="middle" fill="#475569" font-size="12">Holdout Cost ($)</text>
    </svg>"""


def build_drift_svg(test_rows, probs, thr):
    w, h, pad = 540, 260, 48
    n = len(test_rows)
    xs = [pad + i / max(1, n - 1) * (w - 2 * pad) for i in range(n)]
    ys = [h - pad - p * (h - 2 * pad) for p in probs]
    ty = h - pad - thr * (h - 2 * pad)
    fault_dots = "".join(
        f'<circle cx="{xs[i]:.1f}" cy="{ys[i]:.1f}" r="3.5" fill="#dc2626"/>'
        for i, r in enumerate(test_rows) if r["tool_fault"] == 1
    )
    return f"""<svg viewBox="0 0 {w} {h}" class="chart">
      <line x1="{pad}" y1="{h-pad}" x2="{w-pad}" y2="{h-pad}" stroke="#94a3b8"/>
      <line x1="{pad}" y1="{pad}" x2="{pad}" y2="{h-pad}" stroke="#94a3b8"/>
      <line x1="{pad}" y1="{ty:.1f}" x2="{w-pad}" y2="{ty:.1f}" stroke="#16a34a" stroke-dasharray="5,4"/>
      <text x="{w-pad-4}" y="{ty-6:.1f}" text-anchor="end" fill="#15803d" font-size="11">Trigger Maintenance (p ≥ {thr})</text>
      {_polyline(list(zip(xs, ys)), "#0f172a", 1.8)}
      {fault_dots}
      <text x="{w/2}" y="{h-12}" text-anchor="middle" fill="#475569" font-size="12">Test Machining Runs (Red = Actual Fault)</text>
      <text x="16" y="{h/2}" transform="rotate(-90 16 {h/2})" text-anchor="middle" fill="#475569" font-size="12">Predicted Risk</text>
    </svg>"""


def generate_report(out_path=None):
    res = run_pipeline()
    out_path = Path(out_path or Path(__file__).parent / "report.html")
    best = res["best"]
    savings = res["fixed_sched_cost"] - best["cost"]
    pct_saved = 100.0 * savings / res["fixed_sched_cost"] if res["fixed_sched_cost"] else 0.0
    weights_html = "".join(
        f"<tr><td><code>{k}</code></td><td>{v:+.3f}</td></tr>" for k, v in res["weights"].items()
    )
    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>SME CNC Watch — #Research00008 Portfolio</title>
<style>
  body{{font-family:system-ui,sans-serif;max-width:1120px;margin:2rem auto;padding:0 1.2rem;color:#0f172a;background:#f8fafc}}
  h1{{margin-bottom:.25rem}} .sub{{color:#475569;margin-top:0}}
  .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:1rem;margin:1.2rem 0}}
  .card{{background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:1rem}}
  .num{{font-size:1.6rem;font-weight:700;color:#0f172a}} .label{{font-size:.82rem;color:#64748b}}
  .charts{{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:1rem}}
  .chart{{width:100%;height:auto;background:#fff;border:1px solid #e2e8f0;border-radius:10px}}
  table{{border-collapse:collapse;width:100%;background:#fff;border:1px solid #e2e8f0}}
  th,td{{text-align:left;padding:.5rem .75rem;border-bottom:1px solid #e2e8f0}}
</style></head><body>
  <h1>SME CNC Watch: Low-Data Predictive Maintenance</h1>
  <p class="sub">Prepared for Purdue SURF #Research00008 (LAMM Lab) · Pure Python (Calculus + Linear Algebra + IE Cost Optimization)</p>
  <div class="grid">
    <div class="card"><div class="label">Reactive Run-to-Failure Cost</div><div class="num">${res['reactive_cost']:.0f}</div></div>
    <div class="card"><div class="label">Fixed-Schedule Cost (Every 10 Runs)</div><div class="num">${res['fixed_sched_cost']:.0f}</div></div>
    <div class="card"><div class="label">Cost-Optimal AI (thr={best['thr']})</div><div class="num" style="color:#16a34a">${best['cost']:.0f}</div></div>
    <div class="card"><div class="label">Savings vs Fixed Schedule</div><div class="num" style="color:#2563eb">{pct_saved:.1f}% (${savings:.0f})</div></div>
  </div>
  <div class="charts">
    <div><h3>1. IE Cost-Optimal Threshold Sweep</h3>{build_cost_svg(res['sweep'], best, res['reactive_cost'], res['fixed_sched_cost'])}</div>
    <div><h3>2. Holdout Risk Monitoring & Actual Faults</h3>{build_drift_svg(res['test_rows'], res['test_probs'], best['thr'])}</div>
  </div>
  <h3>Learned Sensor Weights (Standardized Features) & Confusion Matrix</h3>
  <div class="charts">
    <table><tr><th>Sensor Feature</th><th>Weight</th></tr>{weights_html}</table>
    <table><tr><th>Metric (thr={best['thr']})</th><th>Value</th></tr>
      <tr><td>TP / FP / TN / FN</td><td>{best['tp']} / {best['fp']} / {best['tn']} / {best['fn']}</td></tr>
      <tr><td>Fault Recall</td><td>{best['recall']*100:.1f}%</td></tr>
      <tr><td>Alarm Precision</td><td>{best['precision']*100:.1f}%</td></tr>
      <tr><td>Naive 0.50 Threshold Cost</td><td>${res['naive_050']['cost']:.0f}</td></tr>
    </table>
  </div>
</body></html>"""
    out_path.write_text(html, encoding="utf-8")
    return out_path


if __name__ == "__main__":
    p = generate_report()
    print(f"Generated {p}")
