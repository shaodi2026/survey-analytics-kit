import math
import unittest

from survey_analytics.stats import (
    mean,
    median,
    multi_choice_stats,
    pstdev,
    scale_stats,
    single_choice_stats,
    stdev,
    top_option,
)


class TestHelpers(unittest.TestCase):
    def test_mean(self):
        self.assertEqual(mean([1, 2, 3]), 2.0)
        self.assertIsNone(mean([]))

    def test_median_odd_even(self):
        self.assertEqual(median([3, 1, 2]), 2)
        self.assertEqual(median([1, 2, 3, 4]), 2.5)
        self.assertIsNone(median([]))

    def test_stdev_sample_vs_population(self):
        values = [2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0]
        self.assertAlmostEqual(pstdev(values), 2.0)
        self.assertAlmostEqual(stdev(values), math.sqrt(32 / 7))
        self.assertEqual(stdev([5.0]), 0.0)
        self.assertEqual(pstdev([]), 0.0)


class TestSingleChoice(unittest.TestCase):
    def test_counts_and_proportions(self):
        records = [{"c": "App"}, {"c": "Web"}, {"c": "App"}, {"c": None}, {"c": " "}]
        result = single_choice_stats(records, "c")
        self.assertEqual(result["answered"], 3)
        self.assertEqual(result["missing"], 2)
        self.assertEqual(result["options"][0]["value"], "App")
        self.assertEqual(result["options"][0]["count"], 2)
        self.assertAlmostEqual(result["options"][0]["proportion"], 2 / 3)
        self.assertAlmostEqual(result["options"][1]["proportion"], 1 / 3)

    def test_tie_break_by_value(self):
        records = [{"c": "B"}, {"c": "A"}]
        result = single_choice_stats(records, "c")
        self.assertEqual([o["value"] for o in result["options"]], ["A", "B"])

    def test_empty(self):
        result = single_choice_stats([], "c")
        self.assertEqual(result["answered"], 0)
        self.assertEqual(result["options"], [])
        self.assertIsNone(top_option(result))

    def test_top_option(self):
        result = single_choice_stats([{"c": "X"}, {"c": "X"}, {"c": "Y"}], "c")
        self.assertEqual(top_option(result)["value"], "X")


class TestMultiChoice(unittest.TestCase):
    def test_string_answers(self):
        records = [
            {"f": "Speed;Price"},
            {"f": "Speed"},
            {"f": ""},
            {"f": "Price;Price"},
        ]
        result = multi_choice_stats(records, "f")
        self.assertEqual(result["respondents"], 3)
        self.assertEqual(result["missing"], 1)
        self.assertEqual(result["total_selections"], 4)
        by_value = {o["value"]: o for o in result["options"]}
        self.assertEqual(by_value["Speed"]["count"], 2)
        self.assertEqual(by_value["Price"]["count"], 2)
        self.assertAlmostEqual(by_value["Speed"]["proportion"], 2 / 3)
        self.assertAlmostEqual(by_value["Speed"]["selection_share"], 0.5)

    def test_list_answers(self):
        records = [{"f": ["A", "B"]}, {"f": ["A"]}]
        result = multi_choice_stats(records, "f")
        by_value = {o["value"]: o for o in result["options"]}
        self.assertEqual(by_value["A"]["count"], 2)
        self.assertEqual(by_value["B"]["count"], 1)

    def test_custom_delimiter(self):
        records = [{"f": "A|B"}, {"f": "B"}]
        result = multi_choice_stats(records, "f", delimiter="|")
        self.assertEqual(result["total_selections"], 3)


class TestScale(unittest.TestCase):
    def test_basic(self):
        records = [{"s": 1}, {"s": 2}, {"s": 3}, {"s": 4}, {"s": 5}, {"s": None}]
        result = scale_stats(records, "s", scale_min=1, scale_max=5)
        self.assertEqual(result["count"], 5)
        self.assertEqual(result["missing"], 1)
        self.assertEqual(result["mean"], 3.0)
        self.assertEqual(result["median"], 3.0)
        self.assertEqual(result["min"], 1.0)
        self.assertEqual(result["max"], 5.0)
        self.assertEqual(result["distribution"], {1: 1, 2: 1, 3: 1, 4: 1, 5: 1})

    def test_zero_filled_distribution(self):
        result = scale_stats([{"s": 3}], "s", scale_min=1, scale_max=5)
        self.assertEqual(result["distribution"], {1: 0, 2: 0, 3: 1, 4: 0, 5: 0})

    def test_string_numbers_and_garbage(self):
        records = [{"s": "4"}, {"s": "bad"}, {"s": ""}]
        result = scale_stats(records, "s")
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["missing"], 2)
        self.assertEqual(result["mean"], 4.0)

    def test_empty(self):
        result = scale_stats([], "s")
        self.assertEqual(result["count"], 0)
        self.assertIsNone(result["mean"])
        self.assertEqual(result["distribution"], {})

    def test_bad_range(self):
        with self.assertRaises(ValueError):
            scale_stats([], "s", scale_min=5, scale_max=1)

    def test_out_of_range_value_counted(self):
        result = scale_stats([{"s": 9}], "s", scale_min=1, scale_max=5)
        self.assertEqual(result["distribution"][9], 1)
        self.assertEqual(result["max"], 9.0)


if __name__ == "__main__":
    unittest.main()
