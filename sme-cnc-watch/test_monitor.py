import unittest
from pathlib import Path
from monitor import fit_standardizer, apply_standardizer, run_pipeline
from report import generate_report


class TestMonitor(unittest.TestCase):
    def test_standardizer_handles_zero_variance(self):
        X = [[5.0, 1.0], [5.0, 3.0]]
        means, stds = fit_standardizer(X)
        Xs = apply_standardizer(X, means, stds)
        self.assertEqual(Xs[0][0], 0.0)
        self.assertAlmostEqual(Xs[0][1], -1.0)
        self.assertAlmostEqual(Xs[1][1], 1.0)

    def test_gd_converges_and_beats_baselines(self):
        res = run_pipeline(n_runs=220, seed=42)
        losses = res["losses"]
        self.assertLess(losses[-1], losses[0])
        self.assertLess(res["best"]["cost"], res["reactive_cost"])
        self.assertLess(res["best"]["cost"], res["fixed_sched_cost"])
        self.assertLessEqual(res["best"]["cost"], res["naive_050"]["cost"])

    def test_report_builds(self):
        out = Path(__file__).parent / "report.html"
        generate_report(out)
        text = out.read_text(encoding="utf-8")
        self.assertIn("SME CNC Watch", text)
        self.assertIn("<svg", text)


if __name__ == "__main__":
    unittest.main()
