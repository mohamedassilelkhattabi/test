# SME CNC Watch — Low-Data Predictive Maintenance (`#Research00008`)

Built for **Purdue SURF `#Research00008` (AI Implementation for Small and Medium Size Manufacturing Companies)**.

## Why This Matters for SMEs
Small and medium manufacturers rarely have millions of labeled rows or enterprise MLOps budgets. What they *do* have is ~150–250 machine runs and clear unit economics (`$45` planned tool change vs. `$460` unplanned scrap + downtime).

## What This Code Does (Zero External Dependencies)
- **`monitor.py`**:
  - Simulates 220 CNC runs (`spindle_load_pct`, `vibration_rms_g`, `temp_c`, `acoustic_db`) with progressive wear.
  - Trains an **L2-regularized Logistic Regression** model from scratch using **Calculus & Linear Algebra** (batch gradient descent, standardized features, chronological 70/30 train/test split).
  - Runs an **Industrial Engineering cost-optimization sweep** over decision thresholds instead of naively assuming `p >= 0.50`.
- **`report.py`**: Builds a standalone browser dashboard (`report.html`) with inline SVG charts comparing reactive, fixed-schedule, naive-AI, and cost-optimal-AI policies.
- **`test_monitor.py`**: Verifies gradient-descent convergence, edge cases, and cost savings over baselines.

## Run & Test
```bash
python monitor.py
python report.py
python -m unittest -v test_monitor.py
```
