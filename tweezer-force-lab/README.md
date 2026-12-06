# Tweezer Force Lab — Sub-Pixel Particle Tracking & Force Curves (`#Research00041`)

Built for **Purdue SURF `#Research00041` (LPII — Measuring the Forces of Injectable Drug Particles with Optical Tweezers)**.

## What This Code Does (Zero External Dependencies)
- **`tracker.py`**:
  - Generates noisy synthetic 38×38 microscope frames of a protein-coated microsphere in a harmonic optical trap (`k = 25.0 pN/μm`, `T = 298.15 K`) approaching a silicone-oil surface across polysorbate concentrations (`0.00%` to `0.10% w/v`).
  - Tracks bead centers to **sub-pixel precision** via background-subtracted intensity-weighted centroids.
  - Calibrates trap stiffness from Brownian fluctuations using the **Equipartition Theorem** (`k = k_B T / Var(x)`), converts displacement into piconewton force curves, and fits the surfactant dose-response using **Ordinary Least Squares** (2×2 normal equations).
- **`report.py`**: Renders `report.html` with tracked bead frame snapshots, pull-off force curves, and dose-response error bars.
- **`test_tracker.py`**: Verifies `< 0.12 px` tracking accuracy, stiffness recovery, and statistical fit (`R² > 0.85`).

## Run & Test
```bash
python tracker.py
python report.py
python -m unittest -v test_tracker.py
```
