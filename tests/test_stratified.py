import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from bi_lab.data import load_inputs, make_demo
from bi_lab.metrics import compare_ownership_stratified
from bi_lab.pipeline import run


class StratifiedTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        for frame, name in zip(make_demo(500, 31), ["g", "t", "h"], strict=True):
            frame.to_csv(self.root / f"{name}.csv", index=False)
        self.dim, self.fact, _ = load_inputs(self.root / "g.csv", self.root / "t.csv", self.root / "h.csv")

    def tearDown(self):
        self.temp.cleanup()

    def test_columns_and_holm_range(self):
        out = compare_ownership_stratified(self.dim, self.fact)
        for col in ["measure_id", "hospital_type", "government_n", "private_n", "difference_gov_minus_private",
                    "ci_low", "ci_high", "p_raw", "p_holm", "note"]:
            self.assertIn(col, out)
        self.assertTrue(out.p_holm.dropna().between(0, 1).all())
        ok = out.dropna(subset=["difference_gov_minus_private"])
        self.assertFalse(ok.empty)
        self.assertTrue((ok.ci_low <= ok.difference_gov_minus_private).all())
        self.assertTrue((ok.difference_gov_minus_private <= ok.ci_high).all())

    def test_matches_manual_welch_difference(self):
        out = compare_ownership_stratified(self.dim, self.fact)
        row = out[(out.measure_id == "OP-18b") & (out.hospital_type == "Acute Care Hospitals")].iloc[0]
        d = self.fact[(self.fact.measure_id == "OP-18b") & (self.fact.status == "observed")].merge(
            self.dim, on="facility_id")
        d = d[d.hospital_type == "Acute Care Hospitals"]
        a = d[d.ownership_group == "government"].value
        b = d[d.ownership_group.isin(["private_nonprofit", "private_forprofit"])].value
        self.assertAlmostEqual(row.difference_gov_minus_private, a.mean() - b.mean())
        self.assertEqual((row.government_n, row.private_n), (len(a), len(b)))

    def test_small_strata_not_estimated(self):
        out = compare_ownership_stratified(self.dim, self.fact, min_group=10_000)
        self.assertTrue(out.difference_gov_minus_private.isna().all())
        self.assertTrue(out.note.str.contains("Insufficient").all())

    def test_pipeline_writes_stratified_file(self):
        r = self.root / "run"
        run(self.root / "g.csv", self.root / "t.csv", self.root / "h.csv", r, "synthetic_demo", "DEMO-ONLY",
            quick=True, boot=20, skip_model=True)
        self.assertTrue((r / "ownership_by_hospital_type.csv").is_file())


if __name__ == "__main__":
    unittest.main()
