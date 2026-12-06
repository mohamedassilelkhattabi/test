"""Low-data CNC tool-wear monitor and cost-optimal maintenance threshold selector."""

import csv
import math
import random
from pathlib import Path

FEATURES = ("spindle_load_pct", "vibration_rms_g", "temp_c", "acoustic_db")


def generate_sme_dataset(n_runs=220, seed=42):
    """Simulate an SME CNC job shop with gradual tool wear and ~18% failure risk."""
    rng = random.Random(seed)
    rows = []
    for run_id in range(1, n_runs + 1):
        wear = min(1.0, ((run_id % 35) / 34.0) + rng.uniform(-0.08, 0.08))
        wear = max(0.0, wear)
        load = 52.0 + 28.0 * wear + rng.gauss(0, 3.2)
        vib = 0.35 + 0.95 * (wear ** 1.4) + rng.gauss(0, 0.08)
        temp = 38.0 + 22.0 * wear + rng.gauss(0, 2.0)
        acoustic = 64.0 + 18.0 * wear + rng.gauss(0, 2.2)
        # True log-odds driven by combined mechanical wear signals
        logit = -4.2 + 0.07 * (load - 65) + 3.1 * (vib - 0.8) + 0.09 * (temp - 50) + 0.08 * (acoustic - 72)
        prob = 1.0 / (1.0 + math.exp(-logit))
        fault = 1 if rng.random() < prob else 0
        rows.append({
            "run_id": run_id,
            "spindle_load_pct": round(load, 2),
            "vibration_rms_g": round(max(0.05, vib), 3),
            "temp_c": round(temp, 2),
            "acoustic_db": round(acoustic, 2),
            "tool_fault": fault,
        })
    return rows


def save_csv(rows, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fields = ["run_id", *FEATURES, "tool_fault"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def fit_standardizer(X):
    n = len(X)
    if n == 0:
        raise ValueError("Cannot standardize empty dataset")
    d = len(X[0])
    means = [sum(row[j] for row in X) / n for j in range(d)]
    stds = []
    for j in range(d):
        var = sum((row[j] - means[j]) ** 2 for row in X) / n
        stds.append(math.sqrt(var) if var > 1e-12 else 1.0)
    return means, stds


def apply_standardizer(X, means, stds):
    return [[(row[j] - means[j]) / stds[j] for j in range(len(means))] for row in X]


def _sigmoid(z):
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    ez = math.exp(z)
    return ez / (1.0 + ez)


def train_logistic_gd(X, y, lr=0.15, epochs=400, l2=0.01):
    """Train L2-regularized logistic regression via batch gradient descent."""
    n, d = len(X), len(X[0])
    w = [0.0] * d
    b = 0.0
    losses = []
    for _ in range(epochs):
        gw = [0.0] * d
        gb = 0.0
        loss = 0.0
        for xi, yi in zip(X, y):
            p = _sigmoid(sum(wj * xij for wj, xij in zip(w, xi)) + b)
            p_clip = min(max(p, 1e-12), 1.0 - 1e-12)
            loss -= yi * math.log(p_clip) + (1 - yi) * math.log(1.0 - p_clip)
            err = p - yi
            gb += err
            for j in range(d):
                gw[j] += err * xi[j]
        loss = loss / n + 0.5 * l2 * sum(wj * wj for wj in w)
        losses.append(loss)
        b -= lr * (gb / n)
        for j in range(d):
            w[j] -= lr * (gw[j] / n + l2 * w[j])
    return w, b, losses


def predict_probs(X, w, b):
    return [_sigmoid(sum(wj * xij for wj, xij in zip(w, xi)) + b) for xi in X]


def eval_threshold(probs, y, thr, scrap_cost=140.0, downtime_cost=320.0, change_cost=45.0):
    """Compute confusion counts and total SME operating cost at probability threshold thr."""
    tp = fp = tn = fn = 0
    for p, yi in zip(probs, y):
        pred = 1 if p >= thr else 0
        if pred == 1 and yi == 1:
            tp += 1
        elif pred == 1 and yi == 0:
            fp += 1
        elif pred == 0 and yi == 1:
            fn += 1
        else:
            tn += 1
    # Planned change avoids scrap/downtime; missed fault incurs full scrap + downtime
    cost = (tp + fp) * change_cost + fn * (scrap_cost + downtime_cost)
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    return {"thr": round(thr, 2), "tp": tp, "fp": fp, "tn": tn, "fn": fn,
            "cost": round(cost, 2), "recall": round(recall, 3), "precision": round(precision, 3)}


def spc_z_flags(X_std, z_limit=2.0):
    """Simple multivariate SPC indicator: max absolute feature z-score per run."""
    scores = [max(abs(v) for v in row) for row in X_std]
    return scores, [s >= z_limit for s in scores]


def run_pipeline(n_runs=220, seed=42):
    rows = generate_sme_dataset(n_runs=n_runs, seed=seed)
    X = [[r[f] for f in FEATURES] for r in rows]
    y = [r["tool_fault"] for r in rows]

    # Chronological 70/30 split mirrors real shop deployment (train past -> predict future)
    split = int(0.7 * len(rows))
    X_tr, y_tr = X[:split], y[:split]
    X_te, y_te = X[split:], y[split:]

    means, stds = fit_standardizer(X_tr)
    X_tr_s = apply_standardizer(X_tr, means, stds)
    X_te_s = apply_standardizer(X_te, means, stds)

    w, b, losses = train_logistic_gd(X_tr_s, y_tr)
    probs_te = predict_probs(X_te_s, w, b)
    spc_scores, spc_alarms = spc_z_flags(X_te_s)

    sweep = [eval_threshold(probs_te, y_te, 0.05 * k) for k in range(2, 19)]
    best = min(sweep, key=lambda m: m["cost"])
    naive_050 = eval_threshold(probs_te, y_te, 0.50)
    reactive_cost = sum(y_te) * (140.0 + 320.0)
    # Fixed schedule: replace every 10 runs regardless of sensor readings
    fixed_sched_cost = (len(y_te) // 10) * 45.0 + sum(
        1 for i, yi in enumerate(y_te) if yi == 1 and (i % 10 != 0)
    ) * (140.0 + 320.0)

    return {
        "rows": rows,
        "test_rows": rows[split:],
        "test_probs": probs_te,
        "spc_scores": spc_scores,
        "spc_alarms": spc_alarms,
        "weights": dict(zip(FEATURES, [round(v, 3) for v in w])),
        "losses": losses,
        "sweep": sweep,
        "best": best,
        "naive_050": naive_050,
        "reactive_cost": round(reactive_cost, 2),
        "fixed_sched_cost": round(fixed_sched_cost, 2),
    }


if __name__ == "__main__":
    res = run_pipeline()
    out_csv = Path(__file__).parent / "sme_cnc_runs.csv"
    save_csv(res["rows"], out_csv)
    print(f"Saved {len(res['rows'])} runs -> {out_csv.name}")
    print(f"Weights: {res['weights']}")
    print(f"Reactive cost: ${res['reactive_cost']} | Fixed-schedule cost: ${res['fixed_sched_cost']}")
    print(f"Naive 0.50 AI cost: ${res['naive_050']['cost']} | Cost-Optimal AI (thr={res['best']['thr']}): ${res['best']['cost']}")
