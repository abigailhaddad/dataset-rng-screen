"""Run with: python -m unittest -v   (uses no network)"""
import csv
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock
from urllib.error import HTTPError

import numpy as np
import pandas as pd

import build_readme
import scan

DATASET = scan.Dataset("abc", 2, "A <b>title</b> | with <!-- /results -->", "patients")


def generated_csv():
    age = np.random.RandomState(42).randint(20, 90, 200)
    return pd.DataFrame({"id": range(200), "age": age}).to_csv(index=False).encode()


def record(doi, created):
    return {"id": doi, "attributes": {"created": created, "titles": [{"title": "t"}], "descriptions": []}}


def rows_of(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


class ScanTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        for name, value in {"CHECKED": self.folder / "checked.csv", "HITS": self.folder / "hits.csv",
                            "SECONDS_BETWEEN_REQUESTS": 0}.items():
            self.patch(name, value)

    def patch(self, name, value):
        patcher = mock.patch.object(scan, name, value)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_hit_is_written_and_dataset_is_not_checked_twice(self):
        self.patch("new_datasets", lambda checked: [DATASET] if "abc" not in checked else [])
        self.patch("list_files", lambda dataset: ([("data.csv", 5000, "https://x/data"),
                                                        ("old.xls", 10, "https://x/old")], False))
        self.patch("fetch", lambda url, limit: generated_csv())
        for _ in range(2):
            self.assertEqual(scan.run(1, -1), [])
        checked, hits = rows_of(scan.CHECKED), rows_of(scan.HITS)
        self.assertEqual(len(checked), 1)
        self.assertEqual((checked[0]["doi"], checked[0]["files"], checked[0]["columns"]), ("10.17632/abc.2", "1", "2"))
        self.assertEqual(checked[0]["status"], "not fully checked: file type not read (1)")
        self.assertEqual([(h["column"], h["rows"], h["review"]) for h in hits], [("age", "200", "unreviewed")])

    def test_refusal_stops_the_run(self):
        for code in (429, 403):
            self.patch("new_datasets", lambda checked: [DATASET, DATASET])
            answer = mock.Mock(side_effect=HTTPError("https://x/", code, "no", {}, None))
            with mock.patch("urllib.request.urlopen", answer), self.assertRaises(SystemExit):
                scan.run(1, -1)
            self.assertEqual(answer.call_count, 1)
            self.assertEqual(scan.CHECKED.exists(), code == 403)
        self.assertEqual([row["status"] for row in rows_of(scan.CHECKED)], ["refused"])

    def test_files_in_folders_are_listed(self):
        def answer(url, limit):
            if url.endswith("/abc/folders/2"):
                return b'[{"id": "sub"}]'
            name = "top.csv" if "folder_id=root" in url else "deep.csv"
            details = {"download_url": "https://x"}
            return json.dumps([{"filename": name, "size": 1, "content_details": details}]).encode()
        self.patch("fetch", answer)
        files, more_folders = scan.list_files(DATASET)
        self.assertEqual(([f[0] for f in files], more_folders), (["top.csv", "deep.csv"], False))

    def test_closed_dataset_is_recorded_and_the_run_goes_on(self):
        self.patch("new_datasets", lambda checked: [DATASET, DATASET])
        self.patch("fetch", lambda url, limit: b'{"error":403}')
        self.assertEqual(scan.run(1, -1), [])
        self.assertEqual([row["status"] for row in rows_of(scan.CHECKED)],
                         ["not fully checked: file list not available (403)"] * 2)

    def test_time_limit(self):
        self.patch("find_match", lambda column: time.sleep(5))
        started = time.monotonic()
        result = scan.screen_file("data.csv", generated_csv(), seconds=0.2)
        self.assertLess(time.monotonic() - started, 2)
        self.assertEqual(scan.status_of(["data.csv"], [result.problem]), "timeout")

    def test_detector_fault_is_reported(self):
        self.patch("new_datasets", lambda checked: [DATASET])
        self.patch("list_files", lambda dataset: ([("data.csv", 5000, "https://x/data")], False))
        self.patch("fetch", lambda url, limit: generated_csv())
        self.patch("find_match", mock.Mock(side_effect=ZeroDivisionError))
        self.assertEqual(scan.run(1, -1), ["10.17632/abc.2: not fully checked: error ZeroDivisionError"])

    def test_listing_moves_back_in_time_and_keeps_the_newest_version(self):
        pages = [[record("10.17632/a.2", "2026-03-02"), record("10.17632/a", "2026-03-01")],
                 [record("10.17632/a.1", "2026-02-02"), record("10.17632/b.1", "2026-02-01")],
                 [record("10.17632/c.1", "2026-01-01")]]
        self.patch("PAGE_SIZE", 2)
        self.patch("listing_page", mock.Mock(side_effect=pages))
        self.assertEqual([(d.id, d.version) for d in scan.new_datasets({"b": 1})], [("a", 2), ("c", 1)])

    def test_cells_are_one_safe_line(self):
        self.assertEqual(scan.cell("=1+1\nx"), "'=1+1 x")


class ReadmeTests(unittest.TestCase):
    def build(self, hits):
        """README text after one build and after a second one."""
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            result = {"title": "Rebuilt", "script": "repro_x.py", "generator": "NumPy", "seed": 5, "rows": 1200,
                      "columns": 3, "matches": {"age": 1200, "dates": 7}}
            (folder / "README.md").write_text("Top\n<!-- results -->\nold\n<!-- /results -->\nBottom\n")
            (folder / "results.json").write_text(json.dumps({"10.1/x": result}))
            (folder / "links.json").write_text("{}")
            with mock.patch.multiple(scan, CHECKED=folder / "checked.csv", HITS=folder / "hits.csv"):
                scan.save(["10.17632/abc.2", "2026-01-02", 1, 9, "checked"], hits)
            texts = []
            for _ in range(2):
                build_readme.build(folder)
                texts.append((folder / "README.md").read_text())
            return texts

    def hit(self, review):
        return ["10.17632/abc.2", DATASET.title, "f.csv", "a|b", 200, "gen, seed 42", "detail", review]

    def test_twice_gives_the_same_file(self):
        once, twice = self.build([self.hit("unreviewed")])
        self.assertEqual(once, twice)

    def test_values_come_from_the_files(self):
        text = self.build([self.hit("matches")])[0]
        self.assertTrue(text.startswith("Top\n") and text.endswith("\nBottom\n"))
        self.assertNotIn("old", text)
        self.assertIn("1 of 3 columns match on all 1,200 rows, from NumPy seed 5", text)
        self.assertIn("Columns: age.", text)
        self.assertIn("1 datasets and 9 columns checked as of 2026-01-02", text)
        self.assertIn("| 200 | gen, seed 42 | matches |", text)

    def test_dataset_text_cannot_break_the_page(self):
        text = self.build([self.hit("matches")])[0]
        self.assertEqual(text.count(build_readme.END), 1)
        self.assertNotIn("<b>", text)
        self.assertIn("a\\|b", text)

    def test_unreviewed_and_rejected_hits_are_not_named(self):
        for review in build_readme.UNNAMED:
            self.assertNotIn("seed 42", self.build([self.hit(review)])[0])
        self.assertIn("waiting for review: 1 ", self.build([self.hit("unreviewed")])[0])


if __name__ == "__main__":
    unittest.main()
