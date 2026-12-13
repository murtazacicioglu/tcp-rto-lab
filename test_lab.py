import unittest
from statistics import mean
from xml.etree import ElementTree

from run_lab import TRACES, estimate, render_chart


class LabTests(unittest.TestCase):
    def test_initialization(self):
        self.assertEqual(list(estimate([100]))[0], (100, 100.0, 50.0, 300.0, 1000.0))

    def test_variation_uses_previous_srtt(self):
        self.assertEqual(list(estimate([100, 200]))[1], (200, 112.5, 62.5, 362.5, 1000.0))

    def test_floor_does_not_replace_larger_timeout(self):
        self.assertEqual(list(estimate([500]))[0][-2:], (1500.0, 1500.0))

    def test_clock_granularity(self):
        sample = list(estimate([100] * 40))[-1]
        self.assertAlmostEqual(sample[3], 101.0)

    def test_experiment_and_svg(self):
        self.assertEqual({mean(trace) for trace in TRACES.values()}, {150})
        series = {name: list(estimate(trace)) for name, trace in TRACES.items()}
        self.assertGreater(series["Variable"][-1][3], series["Stable"][-1][3])
        self.assertTrue(all(row[-1] == 1000 for rows in series.values() for row in rows))
        self.assertTrue(ElementTree.fromstring(render_chart(series)).tag.endswith("svg"))


if __name__ == "__main__":
    unittest.main()
