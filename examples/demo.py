"""Runnable demo: import, clean, analyze, and report on sample data.

Run from the repository root:

    PYTHONPATH=src python3 examples/demo.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from survey_analytics import (
    clean_records,
    crosstab,
    generate_markdown_report,
    keyword_frequency,
    load_csv_text,
    multi_choice_stats,
    open_texts,
    scale_stats,
    single_choice_stats,
)

CSV_TEXT = """id,age_group,channel,satisfaction,features,feedback
1,18-25,App,5,Speed;Price,Fast app and good price
2,18-25,Web,4,Speed,Speed is great but support is slow
3,26-35,App,5,Price;Support,服务态度很好，价格合理
4,26-35,Store,3,Support,服务态度一般，排队时间长
5,36-45,App,4,Speed;Support,App speed fast, support helpful
6,36-45,Web,2,Price,价格太高，服务态度差
7,46+,Store,4,Support,Store staff helpful and patient
8,46+,App,5,Speed;Price;Support,速度快，价格合理，服务态度好
2,18-25,Web,4,Speed,Speed is great but support is slow
9,26-35,App,9,Speed,Outlier score row
10,18-25,,4,Price,Missing channel row
"""


def main() -> None:
    raw = load_csv_text(CSV_TEXT)
    records, report = clean_records(
        raw,
        id_field="id",
        required_fields=["channel"],
        numeric_fields=["satisfaction"],
        numeric_ranges={"satisfaction": (1, 5)},
        outlier_strategy="null",
    )
    print("=== Cleaning ===")
    print(f"rows in: {report.total_in}, rows out: {report.total_out}")
    print(f"duplicates removed: {report.duplicates_removed}")
    print(f"dropped (missing required): {report.rows_dropped_missing_required}")
    print(f"outliers nulled: {report.outlier_counts}")

    print("\n=== Channel (single choice) ===")
    channel = single_choice_stats(records, "channel")
    for row in channel["options"]:
        print(f"{row['value']}: {row['count']} ({row['proportion'] * 100:.1f}%)")

    print("\n=== Satisfaction (scale 1-5) ===")
    sat = scale_stats(records, "satisfaction", scale_min=1, scale_max=5)
    print(f"count={sat['count']} mean={sat['mean']:.2f} median={sat['median']:.2f} "
          f"stdev={sat['stdev']:.2f}")
    print(f"distribution: {sat['distribution']}")

    print("\n=== Features (multi choice) ===")
    features = multi_choice_stats(records, "features")
    for row in features["options"]:
        print(f"{row['value']}: {row['count']} "
              f"({row['proportion'] * 100:.1f}% of respondents)")

    print("\n=== Age group x channel (crosstab) ===")
    table = crosstab(records, "age_group", "channel")
    print(f"rows={table['rows']} cols={table['cols']}")
    for label, counts in zip(table["rows"], table["counts"]):
        print(f"{label}: {counts}")

    print("\n=== Feedback keywords ===")
    keywords = keyword_frequency(open_texts(records, "feedback"), top_n=8)
    for row in keywords["keywords"]:
        print(f"{row['keyword']}: {row['count']} mentions "
              f"in {row['doc_count']} answers")

    print("\n=== Markdown report ===")
    print(
        generate_markdown_report(
            records,
            title="Demo Survey Report",
            single_fields=["channel"],
            multi_fields=["features"],
            scale_fields=["satisfaction"],
            open_fields=["feedback"],
            crosstabs=[("age_group", "channel")],
            group_scales=[("age_group", "satisfaction")],
            scale_ranges={"satisfaction": (1, 5)},
            cleaning_summary=report.to_dict(),
        )
    )


if __name__ == "__main__":
    main()
