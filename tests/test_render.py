import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from bi_lab.data import make_demo
from bi_lab.pipeline import run
from bi_lab.results_md import md_table, render


class RenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temp.name)
        for frame, name in zip(make_demo(200, 21), ["g", "t", "h"], strict=True):
            frame.to_csv(cls.root / f"{name}.csv", index=False)
        run(cls.root / "g.csv", cls.root / "t.csv", cls.root / "h.csv", cls.root / "demo",
            "synthetic_demo", "DEMO-ONLY", quick=True, boot=20)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_md_table_escapes_pipes_and_formats_numbers(self):
        import pandas as pd
        text = md_table(pd.DataFrame({"a": ["x|y", None], "b": [1.23456, float("nan")]}), digits=2)
        self.assertIn("x\\|y", text)
        self.assertIn("1.23", text)
        self.assertNotIn("nan", text.lower())

    def test_synthetic_run_is_loudly_labelled(self):
        text = render([self.root / "demo"])
        self.assertIn("SYNTHETIC", text[:300])
        self.assertIn("not CMS", text)

    def test_contains_all_sections_and_numbers_from_artifacts(self):
        import pandas as pd
        text = render([self.root / "demo"])
        for heading in ["Reporting availability", "Ownership comparison", "within hospital type", "Benchmark", "Validation permutation"]:
            self.assertIn(heading, text)
        mae = pd.read_csv(self.root / "demo/model_metrics.csv").query("split == 'test'").mae_minutes.iloc[0]
        self.assertIn(f"{mae:.3f}", text)

    def test_cli_render_writes_file(self):
        from bi_lab import __main__ as cli
        out = self.root / "r.md"
        with mock.patch.object(sys, "argv", ["bi_lab", "render", "--run", str(self.root / "demo"), "--out", str(out)]), \
                contextlib.redirect_stdout(io.StringIO()):
            cli.main()
        self.assertTrue(out.read_text().startswith("# "))


if __name__ == "__main__":
    unittest.main()
