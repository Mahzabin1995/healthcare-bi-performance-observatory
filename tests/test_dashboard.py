"""Interaction tests for dashboard.py via Streamlit's headless AppTest runner."""
import os
import tempfile
import unittest
from pathlib import Path

try:
    from streamlit.testing.v1 import AppTest
except ImportError:  # dashboard dependencies are optional
    AppTest = None

from bi_lab.data import make_demo
from bi_lab.extensions import demo_extras, run_extras
from bi_lab.pipeline import run

DASHBOARD = Path(__file__).resolve().parents[1] / "dashboard.py"


@unittest.skipIf(AppTest is None, "streamlit not installed")
class DashboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temp.name)
        for frame, name in zip(make_demo(200, 11), ["g", "t", "h"]):
            frame.to_csv(cls.root / f"{name}.csv", index=False)
        adoption, payer = demo_extras(11)
        adoption.to_csv(cls.root / "a.csv", index=False)
        payer.to_csv(cls.root / "p.csv", index=False)
        (cls.root / "runs").mkdir()
        run(cls.root / "g.csv", cls.root / "t.csv", cls.root / "h.csv", cls.root / "runs/demo",
            "synthetic_demo", "DEMO-ONLY", quick=True, boot=20)
        run(cls.root / "g.csv", cls.root / "t.csv", cls.root / "h.csv", cls.root / "runs/nomodel",
            "synthetic_demo", "DEMO-ONLY", quick=True, boot=20, skip_model=True)
        run_extras(cls.root / "a.csv", cls.root / "p.csv", cls.root / "runs/extras", "synthetic_demo")
        cls.cwd = os.getcwd()
        os.chdir(cls.root)

    @classmethod
    def tearDownClass(cls):
        os.chdir(cls.cwd)
        cls.temp.cleanup()

    @staticmethod
    def box(at, label):
        return next(b for b in at.selectbox if b.label.startswith(label))

    def app(self):
        at = AppTest.from_file(str(DASHBOARD), default_timeout=90)
        at.run()
        return at

    def test_renders_without_exception_and_shows_disclaimer(self):
        at = self.app()
        self.assertFalse(at.exception, [e.value for e in at.exception])
        self.assertTrue(any("not a patient" in w.value for w in at.warning))

    def test_run_choices_exclude_extras_and_selection_shows_provenance(self):
        at = self.app()
        run_box = self.box(at, "Warehouse research run")
        self.assertEqual(sorted(run_box.options), ["demo", "nomodel"])
        self.assertTrue(any("synthetic_demo" in c.value for c in at.caption))

    def test_changing_measure_and_dimension_is_stable(self):
        at = self.app()
        for measure in ["OP-18b", "OP-22", "READM-30-HF-HRRP"]:
            for dimension in ["ownership_group", "state", "hospital_type"]:
                self.box(at, "Measure").select(measure)
                self.box(at, "Cohort dimension").select(dimension)
                at.run()
                self.assertFalse(at.exception, (measure, dimension))

    def test_threshold_slider_can_remove_every_cohort(self):
        at = self.app()
        at.slider[0].set_value(100)
        at.run()
        self.assertFalse(at.exception)
        self.assertTrue(any("satisfy the threshold" in i.value for i in at.info))

    def test_run_without_model_shows_placeholder(self):
        at = self.app()
        self.box(at, "Warehouse research run").select("nomodel")
        at.run()
        self.assertFalse(at.exception)
        self.assertTrue(any("No model benchmark" in i.value for i in at.info))


if __name__ == "__main__":
    unittest.main()
