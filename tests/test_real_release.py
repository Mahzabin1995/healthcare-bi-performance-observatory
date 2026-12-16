"""Tests added after running the supplied code against the real CMS release.

Each test pins a behaviour that the original fixture-only suite could not catch.
"""
import contextlib
import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

from bi_lab.data import load_inputs, make_demo, ownership_group, sha
from bi_lab.metrics import compare_ownership
from bi_lab.model import train_benchmark
from bi_lab.warehouse import create_warehouse, read_facilities, read_facts


def write_demo(root, n=120, seed=17, underscore_ids=False):
    g, t, h = make_demo(n, seed)
    if underscore_ids:
        t = t.copy()
        t["Measure ID"] = t["Measure ID"].str.replace("-", "_", regex=False)
    for frame, name in [(g, "g"), (t, "t"), (h, "h")]:
        frame.to_csv(root / f"{name}.csv", index=False)
    return root / "g.csv", root / "t.csv", root / "h.csv"


class MeasureIdTests(unittest.TestCase):
    def test_underscore_measure_ids_match_hyphenated(self):
        # The live CMS file publishes OP_18b / OP_22, the code stores OP-18b / OP-22.
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            ref = load_inputs(*write_demo(Path(a)))
            alt = load_inputs(*write_demo(Path(b), underscore_ids=True))
        pd.testing.assert_frame_equal(ref[1], alt[1])
        self.assertEqual(set(alt[1].measure_id) & {"OP-18b", "OP-22"}, {"OP-18b", "OP-22"})

    def test_unrelated_underscore_ids_still_dropped(self):
        with tempfile.TemporaryDirectory() as d:
            g, t, h = make_demo(100, 3)
            extra = t.iloc[:5].copy()
            extra["Measure ID"] = "SEP_1"
            pd.concat([t, extra]).to_csv(Path(d) / "t.csv", index=False)
            g.to_csv(Path(d) / "g.csv", index=False)
            h.to_csv(Path(d) / "h.csv", index=False)
            _, fact, _ = load_inputs(Path(d) / "g.csv", Path(d) / "t.csv", Path(d) / "h.csv")
        self.assertNotIn("SEP-1", set(fact.measure_id))
        self.assertEqual(len(fact), 800)

    def test_federal_systems_stay_visible_as_other(self):
        for raw in ["Veterans Health Administration", "Department of Defense", "Tribal", "Physician"]:
            self.assertEqual(ownership_group(raw), "other_or_unknown")
        self.assertEqual(ownership_group("Government - Federal"), "government")


class ShaTests(unittest.TestCase):
    def test_sha_matches_hashlib_and_streams(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.bin"
            payload = b"abc" * 1_000_003
            p.write_bytes(payload)
            self.assertEqual(sha(p), hashlib.sha256(payload).hexdigest())


class ClusterIntervalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.dim, self.fact, _ = load_inputs(*write_demo(self.root, 400, 5))

    def tearDown(self):
        self.temp.cleanup()

    def test_state_cluster_interval_columns_and_order(self):
        out = compare_ownership(self.dim, self.fact, seed=1, n_boot=200)
        for col in ["ci_low_state_cluster", "ci_high_state_cluster", "n_states"]:
            self.assertIn(col, out)
        ok = out.dropna(subset=["ci_low_state_cluster"])
        self.assertFalse(ok.empty)
        self.assertTrue((ok.ci_low_state_cluster <= ok.ci_high_state_cluster).all())
        self.assertTrue(
            ((ok.difference_gov_minus_private >= ok.ci_low_state_cluster - 5)
             & (ok.difference_gov_minus_private <= ok.ci_high_state_cluster + 5)).all())

    def test_state_cluster_interval_deterministic(self):
        a = compare_ownership(self.dim, self.fact, seed=9, n_boot=100)
        b = compare_ownership(self.dim, self.fact, seed=9, n_boot=100)
        pd.testing.assert_frame_equal(a, b)

    def test_small_groups_not_estimated(self):
        out = compare_ownership(self.dim, self.fact, seed=1, n_boot=50, min_group=10_000)
        self.assertTrue(out.ci_low_state_cluster.isna().all())


class PairedBaselineTests(unittest.TestCase):
    def test_selected_vs_median_reported(self):
        with tempfile.TemporaryDirectory() as d:
            dim, fact, _ = load_inputs(*write_demo(Path(d), 300, 8))
        meta, *_ = train_benchmark(dim, fact, "facility", 42, True)
        block = meta["selected_vs_median"]
        if meta["selected_model"] == "median":
            self.assertIsNone(block["mean_mae_difference"])
        else:
            self.assertLessEqual(block["ci_low"], block["mean_mae_difference"])
            self.assertLessEqual(block["mean_mae_difference"], block["ci_high"])
        json.dumps(meta, allow_nan=False)


class CliTests(unittest.TestCase):
    def run_cli(self, *argv):
        from bi_lab import __main__ as cli
        buf = io.StringIO()
        with mock.patch.object(sys, "argv", ["bi_lab", *map(str, argv)]), contextlib.redirect_stdout(buf):
            cli.main()
        return buf.getvalue()

    def test_demo_run_extras_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.run_cli("demo", "--out", root / "demo", "--facilities", 120, "--seed", 3)
            out = self.run_cli(
                "run", "--general", root / "demo/general.csv", "--timely", root / "demo/timely.csv",
                "--hrrp", root / "demo/hrrp.csv", "--kind", "synthetic_demo", "--release", "DEMO-ONLY",
                "--out", root / "run", "--quick", "--boot", 20)
            self.assertIn("synthetic_demo", out)
            report = json.loads((root / "run/report.json").read_text())
            self.assertEqual(report["data_kind"], "synthetic_demo")
            self.run_cli("run", "--general", root / "demo/general.csv", "--timely", root / "demo/timely.csv",
                         "--hrrp", root / "demo/hrrp.csv", "--kind", "synthetic_demo", "--release", "DEMO-ONLY",
                         "--out", root / "run_state", "--quick", "--boot", 20, "--split", "state", "--skip-model")
            self.assertFalse((root / "run_state/model_metrics.csv").exists())
            self.run_cli("extras", "--adoption", root / "demo/adoption.csv", "--payer", root / "demo/payer.csv",
                         "--kind", "synthetic_demo", "--out", root / "extras")
            self.assertTrue((root / "extras/extras_manifest.json").is_file())

    def test_demo_refuses_existing_directory(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(FileExistsError):
                self.run_cli("demo", "--out", d)

    def test_run_requires_provenance_flags(self):
        with self.assertRaises(SystemExit):
            self.run_cli("run", "--general", "a", "--timely", "b", "--hrrp", "c", "--out", "o")


class WarehouseSafetyTests(unittest.TestCase):
    def test_read_only_connection_rejects_writes(self):
        import sqlite3
        from bi_lab.warehouse import connect_readonly
        with tempfile.TemporaryDirectory() as d:
            dim, fact, _ = load_inputs(*write_demo(Path(d), 100, 2))
            db = Path(d) / "w.sqlite"
            create_warehouse(db, dim, fact)
            con = connect_readonly(db)
            try:
                with self.assertRaises(sqlite3.OperationalError):
                    con.execute("DELETE FROM facility_dim")
            finally:
                con.close()
            self.assertEqual(len(read_facilities(db)), 100)
            self.assertEqual(len(read_facts(db)), 800)

    def test_foreign_key_enforced(self):
        import sqlite3
        from bi_lab.data import FACT_COLS
        with tempfile.TemporaryDirectory() as d:
            dim, fact, _ = load_inputs(*write_demo(Path(d), 100, 2))
            bad = fact.copy()
            bad.loc[0, "facility_id"] = "999999"
            with self.assertRaises(sqlite3.IntegrityError):
                create_warehouse(Path(d) / "bad.sqlite", dim, bad)


class SuppressionTests(unittest.TestCase):
    def test_unavailable_is_null_not_zero(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            g, t, h = make_demo(100, 4)
            t["Score"] = t.Score.astype(object)
            t.loc[t["Measure ID"] == "OP-18b", "Score"] = "Not Available"
            t.loc[t["Measure ID"] == "OP-22", "Score"] = "-3"
            for frame, name in [(g, "g"), (t, "t"), (h, "h")]:
                frame.to_csv(root / f"{name}.csv", index=False)
            _, fact, audit = load_inputs(root / "g.csv", root / "t.csv", root / "h.csv")
        timely = fact[fact.source == "timely"]
        self.assertTrue(timely.value.isna().all())
        self.assertTrue((timely.status == "unavailable").all())
        self.assertEqual(audit["unavailable_facts"], 200)

    def test_op22_over_100_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            g, t, h = make_demo(100, 4)
            t["Score"] = t.Score.astype(object)
            t.loc[(t["Measure ID"] == "OP-22").to_numpy().nonzero()[0][0], "Score"] = "140"
            for frame, name in [(g, "g"), (t, "t"), (h, "h")]:
                frame.to_csv(root / f"{name}.csv", index=False)
            _, fact, _ = load_inputs(root / "g.csv", root / "t.csv", root / "h.csv")
        self.assertEqual(int((fact[fact.measure_id == "OP-22"].status == "unavailable").sum()), 1)


if __name__ == "__main__":
    unittest.main()
