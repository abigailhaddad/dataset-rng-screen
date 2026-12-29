"""Run with: python -m unittest -v"""
import random
import unittest

import numpy as np
import pandas as pd

import detector


def match(values):
    return detector.find_match(pd.Series(values))


def python_rows(n):
    """A record drawn field by field, the way a simple script would."""
    g = random.Random(42)
    return pd.DataFrame([(g.randint(18, 80), g.choice("MF"), round(g.uniform(50, 100), 1), g.randint(90, 180))
                         for _ in range(n)], columns=["age", "sex", "weight", "pressure"])


def luckiest_window(width, seed=42):
    """Random values, and the stretch of the generator's output that correlates best with them."""
    stream = detector.continuous_stream("numpy RandomState normal", seed)
    noise = np.random.RandomState(97531).normal(size=width)
    rows = detector.standardized(detector.windows(stream, width, 1))
    best = int(np.argmax(rows @ noise))
    return stream[best:best + width]


class Generated(unittest.TestCase):
    def assert_match(self, values, *words):
        found = match(values)
        self.assertIsNotNone(found)
        for word in words:
            self.assertIn(word, found.generator)

    def test_rounded_normal(self):
        self.assert_match(np.round(np.random.RandomState(42).normal(120, 15, 150), 1), "RandomState normal", "seed 42")

    def test_less_common_seed(self):
        self.assert_match(np.round(np.random.RandomState(7).normal(120, 15, 150), 1), "seed 7")

    def test_clipped_normal(self):
        values = np.clip(np.round(np.random.RandomState(42).normal(45, 15, 150)), 30, 60)
        self.assert_match(values, "RandomState normal", "seed 42")

    def test_truncated_to_whole_numbers(self):
        self.assert_match(np.random.default_rng(0).normal(60, 12, 200).astype(int), "default_rng normal", "seed 0")

    def test_uniform(self):
        self.assert_match(np.round(np.random.default_rng(77).uniform(2, 9, 150), 2), "default_rng uniform", "seed 77")

    def test_lognormal(self):
        self.assert_match(np.round(np.random.RandomState(1).lognormal(3, 0.5, 150), 1), "RandomState normal", "seed 1")

    def test_full_precision(self):
        self.assert_match(np.random.default_rng(123).exponential(5, 60), "default_rng exponential", "seed 123")

    def test_randint_after_other_draws(self):
        g = np.random.RandomState(42)
        g.randint(0, 65, 300)
        self.assert_match(g.randint(25, 90, 300), "randint(25 to 89)", "seed 42")

    def test_even_choice(self):
        self.assert_match(np.random.RandomState(42).choice(["a", "b", "c"], 200), "choice of 3", "seed 42")

    def test_weighted_choice(self):
        values = np.random.RandomState(42).choice(["I", "II", "III"], 200, p=[0.5, 0.3, 0.2])
        self.assert_match(values, "weighted choice", "seed 42")

    def test_python_row_by_row(self):
        table = python_rows(150)
        self.assert_match(table["age"], "python random randint", "seed 42")
        self.assert_match(table["pressure"], "python random randint", "seed 42")
        self.assert_match(table["weight"], "python random uniform", "seed 42")

    def test_numpy_row_by_row(self):
        g = np.random.RandomState(123)
        rows = [(g.randint(18, 66), g.uniform(18, 35), g.randint(100, 200)) for _ in range(150)]
        self.assert_match([r[2] for r in rows], "RandomState randint", "seed 123")

    def test_one_percent_edited(self):
        values = np.round(np.random.RandomState(42).normal(120, 15, 200), 1)
        values[[70, 140]] = 300
        self.assert_match(values, "seed 42")


class NotGenerated(unittest.TestCase):
    def test_seeds_that_are_not_searched(self):
        for seed in range(500_000, 500_008):
            g = np.random.RandomState(seed)
            with self.subTest(seed=seed):
                self.assertIsNone(match(g.randint(18, 80, 150)))
                self.assertIsNone(match(np.round(g.normal(10, 2, 150), 2)))
                self.assertIsNone(match(np.round(g.uniform(20, 60, 150), 1)))
                self.assertIsNone(match(np.round(g.lognormal(1, 1, 45), 2)))
                self.assertIsNone(match(g.choice(["a", "b"], 150, p=[0.7, 0.3])))
                self.assertIsNone(match(g.randint(1, 6, 45)))

    def test_too_few_rows_even_if_exact(self):
        self.assertIsNone(match(np.random.RandomState(42).normal(120, 15, detector.MIN_ROWS - 1)))

    def test_short_column_with_very_high_correlation(self):
        for width in (20, 30):
            draws = luckiest_window(width)
            values = np.round(draws + 0.1 * np.random.RandomState(8).normal(size=width), 2)
            self.assertGreater(np.corrcoef(values, draws)[0, 1], 0.98)
            self.assertIsNone(match(values))

    def test_long_column_with_high_correlation_but_not_equal(self):
        draws = np.random.RandomState(42).normal(size=300)
        values = np.round(120 + 15 * (draws + 0.1 * np.random.RandomState(8).normal(size=300)), 1)
        self.assertGreater(np.corrcoef(values, draws)[0, 1], 0.99)
        self.assertIsNone(match(values))

    def test_start_matches_but_rest_does_not(self):
        halves = [np.random.RandomState(seed).normal(size=60) for seed in (42, 500_000)]
        self.assertIsNone(match(np.round(np.concatenate(halves), 2)))

    def test_few_values_carry_too_little_evidence(self):
        self.assertIsNone(match(np.random.RandomState(42).choice(["a", "b"], 45)))

    def test_ids_constants_and_blanks(self):
        self.assertIsNone(match(range(1, 200)))
        self.assertIsNone(match([5] * 200))
        self.assertIsNone(match([None] * 200))
        self.assertIsNone(match(["x"] * 199 + ["y"]))


if __name__ == "__main__":
    unittest.main()
