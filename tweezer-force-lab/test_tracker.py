import math
import random
import unittest
from pathlib import Path
from tracker import PX_TO_UM, render_bead_frame, track_bead_subpixel, calibrate_equipartition, analyze_experiment
from report import generate_report


class TestTracker(unittest.TestCase):
    def test_subpixel_centroid_accuracy(self):
        rng = random.Random(1)
        tx, ty = 17.34, 14.81
        frame = render_bead_frame(tx, ty, rng)
        ex, ey = track_bead_subpixel(frame)
        err = math.hypot(ex - tx, ey - ty)
        self.assertLess(err, 0.12)

    def test_equipartition_recovers_stiffness(self):
        rng = random.Random(2)
        k_true = 25.0
        std_px = math.sqrt(0.004116 / k_true) / PX_TO_UM
        xs = [10.5 + rng.gauss(0.0, std_px) for _ in range(400)]
        k_est, _ = calibrate_equipartition(xs)
        self.assertAlmostEqual(k_est, k_true, delta=5.0)

    def test_polysorbate_reduces_sticking_force(self):
        res = analyze_experiment()
        self.assertLess(res["tracking_rmse_px"], 0.12)
        self.assertGreater(res["summary"][0]["mean_pn"], res["summary"][-1]["mean_pn"] * 2.0)
        self.assertGreater(res["ols_r2"], 0.85)

    def test_report_builds(self):
        out = Path(__file__).parent / "report.html"
        generate_report(out)
        text = out.read_text(encoding="utf-8")
        self.assertIn("Tweezer Force Lab", text)
        self.assertIn("<svg", text)


if __name__ == "__main__":
    unittest.main()
