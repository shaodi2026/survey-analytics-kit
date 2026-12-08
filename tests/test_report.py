import unittest

from survey_analytics.report import generate_markdown_report, markdown_table

RECORDS = [
    {"channel": "App", "sat": 5, "features": "Speed;Price", "age": "18-25", "fb": "fast app"},
    {"channel": "Web", "sat": 3, "features": "Speed", "age": "26-35", "fb": "slow service"},
    {"channel": "App", "sat": 4, "features": "Price", "age": "18-25", "fb": "fast service"},
]


class TestMarkdownTable(unittest.TestCase):
    def test_basic(self):
        table = markdown_table(["A", "B"], [[1, 2], [3, 4]])
        self.assertEqual(table, "| A | B |\n| --- | --- |\n| 1 | 2 |\n| 3 | 4 |")

    def test_pipe_escaped(self):
        table = markdown_table(["A"], [["x|y"]])
        self.assertIn("x\\|y", table)


class TestReport(unittest.TestCase):
    def test_full_report_sections(self):
        report = generate_markdown_report(
            RECORDS,
            title="My Report",
            single_fields=["channel"],
            multi_fields=["features"],
            scale_fields=["sat"],
            open_fields=["fb"],
            crosstabs=[("age", "channel")],
            group_scales=[("age", "sat")],
            scale_ranges={"sat": (1, 5)},
        )
        self.assertTrue(report.startswith("# My Report"))
        self.assertIn("Responses: 3", report)
        self.assertIn("## Single-choice questions", report)
        self.assertIn("### channel (single choice)", report)
        self.assertIn("| App | 2 | 66.7% |", report)
        self.assertIn("## Multi-choice questions", report)
        self.assertIn("## Scale questions", report)
        self.assertIn("| Mean | 4.00 |", report)
        self.assertIn("## Open-ended questions", report)
        self.assertIn("| fast | 2 | 2 | 66.7% |", report)
        self.assertIn("## Cross analysis", report)
        self.assertIn("### age x channel (crosstab, row %)", report)
        self.assertIn("### sat by age (grouped scale)", report)
        self.assertTrue(report.endswith("\n"))

    def test_cleaning_summary_section(self):
        report = generate_markdown_report(
            RECORDS,
            cleaning_summary={
                "total_in": 5,
                "total_out": 3,
                "duplicates_removed": 1,
                "rows_dropped_missing_required": 1,
                "rows_dropped_outlier": 0,
            },
        )
        self.assertIn("## Data quality", report)
        self.assertIn("| Duplicates removed | 1 |", report)

    def test_empty_records(self):
        report = generate_markdown_report([], single_fields=["channel"])
        self.assertIn("Responses: 0", report)
        self.assertIn("Answered: 0 / 0", report)

    def test_no_sections(self):
        report = generate_markdown_report(RECORDS)
        self.assertEqual(report, "# Survey Report\n\nResponses: 3\n")


if __name__ == "__main__":
    unittest.main()
