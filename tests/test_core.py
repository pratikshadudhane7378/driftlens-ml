import json
import tempfile
import unittest
from pathlib import Path

from driftlens import analyze_files
from driftlens.cli import main


class AnalyzeFilesTests(unittest.TestCase):
    def compare(self, baseline, current, bins=10):
        with tempfile.TemporaryDirectory() as directory:
            baseline_path = Path(directory) / "baseline.csv"
            current_path = Path(directory) / "current.csv"
            baseline_path.write_text(baseline, encoding="utf-8")
            current_path.write_text(current, encoding="utf-8")
            return analyze_files(baseline_path, current_path, bins=bins)

    def test_numeric_shift_is_reported_with_means(self):
        report = self.compare(
            "value\n1\n2\n3\n4\n5\n",
            "value\n101\n102\n103\n104\n105\n",
        )
        feature = report["features"][0]
        self.assertEqual(feature["kind"], "numeric")
        self.assertGreaterEqual(feature["psi"], 0.2)
        self.assertEqual(feature["severity"], "high")
        self.assertEqual(feature["baseline_mean"], 3.0)
        self.assertEqual(feature["current_mean"], 103.0)
        self.assertEqual(report["overall_severity"], "high")

    def test_categorical_shift_and_missing_rate_are_reported(self):
        report = self.compare(
            "plan,region\nfree,west\nfree,east\npro,west\n",
            "plan,region\nenterprise,east\n,west\nenterprise,west\n",
        )
        feature = report["features"][0]
        self.assertEqual(feature["kind"], "categorical")
        self.assertGreater(feature["psi"], 0.2)
        self.assertAlmostEqual(feature["missing_rate_delta"], 1 / 3, places=6)

    def test_identical_data_has_zero_psi(self):
        report = self.compare("x\na\nb\n", "x\na\nb\n")
        self.assertEqual(report["features"][0]["psi"], 0.0)
        self.assertEqual(report["overall_severity"], "low")

    def test_mismatched_schema_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "identical column names"):
            self.compare("x\n1\n", "y\n1\n")

    def test_cli_writes_json_file(self):
        with tempfile.TemporaryDirectory() as directory:
            baseline = Path(directory) / "baseline.csv"
            current = Path(directory) / "current.csv"
            output = Path(directory) / "report.json"
            baseline.write_text("x\n1\n2\n", encoding="utf-8")
            current.write_text("x\n1\n2\n", encoding="utf-8")
            self.assertEqual(main([str(baseline), str(current), "--output", str(output)]), 0)
            self.assertEqual(json.loads(output.read_text(encoding="utf-8"))["overall_severity"], "low")

    def test_bins_must_be_at_least_two(self):
        with self.assertRaisesRegex(ValueError, "at least 2"):
            self.compare("x\n1\n", "x\n2\n", bins=1)


if __name__ == "__main__":
    unittest.main()
