"""Run with: python -m unittest -v   (uses no network)"""
import io
import json
import os
import signal
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from unittest import mock
from urllib.error import HTTPError

import numpy as np
import pandas as pd
import pyreadr
import pyreadstat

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
        files = [("data.csv", 5000, "https://x/data"), ("old.ods", 10, "https://x/old")]
        self.assertEqual(self.run_scan([DATASET], files), [])
        checked, hits = self.rows("checked.csv"), self.rows("hits.csv")
        self.assertEqual(len(checked), 1)
        self.assertEqual((checked[0]["doi"], checked[0]["files"], checked[0]["columns"]), ("10.17632/abc.2", "1", "2"))
        self.assertEqual(checked[0]["status"], "not fully checked: file type not read (1)")
        self.assertEqual([(h["column"], h["rows"], h["review"]) for h in hits], [("age", "200", "failed: only one matching column in the file")])

    def test_refusal_stops_the_run(self):
        for code in (429, 403):
            answer = mock.Mock(side_effect=HTTPError("https://x/", code, "no", {}, None))
            with mock.patch("urllib.request.urlopen", answer), self.assertRaises(SystemExit):
                self.run_scan([DATASET, DATASET])
            self.assertEqual(answer.call_count, 1)
            self.assertEqual((self.folder / "checked.csv").exists(), code == 403)
        self.assertEqual([row["status"] for row in self.rows("checked.csv")], ["refused"])

    def test_records_the_site_cannot_give_are_recorded_and_do_not_end_the_run(self):
        datasets = [DATASET._replace(doi=f"10.17632/abc{i}.1") for i in range(scan.MAX_FAILURES_IN_A_ROW + 1)]
        for code in (404, 410, 422):
            (self.folder / "checked.csv").unlink(missing_ok=True)
            with mock.patch("urllib.request.urlopen", side_effect=HTTPError("https://x/", code, "no", {}, None)):
                self.assertEqual(self.run_scan(datasets), [])
            self.assertEqual({row["status"] for row in self.rows("checked.csv")},
                             {f"not fully checked: data.mendeley.com answered {code}"})
            self.assertEqual(len(self.rows("checked.csv")), len(datasets))

    def test_faults_of_the_site_are_not_recorded(self):
        datasets = [DATASET._replace(doi=f"10.17632/abc{i}.1") for i in range(scan.MAX_FAILURES_IN_A_ROW + 1)]
        with mock.patch("urllib.request.urlopen", side_effect=HTTPError("https://x/", 502, "no", {}, None)), \
                self.assertRaises(SystemExit):
            self.run_scan(datasets)
        self.assertEqual(self.rows("checked.csv"), [])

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

    def test_a_file_that_crashes_the_reader_does_not_stop_the_scan(self):
        self.patch("fetch", lambda url, limit: b"x")
        with mock.patch.object(pyreadstat, "read_sav", lambda *a, **k: os.kill(os.getpid(), signal.SIGSEGV)):
            self.assertEqual(self.run_scan([DATASET], [("data.sav", 1, "https://x/data")]), [])
        self.assertEqual([row["status"] for row in self.rows("checked.csv")],
                         ["not fully checked: file crashed the reader"])

    def test_time_limit_stops_a_reader_in_its_own_process(self):
        started = time.monotonic()
        with mock.patch.object(pyreadstat, "read_sav", lambda *a, **k: time.sleep(30)):
            result = scan.screen_file("data.sav", b"x", seconds=0.5)
        self.assertLess(time.monotonic() - started, 5)
        self.assertEqual(result.problem, "timeout")

    def test_a_file_that_crashes_the_detector_does_not_stop_the_scan(self):
        self.patch("fetch", lambda url, limit: generated_csv())
        self.patch("find_match", lambda column: os.kill(os.getpid(), signal.SIGSEGV))
        self.assertEqual(self.run_scan([DATASET], [("data.csv", 5000, "https://x/data")]), [])
        self.assertEqual([row["status"] for row in self.rows("checked.csv")],
                         ["not fully checked: file crashed the reader"])

    def test_sas_text_that_is_not_utf8_is_screened(self):
        labels = ["\u6211\u7684", "\u5f88\u597d"]
        table = pd.DataFrame({"answer": ["AAAA", "BBBB"] * 30})
        path = self.folder / "big5.xpt"
        pyreadstat.write_xport(table, str(path), file_format_version=5)
        content = path.read_bytes()
        for placeholder, label in zip([b"AAAA", b"BBBB"], labels):
            content = content.replace(placeholder, label.encode("big5"))
        result = scan.screen_file("big5.xpt", content)
        self.assertEqual((result.columns, result.problem), (1, None))

    def test_detector_fault_is_reported(self):
        self.patch("fetch", lambda url, limit: generated_csv())
        self.patch("find_match", mock.Mock(side_effect=ZeroDivisionError))
        self.assertEqual(self.run_scan([DATASET], [("data.csv", 5000, "https://x/data")]),
                         ["10.17632/abc.2: not fully checked: error ZeroDivisionError"])

    def test_listing_moves_back_in_time_and_keeps_the_newest_version(self):
        pages = [[record("10.17632/a.2", "2026-03-02T00:00:00Z"), record("10.17632/a", "2026-03-01T00:00:00Z")],
                 [record("10.17632/a.1", "2026-02-02T00:00:00Z"), record("10.17632/b.1", "2026-02-01T00:00:00Z")],
                 [record("10.17632/c.1", "2026-01-01T00:00:00Z")],
                 [record("10.17632/c.1", "2026-01-01T00:00:00Z")], []]
        checked = {"10.17632/b.1", "10.5281/zenodo.7"}
        self.assertEqual(self.listed("mendeley", checked, pages), ["10.17632/a.2", "10.17632/c.1"])

    def test_zenodo_versions_count_as_one_dataset(self):
        def version(number):
            return record(f"10.5281/zenodo.{number}", "2026", ("IsVersionOf", "10.5281/zenodo.1"))
        records = [version(9), record("10.5281/zenodo.1", "2026", ("HasVersion", "10.5281/zenodo.9")), version(2),
                   record("10.5281/zenodo.5", "2026", ("IsVersionOf", "10.1/other"))]
        self.assertEqual(self.listed("zenodo", set(), [records, []]), ["10.5281/zenodo.9", "10.5281/zenodo.5"])
        self.assertEqual(self.listed("zenodo", {"10.5281/zenodo.9", "10.17632/b.1"}, [records, []]), ["10.5281/zenodo.5"])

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

    def test_every_file_type_is_read(self):
        table = pd.DataFrame({"age": np.random.RandomState(42).randint(20, 90, 200)})
        written = {"a.sav": lambda path: pyreadstat.write_sav(table, path),
                   "a.por": lambda path: pyreadstat.write_por(table, path),
                   "a.rdata": lambda path: pyreadr.write_rdata(path, table, df_name="d"),
                   "a.rds": lambda path: pyreadr.write_rds(path, table),
                   "a.dta": lambda path: table.to_stata(path, write_index=False),
                   "a.csv": lambda path: table.to_csv(path, index=False)}
        zipped = io.BytesIO()
        with zipfile.ZipFile(zipped, "w") as archive:
            for name, write in written.items():
                path = self.folder / name
                write(str(path))
                result = scan.screen_file(name, path.read_bytes())
                self.assertEqual((result.columns, len(result.hits), result.problem), (1, 1, None), name)
                archive.writestr(f"sub/{name}", path.read_bytes())
        result = scan.screen_file("all.zip", zipped.getvalue())
        self.assertEqual((result.columns, len(result.hits), result.problem), (6, 6, None))
        self.assertTrue(result.hits[0][0].startswith("sub/a.sav: "))

    def test_figshare_files_and_versions(self):
        self.assertEqual(scan.figshare_doi("10.6084/m9.figshare.12.v3", []), ("12", 3))
        self.assertIsNone(scan.figshare_doi("10.6084/m9.figshare.12", []))
        dataset = scan.Dataset("10.6084/m9.figshare.12.v3", "12", 3, "t", "patients")
        entry = {"name": "a.csv", "size": 5, "download_url": "https://x/a", "is_link_only": False}
        record = {"is_embargoed": False, "is_confidential": False, "files": [entry, {**entry, "is_link_only": True}]}
        self.patch("fetch", lambda url, limit: json.dumps(record).encode())
        self.assertEqual(scan.figshare_files(dataset), ([("a.csv", 5, "https://x/a")], False))
        record["is_embargoed"] = True
        self.assertRaises(scan.Unexpected, scan.figshare_files, dataset)

    def test_saved_list_comes_back_the_same(self):
        self.patch("HERE", self.folder)
        self.patch("new_datasets", lambda site, checked: iter([DATASET] * 5))
        scan.save_list(self.folder / "lists", "mendeley")
        kept = DATASET._replace(description="")
        self.assertEqual(scan.read_list(self.folder / "lists", "mendeley"), [kept] * 5)
        self.patch("new_datasets", mock.Mock(side_effect=AssertionError("listed again")))
        scan.save_list(self.folder / "lists", "mendeley")
        scan.save(self.folder, [[DATASET.doi, "2026-01-02", 1, 9, "checked"]], [])
        self.assertEqual(scan.read_list(self.folder / "lists", "mendeley"), [])

    def test_merge_keeps_old_rows_and_adds_nothing_twice(self):
        def hit(doi):
            return [doi, "=t", "f.csv", "a", 200, "gen", "d", "unreviewed"]
        scan.save(self.folder, [["10.17632/abc.2", "2026-01-02", 1, 9, "checked"]], [hit("10.17632/abc.2")])
        before = (self.folder / "checked.csv").read_text(), (self.folder / "hits.csv").read_text()
        for site, doi in (("mendeley", "10.17632/new.1"), ("zenodo", "10.5281/zenodo.9")):
            source = self.folder / "results" / site
            source.mkdir(parents=True)
            scan.save(source, [[doi, "2026-01-03", 1, 9, "checked"]], [hit(doi)])
        again = self.folder / "results" / "again"
        again.mkdir()
        scan.save(again, [["10.17632/abc.3", "2026-01-03", 1, 9, "checked"]], [hit("10.17632/abc.2")])
        for _ in range(2):
            merge.merge(self.folder / "results", self.folder)
        for name, old in zip(("checked.csv", "hits.csv"), before):
            self.assertTrue((self.folder / name).read_text().startswith(old))
            self.assertEqual([row["doi"] for row in self.rows(name)],
                             ["10.17632/abc.2", *(["10.17632/abc.3"] if name == "checked.csv" else []),
                              "10.17632/new.1", "10.5281/zenodo.9"])
        self.assertEqual({row["title"] for row in self.rows("hits.csv")}, {"'=t"})

    def test_cells_are_one_safe_line(self):
        self.assertEqual(scan.cell("=1+1\nx"), "'=1+1 x")


class RecheckTests(unittest.TestCase):
    def recheck(self, status, hits):
        """hits.csv after rechecking a dataset that had one unreviewed hit, when the screen now returns hits."""
        old = ["10.17632/abc.2", "Title", "f.csv", "a", 200, "gen", "all 200 rows agree", "unreviewed"]
        answer = (["10.17632/abc.2", "2026-01-02", 1, 9, status], hits)
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            scan.save(folder, [], [old])
            (folder / "results.json").write_text("{}")
            with mock.patch.object(scan, "fetch", return_value=b'{"data": {}}'), \
                    mock.patch.object(scan, "parse_record"), \
                    mock.patch.object(scan, "check_dataset", return_value=answer):
                scan.recheck(folder)
            return [(row["column"], row["review"]) for row in scan.read_rows(folder / "hits.csv")]

    def test_rows_are_replaced(self):
        new = [["10.17632/abc.2", "Title", "f.csv", column, 200, "gen", "all 200 rows agree", "passed"]
               for column in ("a", "b")]
        self.assertEqual(self.recheck("checked", new), [("a", "passed"), ("b", "passed")])

    def test_a_hit_not_found_again_says_so(self):
        self.assertEqual(self.recheck("checked", []), [("a", "failed: not found again")])

    def test_rebuilt_datasets_are_checked_too(self):
        hit = ["10.17632/abc.2", "Title", "f.csv", "a", 200, "gen", "all 200 rows agree", "passed"]
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            (folder / "results.json").write_text('{"10.17632/abc.2": {}}')
            with mock.patch.object(scan, "fetch", return_value=b'{"data": {}}'), \
                    mock.patch.object(scan, "parse_record"), \
                    mock.patch.object(scan, "check_dataset", return_value=(["10.17632/abc.2", "d", 1, 9, "checked"], [hit])):
                scan.recheck(folder)
            self.assertEqual([row["review"] for row in scan.read_rows(folder / "hits.csv")], ["passed"])

    def test_a_dataset_that_cannot_be_checked_stops_the_run(self):
        with self.assertRaises(SystemExit):
            self.recheck("timeout", [])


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

    def hit(self, review="passed", column="a|b"):
        return ["10.17632/abc.2", DATASET.title, "f.csv", column, 200, "gen, seed 42", "all 200 rows agree", review]

    def pair(self, review="passed"):
        return [self.hit(review), self.hit(review, column="second")]

    def test_twice_gives_the_same_file(self):
        once, twice = self.build(self.pair())
        self.assertEqual(once, twice)

    def test_values_come_from_the_files(self):
        text = self.build(self.pair())[0]
        self.assertTrue(text.startswith("Top\n") and text.endswith("\nBottom\n"))
        self.assertNotIn("old", text)
        self.assertIn("| 1 of 3: age | 1,200 | NumPy, seed 5 |", text)
        self.assertIn("1 datasets and 9 columns scanned as of 2026-01-02", text)
        self.assertIn("| a\\|b, second | 200 | gen, seed 42 |", text)
        self.assertEqual(text.count("| Dataset |"), 1)

    def test_generators_are_named_once(self):
        names = build_readme.generator_names(["x randint(2 to 5), seed 123", "x randint(4 to 7), seed 123",
                                              "x normal, seed 2024"])
        self.assertEqual(names, "x randint; x normal, seed 123 and 2024")

    def test_dataset_text_cannot_break_the_page(self):
        text = self.build(self.pair())[0]
        self.assertEqual(text.count(build_readme.END), 1)
        self.assertNotIn("<b>", text)
        self.assertIn("a\\|b", text)

    def test_only_passed_hits_are_named(self):
        for review in ("failed: not every row matches", "unreviewed"):
            text = self.build(self.pair(review))[0]
            self.assertNotIn("seed 42", text, review)
            self.assertIn("1 more had a hit that did not pass", text, review)


class JudgeTests(unittest.TestCase):
    def verdicts(self, *hits, generated=False):
        """hits: (file, detail)."""
        rows = [["doi", "title", file, "column", 200, "gen", detail, ""] for file, detail in hits]
        scan.judge(rows, generated)
        return [row[-1] for row in rows]

    def test_two_full_columns_of_one_file_pass(self):
        self.assertEqual(self.verdicts(("a", "all 200 rows agree"), ("a", "offset 0, stride 1, 200 of 200 rows agree")),
                         ["passed", "passed"])

    def test_columns_randomised_on_purpose_do_not_count(self):
        rows = [["doi", "title", "a", column, 200, "gen", "all 200 rows agree", ""]
                for column in ("Sheet1: Group", "random_order", "Age_Group", "gender")]
        scan.judge(rows, False)
        by_design = "failed: a column a study would randomise on purpose"
        self.assertEqual([row[-1] for row in rows], [by_design, by_design, "passed", "passed"])

    def test_words_that_say_data_is_made_up(self):
        for text in ("Synthetic records", "a dummy dataset", "values were randomly generated", "mock participants"):
            self.assertTrue(scan.SAYS_GENERATED.search(text), text)
        for text in ("artificial intelligence use", "patients were randomly assigned"):
            self.assertFalse(scan.SAYS_GENERATED.search(text), text)

    def test_notes_files_are_read(self):
        files = [("README.txt", 10, "https://a"), ("data.csv", 10, "https://b"), ("codebook.md", 2_000_000, "https://c")]
        with mock.patch.object(scan, "fetch", return_value=b"dummy data") as fetch:
            self.assertEqual(scan.notes_text(files), "dummy data")
        fetch.assert_called_once_with("https://a", scan.MAX_NOTES_BYTES)

    def test_reasons_for_failing(self):
        one = "failed: only one matching column in the file"
        part = "failed: not every row matches"
        self.assertEqual(self.verdicts(("a", "all 200 rows agree")), [one])
        self.assertEqual(self.verdicts(("a", "all 200 rows agree"), ("b", "all 200 rows agree")), [one, one])
        self.assertEqual(self.verdicts(("a", "199 of 200 rows agree"), ("a", "first 150 rows agree in order")),
                         [part, part])
        self.assertEqual(self.verdicts(("a", "all 200 rows agree"), ("a", "all 200 rows agree"), generated=True),
                         ["failed: says the data is synthetic or simulated"] * 2)

if __name__ == "__main__":
    unittest.main()
