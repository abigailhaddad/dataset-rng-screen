"""Run with: python -m unittest -v   (uses no network)"""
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
import merge
import scan

DATASET = scan.Dataset("10.17632/abc.2", "abc", 2, "A <b>title</b> | with <!-- /results -->", "patients")


def generated_csv():
    age = np.random.RandomState(42).randint(20, 90, 200)
    return pd.DataFrame({"id": range(200), "age": age}).to_csv(index=False).encode()


def record(doi, created, *related):
    related = [{"relationType": kind, "relatedIdentifier": other} for kind, other in related]
    return {"id": doi, "attributes": {"created": created, "titles": [{"title": "t"}], "descriptions": [],
                                      "relatedIdentifiers": related}}


class ScanTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.patch("SECONDS_BETWEEN_REQUESTS", 0)
        self.patch("SECONDS_BETWEEN_REQUESTS_TO", {})

    def patch(self, name, value):
        patcher = mock.patch.object(scan, name, value)
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_scan(self, datasets, files=()):
        mendeley = scan.SITES["mendeley"]
        site = mendeley._replace(list_files=lambda dataset: (list(files), False)) if files else mendeley
        return scan.run(site, datasets, self.folder, 1, -1)

    def rows(self, name):
        return scan.read_rows(self.folder / name)

    def listed(self, name, checked, pages):
        self.patch("listing_page", mock.Mock(side_effect=pages))
        return [d.doi for d in scan.new_datasets(scan.SITES[name], checked)]

    def test_hit_is_written(self):
        self.patch("fetch", lambda url, limit: generated_csv())
        files = [("data.csv", 5000, "https://x/data"), ("old.xls", 10, "https://x/old")]
        self.assertEqual(self.run_scan([DATASET], files), [])
        checked, hits = self.rows("checked.csv"), self.rows("hits.csv")
        self.assertEqual(len(checked), 1)
        self.assertEqual((checked[0]["doi"], checked[0]["files"], checked[0]["columns"]), ("10.17632/abc.2", "1", "2"))
        self.assertEqual(checked[0]["status"], "not fully checked: file type not read (1)")
        self.assertEqual([(h["column"], h["rows"], h["review"]) for h in hits], [("age", "200", "unreviewed")])

    def test_refusal_stops_the_run(self):
        for code in (429, 403):
            answer = mock.Mock(side_effect=HTTPError("https://x/", code, "no", {}, None))
            with mock.patch("urllib.request.urlopen", answer), self.assertRaises(SystemExit):
                self.run_scan([DATASET, DATASET])
            self.assertEqual(answer.call_count, 1)
            self.assertEqual((self.folder / "checked.csv").exists(), code == 403)
        self.assertEqual([row["status"] for row in self.rows("checked.csv")], ["refused"])

    def test_files_in_folders_are_listed(self):
        def answer(url, limit):
            if url.endswith("/abc/folders/2"):
                return b'[{"id": "sub"}]'
            name = "top.csv" if "folder_id=root" in url else "deep.csv"
            details = {"download_url": "https://x"}
            return json.dumps([{"filename": name, "size": 1, "content_details": details}]).encode()
        self.patch("fetch", answer)
        files, more_folders = scan.mendeley_files(DATASET)
        self.assertEqual(([f[0] for f in files], more_folders), (["top.csv", "deep.csv"], False))

    def test_closed_dataset_is_recorded_and_the_run_goes_on(self):
        self.patch("fetch", lambda url, limit: b'{"error":403}')
        self.assertEqual(self.run_scan([DATASET, DATASET]), [])
        self.assertEqual([row["status"] for row in self.rows("checked.csv")],
                         ["not fully checked: file list not available (403)"] * 2)

    def test_time_limit(self):
        self.patch("find_match", lambda column: time.sleep(5))
        started = time.monotonic()
        result = scan.screen_file("data.csv", generated_csv(), seconds=0.2)
        self.assertLess(time.monotonic() - started, 2)
        self.assertEqual(scan.status_of(["data.csv"], [result.problem]), "timeout")

    def test_detector_fault_is_reported(self):
        self.patch("fetch", lambda url, limit: generated_csv())
        self.patch("find_match", mock.Mock(side_effect=ZeroDivisionError))
        self.assertEqual(self.run_scan([DATASET], [("data.csv", 5000, "https://x/data")]),
                         ["10.17632/abc.2: not fully checked: error ZeroDivisionError"])

    def test_listing_moves_back_in_time_and_keeps_the_newest_version(self):
        pages = [[record("10.17632/a.2", "2026-03-02"), record("10.17632/a", "2026-03-01")],
                 [record("10.17632/a.1", "2026-02-02"), record("10.17632/b.1", "2026-02-01")],
                 [record("10.17632/c.1", "2026-01-01")]]
        self.patch("PAGE_SIZE", 2)
        checked = {"10.17632/b.1", "10.5281/zenodo.7"}
        self.assertEqual(self.listed("mendeley", checked, pages), ["10.17632/a.2", "10.17632/c.1"])

    def test_zenodo_versions_count_as_one_dataset(self):
        def version(number):
            return record(f"10.5281/zenodo.{number}", "2026", ("IsVersionOf", "10.5281/zenodo.1"))
        records = [version(9), record("10.5281/zenodo.1", "2026", ("HasVersion", "10.5281/zenodo.9")), version(2),
                   record("10.5281/zenodo.5", "2026", ("IsVersionOf", "10.1/other"))]
        self.assertEqual(self.listed("zenodo", set(), [records]), ["10.5281/zenodo.9", "10.5281/zenodo.5"])
        self.assertEqual(self.listed("zenodo", {"10.5281/zenodo.9", "10.17632/b.1"}, [records]), ["10.5281/zenodo.5"])

    def test_zenodo_files_are_asked_for_only_when_open(self):
        dataset = scan.Dataset("10.5281/zenodo.9", "10.5281/zenodo.1", 1, "t", "patients")
        entries = {"entries": [{"key": "a.csv", "size": 5, "links": {"content": "https://x/a"}}]}
        for access, calls in (("openAccess", 2), ("embargoedAccess", 1)):
            rights = f'<rights rightsURI="info:eu-repo/semantics/{access}"/>'.encode()
            answer = mock.Mock(side_effect=[rights, json.dumps(entries).encode()])
            self.patch("fetch", answer)
            if access == "openAccess":
                self.assertEqual(scan.zenodo_files(dataset), ([("a.csv", 5, "https://x/a")], False))
            else:
                self.assertRaises(scan.Unexpected, scan.zenodo_files, dataset)
            self.assertEqual(answer.call_count, calls)

    def test_saved_list_comes_back_the_same(self):
        self.patch("HERE", self.folder)
        self.patch("new_datasets", lambda site, checked: iter([DATASET] * 5))
        self.patch("LIST_LENGTH", 2)
        scan.save_list(self.folder / "lists", "mendeley")
        self.assertEqual(scan.read_list(self.folder / "lists", "mendeley"), [DATASET] * 2)

    def test_merge_keeps_old_rows_and_adds_nothing_twice(self):
        def hit(doi):
            return [doi, "=t", "f.csv", "a", 200, "gen", "d", "unreviewed"]
        scan.save(self.folder, [["10.17632/abc.2", "2026-01-02", 1, 9, "checked"]], [hit("10.17632/abc.2")])
        before = (self.folder / "checked.csv").read_text(), (self.folder / "hits.csv").read_text()
        for site, doi in (("mendeley", "10.17632/new.1"), ("zenodo", "10.5281/zenodo.9")):
            source = self.folder / "results" / site
            source.mkdir(parents=True)
            scan.save(source, [[doi, "2026-01-03", 1, 9, "checked"]], [hit(doi)])
        for _ in range(2):
            merge.merge(self.folder / "results", self.folder)
        for name, old in zip(("checked.csv", "hits.csv"), before):
            self.assertTrue((self.folder / name).read_text().startswith(old))
            self.assertEqual([row["doi"] for row in self.rows(name)],
                             ["10.17632/abc.2", "10.17632/new.1", "10.5281/zenodo.9"])
        self.assertEqual({row["title"] for row in self.rows("hits.csv")}, {"'=t"})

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
            scan.save(folder, [["10.17632/abc.2", "2026-01-02", 1, 9, "checked"]], hits)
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
