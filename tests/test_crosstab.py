import unittest

from survey_analytics.crosstab import (
    crosstab,
    group_scale_stats,
    group_single_choice_stats,
)

RECORDS = [
    {"age": "18-25", "channel": "App", "sat": 5},
    {"age": "18-25", "channel": "Web", "sat": 3},
    {"age": "26-35", "channel": "App", "sat": 4},
    {"age": "26-35", "channel": "App", "sat": 2},
    {"age": "26-35", "channel": None, "sat": 1},
    {"age": None, "channel": "Web", "sat": 5},
]


class TestCrosstab(unittest.TestCase):
    def test_counts(self):
        result = crosstab(RECORDS, "age", "channel")
        self.assertEqual(result["rows"], ["18-25", "26-35"])
        self.assertEqual(result["cols"], ["App", "Web"])
        self.assertEqual(result["counts"], [[1, 1], [2, 0]])
        self.assertEqual(result["row_totals"], [2, 2])
        self.assertEqual(result["col_totals"], [3, 1])
        self.assertEqual(result["total"], 4)
        self.assertEqual(result["excluded"], 2)

    def test_proportions(self):
        result = crosstab(RECORDS, "age", "channel")
        self.assertEqual(result["row_proportions"], [[0.5, 0.5], [1.0, 0.0]])
        self.assertAlmostEqual(result["col_proportions"][0][0], 1 / 3)
        self.assertAlmostEqual(result["col_proportions"][1][0], 2 / 3)
        self.assertEqual(result["col_proportions"][0][1], 1.0)

    def test_empty(self):
        result = crosstab([], "a", "b")
        self.assertEqual(result["total"], 0)
        self.assertEqual(result["rows"], [])
        self.assertEqual(result["counts"], [])


class TestGroupScale(unittest.TestCase):
    def test_group_means(self):
        result = group_scale_stats(RECORDS, "age", "sat", scale_min=1, scale_max=5)
        self.assertEqual(result["excluded"], 1)
        by_group = {row["group"]: row for row in result["groups"]}
        self.assertEqual(by_group["18-25"]["count"], 2)
        self.assertEqual(by_group["18-25"]["mean"], 4.0)
        self.assertEqual(by_group["26-35"]["count"], 3)
        self.assertAlmostEqual(by_group["26-35"]["mean"], 7 / 3)
        self.assertEqual(by_group["26-35"]["distribution"][1], 1)


class TestGroupSingleChoice(unittest.TestCase):
    def test_group_options(self):
        result = group_single_choice_stats(RECORDS, "age", "channel")
        self.assertEqual(result["excluded"], 1)
        by_group = {row["group"]: row for row in result["groups"]}
        self.assertEqual(by_group["26-35"]["answered"], 2)
        self.assertEqual(by_group["26-35"]["missing"], 1)
        self.assertEqual(by_group["26-35"]["options"][0]["value"], "App")
        self.assertEqual(by_group["26-35"]["options"][0]["proportion"], 1.0)


if __name__ == "__main__":
    unittest.main()
