"""Generate a standalone HTML + inline SVG lab report for Optical-Tweezers Force Tracking."""

import math
from pathlib import Path
from tracker import analyze_experiment


def _polyline(pts, color, width=2.5):
    coords = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    return f'<polyline fill="none" stroke="{color}" stroke-width="{width}" points="{coords}"/>'


def build_frame_svg(frame, xy, title):
    size = len(frame)
    cell = 8
    rects = []
    for r, row in enumerate(frame):
        for c, val in enumerate(row):
            g = int(max(0, min(255, val)))
            rects.append(f'<rect x="{c*cell}" y="{r*cell}" width="{cell}" height="{cell}" fill="rgb({g},{g},{g})"/>')
    cx, cy = xy[0] * cell + cell / 2, xy[1] * cell + cell / 2
    return f"""<div style="text-align:center">
      <svg viewBox="0 0 {size*cell} {size*cell}" style="width:190px;height:190px;border-radius:8px;border:1px solid #cbd5e1">
        {''.join(rects)}
        <line x1="{cx-10:.1f}" y1="{cy:.1f}" x2="{cx+10:.1f}" y2="{cy:.1f}" stroke="#22c55e" stroke-width="1.8"/>
        <line x1="{cx:.1f}" y1="{cy-10:.1f}" x2="{cx:.1f}" y2="{cy+10:.1f}" stroke="#22c55e" stroke-width="1.8"/>
      </svg>
      <div style="font-size:.82rem;color:#475569;margin-top:.35rem">{title}</div>
    </div>"""


def build_pull_svg(t0, t05):
    w, h, pad = 520, 260, 48
    f0, f5 = t0["forces_pn"], t05["forces_pn"]
    max_f = max(max(f0), max(f5)) * 1.15
    n = len(f0)
    xs = [pad + i / max(1, n - 1) * (w - 2 * pad) for i in range(n)]
    y0 = [h - pad - max(0.0, f) / max_f * (h - 2 * pad) for f in f0]
    y5 = [h - pad - max(0.0, f) / max_f * (h - 2 * pad) for f in f5]
    return f"""<svg viewBox="0 0 {w} {h}" class="chart">
      <line x1="{pad}" y1="{h-pad}" x2="{w-pad}" y2="{h-pad}" stroke="#94a3b8"/>
      <line x1="{pad}" y1="{pad}" x2="{pad}" y2="{h-pad}" stroke="#94a3b8"/>
      {_polyline(list(zip(xs, y0)), "#dc2626")}
      {_polyline(list(zip(xs, y5)), "#2563eb")}
      <text x="{w-pad}" y="28" text-anchor="end" fill="#dc2626" font-size="11" font-weight="700">0.00% Polysorbate (Peak {t0['f_peak_est']} pN)</text>
      <text x="{w-pad}" y="44" text-anchor="end" fill="#2563eb" font-size="11" font-weight="700">0.05% Polysorbate (Peak {t05['f_peak_est']} pN)</text>
      <text x="{w/2}" y="{h-12}" text-anchor="middle" fill="#475569" font-size="12">Pull-Off Video Frame Index</text>
      <text x="16" y="{h/2}" transform="rotate(-90 16 {h/2})" text-anchor="middle" fill="#475569" font-size="12">Force (pN)</text>
    </svg>"""


def build_dose_svg(summary, b0, b1, r2):
    w, h, pad = 520, 260, 48
    max_c = max(s["conc_pct"] for s in summary) or 0.1
    max_f = max(s["mean_pn"] + s["std_pn"] for s in summary) * 1.15
    pts = []
    bars = []
    for s in summary:
        x = pad + (s["conc_pct"] / max_c) * (w - 2 * pad)
        y = h - pad - (s["mean_pn"] / max_f) * (h - 2 * pad)
        dy = (s["std_pn"] / max_f) * (h - 2 * pad)
        bars.append(f'<line x1="{x:.1f}" y1="{y-dy:.1f}" x2="{x:.1f}" y2="{y+dy:.1f}" stroke="#0f172a" stroke-width="1.6"/>')
        bars.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="#0f172a"/>')
    for k in range(31):
        c = k / 30.0 * max_c
        f_fit = math.exp(b0 + b1 * c)
        pts.append((pad + (c / max_c) * (w - 2 * pad), h - pad - (f_fit / max_f) * (h - 2 * pad)))
    return f"""<svg viewBox="0 0 {w} {h}" class="chart">
      <line x1="{pad}" y1="{h-pad}" x2="{w-pad}" y2="{h-pad}" stroke="#94a3b8"/>
      <line x1="{pad}" y1="{pad}" x2="{pad}" y2="{h-pad}" stroke="#94a3b8"/>
      {_polyline(pts, "#16a34a", 2.2)}
      {''.join(bars)}
      <text x="{w-pad}" y="28" text-anchor="end" fill="#15803d" font-size="11" font-weight="700">OLS Exponential Fit (R² = {r2})</text>
      <text x="{w/2}" y="{h-12}" text-anchor="middle" fill="#475569" font-size="12">Polysorbate Concentration (% w/v)</text>
      <text x="16" y="{h/2}" transform="rotate(-90 16 {h/2})" text-anchor="middle" fill="#475569" font-size="12">Peak Sticking Force (pN)</text>
    </svg>"""


def generate_report(out_path=None):
    res = analyze_experiment()
    out_path = Path(out_path or Path(__file__).parent / "report.html")
    t0 = next(t for t in res["trials"] if t["conc_pct"] == 0.00 and t["rep"] == 1)
    t05 = next(t for t in res["trials"] if t["conc_pct"] == 0.05 and t["rep"] == 1)
    drop_pct = 100.0 * (res["summary"][0]["mean_pn"] - res["summary"][-1]["mean_pn"]) / res["summary"][0]["mean_pn"]
    rows_html = "".join(
        f"<tr><td>{s['conc_pct']:.2f}%</td><td>{s['mean_pn']} ± {s['std_pn']} pN</td></tr>"
        for s in res["summary"]
    )
    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Tweezer Force Lab — #Research00041 Portfolio</title>
<style>
  body{{font-family:system-ui,sans-serif;max-width:1120px;margin:2rem auto;padding:0 1.2rem;color:#0f172a;background:#f8fafc}}
  h1{{margin-bottom:.25rem}} .sub{{color:#475569;margin-top:0}}
  .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:1rem;margin:1.2rem 0}}
  .card{{background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:1rem}}
  .num{{font-size:1.6rem;font-weight:700}} .label{{font-size:.82rem;color:#64748b}}
  .charts{{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:1rem}}
  .chart{{width:100%;height:auto;background:#fff;border:1px solid #e2e8f0;border-radius:10px}}
  .frames{{display:flex;gap:1.5rem;flex-wrap:wrap;background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:1rem;align-items:center}}
  table{{border-collapse:collapse;width:100%;background:#fff;border:1px solid #e2e8f0}}
  th,td{{text-align:left;padding:.5rem .75rem;border-bottom:1px solid #e2e8f0}}
</style></head><body>
  <h1>Tweezer Force Lab: Sub-Pixel Particle Tracking & Force Extraction</h1>
  <p class="sub">Prepared for Purdue SURF #Research00041 (LPII) · Pure Python (Equipartition Calibration + Sub-Pixel Centroid + OLS)</p>
  <div class="grid">
    <div class="card"><div class="label">Sub-Pixel Tracking RMSE</div><div class="num">{res['tracking_rmse_px']} px</div></div>
    <div class="card"><div class="label">0.00% Polysorbate Sticking Force</div><div class="num" style="color:#dc2626">{res['summary'][0]['mean_pn']} pN</div></div>
    <div class="card"><div class="label">0.10% Polysorbate Sticking Force</div><div class="num" style="color:#16a34a">{res['summary'][-1]['mean_pn']} pN</div></div>
    <div class="card"><div class="label">Sticking Force Reduction</div><div class="num" style="color:#2563eb">{drop_pct:.1f}% (R²={res['ols_r2']})</div></div>
  </div>
  <h3>1. Synthetic Microscope Video Tracking (Green Crosshair = Tracked Centroid)</h3>
  <div class="frames">
    {build_frame_svg(t0['peak_frame'], t0['peak_xy'], f"0.00% Polysorbate Peak Pull-Off (x={t0['peak_xy'][0]:.2f} px)")}
    {build_frame_svg(t05['peak_frame'], t05['peak_xy'], f"0.05% Polysorbate Peak Pull-Off (x={t05['peak_xy'][0]:.2f} px)")}
  </div>
  <div class="charts" style="margin-top:1rem">
    <div><h3>2. Pull-Off Force Curve (Calibrated via Equipartition)</h3>{build_pull_svg(t0, t05)}</div>
    <div><h3>3. Polysorbate Dose-Response (±1 SD, n=3 Replicates)</h3>{build_dose_svg(res['summary'], res['ols_b0'], res['ols_b1'], res['ols_r2'])}</div>
  </div>
  <h3>Replicate Summary (k_true = {res['trials'][0]['k_true']} pN/μm)</h3>
  <table><tr><th>Polysorbate (% w/v)</th><th>Mean Peak Force ± SD</th></tr>{rows_html}</table>
</body></html>"""
    out_path.write_text(html, encoding="utf-8")
    return out_path


if __name__ == "__main__":
    p = generate_report()
    print(f"Generated {p}")
