import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from scripts.analyze import ROOT, load, summarize


class DistrictTests(unittest.TestCase):
    def setUp(self):
        self.rows = load(ROOT / "districts.csv")
        self.stats = summarize(self.rows)

    def test_population_and_unit(self):
        first = self.rows[0]
        self.assertAlmostEqual(first["density15"], 90.5 * 10000 / 41.86)
        self.assertAlmostEqual(self.stats["years"]["2014"]["population_10k"], 2151.6)
        self.assertAlmostEqual(self.stats["years"]["2015"]["population_10k"], 2170.5)

    def test_different_leaders(self):
        def top_two(field):
            return {r["district"] for r in sorted(self.rows, key=lambda r: -r[field])[:2]}
        self.assertEqual(top_two("density15"), {"Xicheng", "Dongcheng"})
        self.assertEqual(top_two("pm15"), {"Daxing", "Fangshan"})

    def test_every_district_declined(self):
        self.assertTrue(all(r["change"] < 0 for r in self.rows))
        self.assertAlmostEqual(min(r["change"] for r in self.rows), -14.)

    def test_means_are_distinct(self):
        y = self.stats["years"]["2015"]
        self.assertAlmostEqual(y["district_mean"], 80.79375)
        self.assertAlmostEqual(y["population_weighted"], 82.9857221838)

    def test_correlation_is_on_raw_density(self):
        y = self.stats["years"]["2015"]
        self.assertAlmostEqual(y["pearson"][0], .2044237575)
        self.assertAlmostEqual(y["spearman"][0], .5764705882)
        self.assertNotAlmostEqual(y["pearson"][0] ** 2, y["log_regression"]["r2"])

    def test_median_overlay(self):
        self.assertEqual(len(self.stats["high_high"]), 7)
        self.assertAlmostEqual(self.stats["pm_median"], 82.2)

    def test_duplicate_identifier(self):
        with (ROOT / "districts.csv").open(encoding="utf-8") as file:
            table = list(csv.reader(file))
        table[2][0] = table[1][0]
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.csv"
            with path.open("w", newline="", encoding="utf8") as f:
                csv.writer(f).writerows(table)
            with self.assertRaises(ValueError):
                load(path)

    def test_reference_summary(self):
        ref = json.loads((ROOT / "docs/stats.json").read_text(encoding="utf-8"))
        for year in ("2014", "2015"):
            got = self.stats["years"][year]
            for field in ("district_mean", "population_weighted", "pearson", "spearman"):
                np.testing.assert_allclose(got[field], ref["years"][year][field], atol=1e-9)


if __name__ == "__main__":
    unittest.main()
