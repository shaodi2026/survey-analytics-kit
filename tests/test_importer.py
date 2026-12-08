import unittest

from survey_analytics.importer import clean_records, load_csv_text


class TestLoadCsvText(unittest.TestCase):
    def test_basic_parse(self):
        rows = load_csv_text("id,name\n1,Alice\n2,Bob\n")
        self.assertEqual(rows, [{"id": "1", "name": "Alice"}, {"id": "2", "name": "Bob"}])

    def test_empty_text(self):
        self.assertEqual(load_csv_text(""), [])

    def test_quoted_commas(self):
        rows = load_csv_text('id,note\n1,"a,b"\n')
        self.assertEqual(rows[0]["note"], "a,b")

    def test_type_error(self):
        with self.assertRaises(TypeError):
            load_csv_text(123)  # type: ignore[arg-type]


class TestCleanRecords(unittest.TestCase):
    def test_missing_tokens_become_none(self):
        records, report = clean_records(
            [
                {"id": "1", "a": " NA "},
                {"id": "2", "a": "无"},
                {"id": "3", "a": "x"},
                {"id": "4", "a": ""},
            ],
            id_field="id",
        )
        self.assertEqual([r["a"] for r in records], [None, None, "x", None])
        self.assertEqual(report.missing_counts["a"], 3)

    def test_whitespace_stripped(self):
        records, _ = clean_records([{"a": "  hi  "}])
        self.assertEqual(records[0]["a"], "hi")

    def test_numeric_conversion(self):
        records, report = clean_records(
            [{"s": "3"}, {"s": "4.5"}, {"s": "abc"}],
            numeric_fields=["s"],
        )
        self.assertEqual(records[0]["s"], 3)
        self.assertIsInstance(records[0]["s"], int)
        self.assertEqual(records[1]["s"], 4.5)
        self.assertIsNone(records[2]["s"])
        self.assertEqual(report.type_error_counts["s"], 1)

    def test_outlier_null(self):
        records, report = clean_records(
            [{"s": "9"}, {"s": "3"}],
            numeric_fields=["s"],
            numeric_ranges={"s": (1, 5)},
        )
        self.assertIsNone(records[0]["s"])
        self.assertEqual(records[1]["s"], 3)
        self.assertEqual(report.outlier_counts["s"], 1)

    def test_outlier_clip(self):
        records, _ = clean_records(
            [{"s": "9"}, {"s": "-2"}],
            numeric_fields=["s"],
            numeric_ranges={"s": (1, 5)},
            outlier_strategy="clip",
        )
        self.assertEqual([r["s"] for r in records], [5, 1])

    def test_outlier_drop(self):
        records, report = clean_records(
            [{"s": "9"}, {"s": "3"}],
            numeric_fields=["s"],
            numeric_ranges={"s": (1, 5)},
            outlier_strategy="drop",
        )
        self.assertEqual(len(records), 1)
        self.assertEqual(report.rows_dropped_outlier, 1)

    def test_invalid_strategy(self):
        with self.assertRaises(ValueError):
            clean_records([], outlier_strategy="keep")

    def test_invalid_range(self):
        with self.assertRaises(ValueError):
            clean_records([], numeric_ranges={"s": (5, 1)})

    def test_required_fields_drop(self):
        records, report = clean_records(
            [{"a": "x"}, {"a": ""}, {"b": "y"}],
            required_fields=["a"],
        )
        self.assertEqual(len(records), 1)
        self.assertEqual(report.rows_dropped_missing_required, 2)

    def test_dedup_by_id(self):
        records, report = clean_records(
            [{"id": "1", "a": "x"}, {"id": "1", "a": "y"}, {"id": "2", "a": "z"}],
            id_field="id",
        )
        self.assertEqual([r["a"] for r in records], ["x", "z"])
        self.assertEqual(report.duplicates_removed, 1)

    def test_dedup_by_id_none_ids_kept(self):
        records, report = clean_records(
            [{"id": "", "a": "x"}, {"id": "", "a": "y"}],
            id_field="id",
        )
        self.assertEqual(len(records), 2)
        self.assertEqual(report.duplicates_removed, 0)

    def test_dedup_full_row(self):
        records, report = clean_records(
            [{"a": "x"}, {"a": "x"}, {"a": "y"}]
        )
        self.assertEqual(len(records), 2)
        self.assertEqual(report.duplicates_removed, 1)

    def test_report_totals(self):
        _, report = clean_records([{"a": "x"}, {"a": "x"}])
        data = report.to_dict()
        self.assertEqual(data["total_in"], 2)
        self.assertEqual(data["total_out"], 1)


if __name__ == "__main__":
    unittest.main()
