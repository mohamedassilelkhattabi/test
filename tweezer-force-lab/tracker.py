"""Optical-tweezers video bead tracker, equipartition calibrator, and force-curve analyzer."""

import math
import random
import statistics

KBT_PN_UM = 0.004116  # Boltzmann constant * 298.15 K in pN * um
PX_TO_UM = 0.05       # 50 nm/pixel microscope calibration


def render_bead_frame(x_px, y_px, rng, size=38, sigma_px=2.0, amp=180.0, bg=30.0, noise_std=4.0):
    """Render a synthetic 2D grayscale microscopy frame of a trapped microsphere."""
    inv_2s2 = 1.0 / (2.0 * sigma_px * sigma_px)
    frame = []
    for r in range(size):
        dy2 = (r - y_px) ** 2
        row = []
        for c in range(size):
            val = bg + amp * math.exp(-((c - x_px) ** 2 + dy2) * inv_2s2) + rng.gauss(0.0, noise_std)
            row.append(max(0.0, min(255.0, val)))
        frame.append(row)
    return frame


def track_bead_subpixel(frame):
    """Background-subtracted intensity-weighted centroid for sub-pixel bead tracking."""
    size = len(frame)
    border = [frame[0][c] for c in range(size)] + [frame[-1][c] for c in range(size)]
    bg = statistics.median(border)
    peak = max(max(row) for row in frame)
    # Threshold at bg + 20% of dynamic range to suppress flat-field camera noise bias
    thresh = bg + 0.20 * max(1.0, peak - bg)
    w_sum = wx_sum = wy_sum = 0.0
    for r, row in enumerate(frame):
        for c, val in enumerate(row):
            if val > thresh:
                w = val - bg
                w_sum += w
                wx_sum += c * w
                wy_sum += r * w
    if w_sum <= 0.0:
        raise ValueError("No bead signal above background threshold")
    return wx_sum / w_sum, wy_sum / w_sum


def calibrate_equipartition(xs_px, px_to_um=PX_TO_UM):
    """Recover trap stiffness k (pN/um) from Brownian variance: k = kBT / Var(x)."""
    mean_x = sum(xs_px) / len(xs_px)
    var_um2 = sum(((x - mean_x) * px_to_um) ** 2 for x in xs_px) / (len(xs_px) - 1)
    if var_um2 <= 0.0:
        raise ValueError("Zero variance in calibration trajectory")
    return KBT_PN_UM / var_um2, mean_x


def simulate_trial(conc_pct, k_true=25.0, n_cal=150, n_pull=36, seed=0):
    """Simulate calibration + wall pull-off video frames at a given polysorbate % (w/v)."""
    rng = random.Random(seed)
    x0, y0 = 10.5, 18.5
    thermal_std_px = math.sqrt(KBT_PN_UM / k_true) / PX_TO_UM

    cal_frames, true_cal_x = [], []
    for _ in range(n_cal):
        xt = x0 + rng.gauss(0.0, thermal_std_px)
        yt = y0 + rng.gauss(0.0, thermal_std_px)
        true_cal_x.append(xt)
        cal_frames.append(render_bead_frame(xt, yt, rng))

    # Surfactant passivation reduces protein-silicone adhesion exponentially with concentration
    f_peak_true = 16.0 * math.exp(-conc_pct / 0.035) + 2.0
    max_dx_px = (f_peak_true / k_true) / PX_TO_UM

    pull_frames, true_pull_x = [], []
    snap_step = int(0.68 * n_pull)
    for step in range(n_pull):
        if step <= snap_step:
            ramp = (step / snap_step) ** 1.35
            dx_px = max_dx_px * ramp
        else:
            # Post-snapback damped ring-down back to trap center
            dx_px = max_dx_px * 0.08 * math.exp(-(step - snap_step) * 0.6)
        xt = x0 + dx_px + rng.gauss(0.0, thermal_std_px)
        yt = y0 + rng.gauss(0.0, thermal_std_px)
        true_pull_x.append(xt)
        pull_frames.append(render_bead_frame(xt, yt, rng))

    return {
        "conc_pct": conc_pct,
        "k_true": k_true,
        "f_peak_true": f_peak_true,
        "cal_frames": cal_frames,
        "true_cal_x": true_cal_x,
        "pull_frames": pull_frames,
        "true_pull_x": true_pull_x,
    }


def fit_ols_line(xs, ys):
    """Ordinary Least Squares y = b0 + b1*x via 2x2 normal equations."""
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    b1 = sxy / sxx if sxx > 1e-12 else 0.0
    b0 = my - b1 * mx
    ss_tot = sum((y - my) ** 2 for y in ys)
    ss_res = sum((y - (b0 + b1 * x)) ** 2 for x, y in zip(xs, ys))
    r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 1e-12 else 1.0
    return b0, b1, r2


def analyze_experiment(concs=(0.00, 0.01, 0.02, 0.05, 0.10), n_reps=3, seed=7):
    """Run multi-concentration sweep, track frames, calibrate k, and fit force reduction."""
    trial_results = []
    sq_err_sum, count_px = 0.0, 0

    for ci, conc in enumerate(concs):
        for rep in range(n_reps):
            sim = simulate_trial(conc, seed=seed + ci * 100 + rep)
            est_cal_x = [track_bead_subpixel(f)[0] for f in sim["cal_frames"]]
            est_pull_pts = [track_bead_subpixel(f) for f in sim["pull_frames"]]
            est_pull_x = [p[0] for p in est_pull_pts]

            for t, e in zip(sim["true_cal_x"] + sim["true_pull_x"], est_cal_x + est_pull_x):
                sq_err_sum += (t - e) ** 2
                count_px += 1

            k_est, x_eq = calibrate_equipartition(est_cal_x)
            forces_pn = [k_est * (x - x_eq) * PX_TO_UM for x in est_pull_x]
            f_peak_est = max(forces_pn)
            peak_idx = forces_pn.index(f_peak_est)

            trial_results.append({
                "conc_pct": conc,
                "rep": rep + 1,
                "k_true": sim["k_true"],
                "k_est": round(k_est, 2),
                "f_peak_true": round(sim["f_peak_true"], 2),
                "f_peak_est": round(f_peak_est, 2),
                "forces_pn": [round(v, 2) for v in forces_pn],
                "peak_frame": sim["pull_frames"][peak_idx] if ci in (0, 3) and rep == 0 else None,
                "peak_xy": est_pull_pts[peak_idx],
            })

    summary = []
    for conc in concs:
        vals = [t["f_peak_est"] for t in trial_results if t["conc_pct"] == conc]
        mean_f = statistics.mean(vals)
        std_f = statistics.stdev(vals) if len(vals) > 1 else 0.0
        summary.append({"conc_pct": conc, "mean_pn": round(mean_f, 2), "std_pn": round(std_f, 2)})

    # Log-linear OLS fit: ln(F_peak) = b0 + b1 * conc
    b0, b1, r2 = fit_ols_line(
        [t["conc_pct"] for t in trial_results],
        [math.log(max(0.1, t["f_peak_est"])) for t in trial_results],
    )
    return {
        "tracking_rmse_px": round(math.sqrt(sq_err_sum / count_px), 4),
        "trials": trial_results,
        "summary": summary,
        "ols_b0": round(b0, 3),
        "ols_b1": round(b1, 3),
        "ols_r2": round(r2, 3),
    }


if __name__ == "__main__":
    out = analyze_experiment()
    print(f"Sub-pixel tracking RMSE: {out['tracking_rmse_px']} px")
    for s in out["summary"]:
        print(f"Polysorbate {s['conc_pct']:.2f}% -> Peak sticking force: {s['mean_pn']} +/- {s['std_pn']} pN")
    print(f"Log-linear OLS fit: ln(F) = {out['ols_b0']} + ({out['ols_b1']})*conc, R^2 = {out['ols_r2']}")
