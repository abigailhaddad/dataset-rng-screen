"""Run with: python -m unittest -v   (uses no network)"""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

import followup
import scan

DOI = "10.17632/abc.2"
PAPER = "10.1000/paper"


def study(n=200):
    """Weight and height are drawn and then dropped, so BMI cannot match exactly. The last column is unrelated."""
    g = np.random.RandomState(42)
    weight, height, rate = g.normal(60, 8, n), g.normal(165, 7, n), g.normal(75, 5, n).round()
    group = np.where(g.random_sample(n) < 0.8, "a", "b")
    return pd.DataFrame({"id": range(n), "bmi": (weight / (height / 100) ** 2).round(1), "rate": rate, "group": group,
                         "other": np.random.default_rng(7).normal(size=n).round(2)})


def hit(column="rate", file="data.csv"):
    return {"doi": DOI, "title": "t", "file": file, "column": column, "rows": "200", "review": "unreviewed",
            "generator": "numpy RandomState normal, seed 42", "detail": "offset 400, stride 1, 200 of 200 rows agree"}


class FollowupTests(unittest.TestCase):
    def test_related_columns_are_found_and_unrelated_ones_are_not(self):
        result = followup.look_at_file("data.csv", study().to_csv(index=False).encode(), [hit()])
        self.assertEqual((result["exact"], result["follow"], result["other_seeds"]), (["rate"], ["bmi", "group"], 0))

    def test_columns_drawn_row_by_row(self):
        draws = np.random.RandomState(1).random_sample((300, 4))
        column = pd.Series(np.floor(1 + 5 * draws[:, 2]))
        self.assertTrue(followup.follows(column, "numpy RandomState", 1, {1, 4}))
        self.assertFalse(followup.follows(column, "numpy RandomState", 1, {1}))

    def test_whole_numbers(self):
        column = pd.Series(np.random.default_rng(0).integers(1, 6, 300))
        self.assertTrue(followup.follows(column, "numpy default_rng", 0, {1}))

    def test_real_columns_are_rarely_flagged(self):
        g = np.random.default_rng(99)
        columns = [pd.Series(v) for _ in range(10) for v in (g.normal(size=150), g.integers(1, 6, 150),
                                                             g.choice(list("abc"), 150))]
        self.assertFalse(any(followup.follows(c, "numpy RandomState", 42, {1}) for c in columns))

    def test_copied_rows(self):
        g = np.random.default_rng(3)
        table = pd.DataFrame({"time": g.integers(10**5, 10**6, 60), "score": g.normal(size=60).round(3)})
        copied = pd.concat([table, table[10:25]], ignore_index=True)
        copied.insert(0, "id", range(len(copied)))
        self.assertEqual(followup.copied_rows(copied), (15, 15))
        self.assertEqual(followup.copied_rows(table), (0, 0))

    def test_equal_survey_answers_are_not_called_copies(self):
        g = np.random.default_rng(3)
        self.assertEqual(followup.copied_rows(pd.DataFrame(g.integers(1, 4, (300, 3)))), (0, 0))

    def test_generator_of_reads_every_form_in_hits(self):
        for row in scan.read_rows(scan.HERE / "hits.csv"):
            family, seed, stride = followup.generator_of(row)
            self.assertIn(family, ("numpy RandomState", "numpy default_rng", "python random"))
            self.assertGreaterEqual(stride, 1)

    def run_site(self, folder, fetch):
        site = scan.SITES["mendeley"]._replace(list_files=lambda dataset: ([("data.csv", 9, "https://x/data")], False))
        with mock.patch.object(scan, "fetch", fetch), mock.patch.dict(scan.SITES, {"mendeley": site}):
            return followup.run("mendeley", folder)

    def test_run_writes_one_row_and_does_not_repeat_it(self):
        def fetch(url, limit):
            if "datacite" in url:
                text = f"Measured in 200 patients. Values were anonymised. See https://doi.org/{PAPER}."
                attributes = {"titles": [{"title": "=T"}], "descriptions": [{"description": text}],
                              "relatedIdentifiers": []}
                return followup.json.dumps({"data": {"id": DOI, "attributes": attributes}}).encode()
            if "ebi.ac.uk" in url:
                notice = {"commentCorrection": [{"type": "Retraction in"}]}
                paper = {"id": "1", "doi": PAPER, "commentCorrectionList": notice}
                return followup.json.dumps({"resultList": {"result": [paper]}}).encode()
            return study().to_csv(index=False).encode()
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            scan.append_rows(folder / "hits.csv", scan.HITS_FIELDS, [[hit()[field] for field in scan.HITS_FIELDS]])
            self.assertEqual(self.run_site(folder, fetch), [])
            self.assertEqual(self.run_site(folder, mock.Mock(side_effect=AssertionError)), [])
            row, = scan.read_rows(folder / "followups.csv")
        self.assertEqual((row["title"], row["exact"], row["follow"], row["status"]), ("'=T", "rate", "bmi; group", "done"))
        self.assertEqual(row["page_says"], "Values were anonymised")
        self.assertEqual(row["papers"], f"https://doi.org/{PAPER} (Retraction in)")

    def test_refusal_stops_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            other = {**hit(), "doi": "10.17632/abd.1"}
            scan.append_rows(folder / "hits.csv", scan.HITS_FIELDS,
                             [[h[field] for field in scan.HITS_FIELDS] for h in (hit(), other)])
            fetch = mock.Mock(side_effect=scan.Refused("x", 429))
            self.assertEqual(len(self.run_site(folder, fetch)), 1)
            self.assertEqual(fetch.call_count, 1)
            self.assertFalse((folder / "followups.csv").exists())


if __name__ == "__main__":
    unittest.main()
