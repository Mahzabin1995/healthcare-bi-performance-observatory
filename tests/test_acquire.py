import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from bi_lab import acquire


META = {"title": "Hospital General Information", "modified": "2026-10-26", "released": "2026-11-12",
        "distribution": [{"downloadURL": "https://data.cms.gov/provider-data/sites/default/files/resources/x/file.csv"}]}
CSV = b'"Facility ID","State"\n010001,AL\n010005,AL\n'


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


def fake_urlopen(url, timeout=0):
    if "metastore" in url:
        return FakeResponse(json.dumps(META).encode())
    return FakeResponse(CSV)


class AcquireTests(unittest.TestCase):
    def test_describe_csv(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.csv"
            p.write_bytes(CSV)
            info = acquire.describe_csv(p)
        self.assertEqual(info["rows"], 2)
        self.assertEqual(info["columns"], ["Facility ID", "State"])
        self.assertEqual(len(info["sha256"]), 64)

    def test_rejects_foreign_hosts(self):
        with self.assertRaises(ValueError):
            acquire.checked_url("https://evil.example.com/x.csv")
        with self.assertRaises(ValueError):
            acquire.checked_url("http://data.cms.gov/x.csv")
        self.assertTrue(acquire.checked_url("https://data.cms.gov/a.csv"))

    def test_fetch_writes_files_and_provenance(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(acquire, "urlopen", fake_urlopen):
            out = Path(d) / "cms"
            manifest = acquire.fetch_release(out, ids={"general": "xubh-q36u"})
            self.assertTrue((out / "general.csv").is_file())
            saved = json.loads((out / "provenance.json").read_text())
        self.assertEqual(saved["datasets"]["general"]["dataset_id"], "xubh-q36u")
        self.assertEqual(saved["datasets"]["general"]["rows"], 2)
        self.assertEqual(saved["datasets"]["general"]["portal_released"], "2026-11-12")
        self.assertIn("retrieved_utc", saved)
        self.assertEqual(manifest, saved)

    def test_fetch_refuses_existing_directory(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(acquire, "urlopen", fake_urlopen):
            with self.assertRaises(FileExistsError):
                acquire.fetch_release(Path(d), ids={"general": "xubh-q36u"})

    def test_size_cap(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(acquire, "urlopen", fake_urlopen):
            with self.assertRaises(ValueError):
                acquire.fetch_release(Path(d) / "c", ids={"general": "xubh-q36u"}, max_bytes=5)


if __name__ == "__main__":
    unittest.main()
