import unittest
from datetime import date, timedelta
import numpy as np

from forecast import METHODS, backtest, compare, features, predict


class ForecastTests(unittest.TestCase):
    def setUp(self):
        self.days = [date(2011, 1, 1) + timedelta(days=i) for i in range(731)]
        self.y = np.arange(731, dtype=float) + 100
        self.holidays = [0] * 731

    def test_exact_windows_and_baselines(self):
        rows = backtest(self.days, self.holidays, self.y)
        self.assertEqual((rows[0]["date"], rows[-1]["date"]), ("2012-01-02", "2012-12-30"))
        self.assertEqual(len(rows), len(set(r["date"] for r in rows)))
        self.assertEqual(len(rows), 364)
        for r in rows:
            self.assertEqual(r["last_week"], r["actual"] - 7)
            self.assertEqual(r["four_weeks"], r["actual"] - 17.5)

    def test_future_targets_cannot_change_issued_forecast(self):
        # Replace the entire unobserved future, including the first forecast week.
        t = self.days.index(date(2012, 5, 7))
        changed = self.y.copy()
        changed[t:] = 100000
        a = backtest(self.days, self.holidays, self.y)
        b = backtest(self.days, self.holidays, changed)
        for original, modified in zip(a, b):
            if original["origin"] <= "2012-05-07":
                for model in METHODS:
                    self.assertEqual(original[model], modified[model])

    def test_rejects_untrimmed_history(self):
        with self.assertRaises(ValueError):
            features(self.days, self.holidays, self.y, 366)

    def test_constant_features_and_intercept(self):
        y = predict(np.ones((28, 3)), np.full(28, 15), np.ones((7, 3)))
        np.testing.assert_allclose(y, 15)

    def test_wape_uses_sum_not_mean_percentage(self):
        rows = [{"actual": y, **{k: y+2 for k in METHODS}} for y in [0, 5, 5, 5, 5, 5, 10]]
        r = compare(rows)[0]
        self.assertEqual((r["mae"], r["wape_pct"], r["wins_vs_last_week"]), (2, 40, 0))

    def test_incomplete_week_rejected(self):
        with self.assertRaises(ValueError):
            compare([{"actual": 2}])
