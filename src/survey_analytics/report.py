"""Markdown report generation with tables.

``generate_markdown_report`` assembles a report from the statistics
modules: an overview line, one section per single-choice, multi-choice,
scale, and open-ended field, plus optional crosstab and grouped-scale
sections. Percentages are formatted with one decimal; means and
standard deviations with two decimals. Pipe characters in labels are
escaped so tables stay valid Markdown.
"""

from __future__ import annotations

from typing import Any, Mapping, Optional, Sequence

from .crosstab import crosstab, group_scale_stats
from .keywords import keyword_frequency, open_texts
from .stats import multi_choice_stats, scale_stats, single_choice_stats

Record = Mapping[str, Any]


def _escape(text: Any) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def _pct(proportion: float) -> str:
    return f"{proportion * 100:.1f}%"


def _num(value: Optional[float]) -> str:
    if value is None:
        return "-"
    return f"{value:.2f}"


def markdown_table(headers: Sequence[str], rows: Sequence[Sequence[Any]]) -> str:
    """Render a GitHub-flavored Markdown table."""
    header_line = "| " + " | ".join(_escape(h) for h in headers) + " |"
    separator = "| " + " | ".join("---" for _ in headers) + " |"
    body = [
        "| " + " | ".join(_escape(cell) for cell in row) + " |" for row in rows
    ]
    return "\n".join([header_line, separator, *body])


def _single_section(records: Sequence[Record], field: str) -> str:
    stats = single_choice_stats(records, field)
    rows = [
        [row["value"], row["count"], _pct(row["proportion"])]
        for row in stats["options"]
    ]
    table = markdown_table(["Option", "Count", "Share"], rows)
    return (
        f"### {field} (single choice)\n\n"
        f"Answered: {stats['answered']} / {stats['total']} "
        f"(missing: {stats['missing']})\n\n{table}"
    )


def _multi_section(
    records: Sequence[Record], field: str, delimiter: str
) -> str:
    stats = multi_choice_stats(records, field, delimiter=delimiter)
    rows = [
        [
            row["value"],
            row["count"],
            _pct(row["proportion"]),
            _pct(row["selection_share"]),
        ]
        for row in stats["options"]
    ]
    table = markdown_table(
        ["Option", "Count", "Respondent share", "Selection share"], rows
    )
    return (
        f"### {field} (multi choice)\n\n"
        f"Respondents: {stats['respondents']} / {stats['total']} "
        f"(missing: {stats['missing']}, "
        f"total selections: {stats['total_selections']})\n\n{table}"
    )


def _scale_section(
    records: Sequence[Record],
    field: str,
    scale_ranges: Mapping[str, tuple[float, float]],
) -> str:
    bounds = scale_ranges.get(field)
    stats = scale_stats(
        records,
        field,
        scale_min=bounds[0] if bounds else None,
        scale_max=bounds[1] if bounds else None,
    )
    summary_rows = [
        ["Count", stats["count"]],
        ["Missing", stats["missing"]],
        ["Mean", _num(stats["mean"])],
        ["Median", _num(stats["median"])],
        ["Std dev (sample)", _num(stats["stdev"])],
        ["Min", _num(stats["min"])],
        ["Max", _num(stats["max"])],
    ]
    summary = markdown_table(["Metric", "Value"], summary_rows)
    dist_rows = [
        [value, count, _pct(count / stats["count"]) if stats["count"] else "0.0%"]
        for value, count in stats["distribution"].items()
    ]
    distribution = markdown_table(["Value", "Count", "Share"], dist_rows)
    return (
        f"### {field} (scale)\n\n{summary}\n\nDistribution:\n\n{distribution}"
    )


def _open_section(records: Sequence[Record], field: str, top_n: int) -> str:
    texts = open_texts(records, field)
    result = keyword_frequency(texts, top_n=top_n)
    rows = [
        [row["keyword"], row["count"], row["doc_count"], _pct(row["doc_proportion"])]
        for row in result["keywords"]
    ]
    table = markdown_table(
        ["Keyword", "Mentions", "Documents", "Document share"], rows
    )
    return (
        f"### {field} (open ended)\n\n"
        f"Answers: {result['documents']} "
        f"(tokens kept: {result['total_tokens']})\n\n{table}"
    )


def _crosstab_section(
    records: Sequence[Record], row_field: str, col_field: str
) -> str:
    table_data = crosstab(records, row_field, col_field)
    headers = [f"{row_field} \\ {col_field}", *table_data["cols"], "Total"]
    rows: list[list[Any]] = []
    for i, row_label in enumerate(table_data["rows"]):
        cells = [
            f"{count} ({_pct(table_data['row_proportions'][i][j])})"
            for j, count in enumerate(table_data["counts"][i])
        ]
        rows.append([row_label, *cells, table_data["row_totals"][i]])
    rows.append(["Total", *table_data["col_totals"], table_data["total"]])
    table = markdown_table(headers, rows)
    return (
        f"### {row_field} x {col_field} (crosstab, row %)\n\n"
        f"Included: {table_data['total']} (excluded: {table_data['excluded']})\n\n"
        f"{table}"
    )


def _group_scale_section(
    records: Sequence[Record],
    group_field: str,
    scale_field: str,
    scale_ranges: Mapping[str, tuple[float, float]],
) -> str:
    bounds = scale_ranges.get(scale_field)
    result = group_scale_stats(
        records,
        group_field,
        scale_field,
        scale_min=bounds[0] if bounds else None,
        scale_max=bounds[1] if bounds else None,
    )
    rows = [
        [
            row["group"],
            row["count"],
            _num(row["mean"]),
            _num(row["median"]),
            _num(row["stdev"]),
        ]
        for row in result["groups"]
    ]
    table = markdown_table(
        ["Group", "Count", "Mean", "Median", "Std dev"], rows
    )
    return (
        f"### {scale_field} by {group_field} (grouped scale)\n\n"
        f"Excluded (missing group): {result['excluded']}\n\n{table}"
    )


def generate_markdown_report(
    records: Sequence[Record],
    *,
    title: str = "Survey Report",
    single_fields: Optional[Sequence[str]] = None,
    multi_fields: Optional[Sequence[str]] = None,
    scale_fields: Optional[Sequence[str]] = None,
    open_fields: Optional[Sequence[str]] = None,
    crosstabs: Optional[Sequence[tuple[str, str]]] = None,
    group_scales: Optional[Sequence[tuple[str, str]]] = None,
    scale_ranges: Optional[Mapping[str, tuple[float, float]]] = None,
    multi_delimiter: str = ";",
    keyword_top_n: int = 15,
    cleaning_summary: Optional[Mapping[str, Any]] = None,
) -> str:
    """Build a Markdown report for the given question configuration.

    ``crosstabs`` items are (row_field, col_field); ``group_scales``
    items are (group_field, scale_field). ``cleaning_summary`` accepts
    the dict from ``CleaningReport.to_dict()`` and adds a data-quality
    section. The report ends with a newline.
    """
    ranges = dict(scale_ranges or {})
    sections: list[str] = [f"# {title}", "", f"Responses: {len(records)}", ""]

    if cleaning_summary is not None:
        rows = [
            ["Rows in", cleaning_summary.get("total_in", "-")],
            ["Rows out", cleaning_summary.get("total_out", "-")],
            ["Duplicates removed", cleaning_summary.get("duplicates_removed", "-")],
            [
                "Dropped (missing required)",
                cleaning_summary.get("rows_dropped_missing_required", "-"),
            ],
            ["Dropped (outlier)", cleaning_summary.get("rows_dropped_outlier", "-")],
        ]
        sections.append("## Data quality")
        sections.append("")
        sections.append(markdown_table(["Metric", "Value"], rows))
        sections.append("")

    single = list(single_fields or [])
    multi = list(multi_fields or [])
    scale = list(scale_fields or [])
    open_ended = list(open_fields or [])
    cross = list(crosstabs or [])
    grouped = list(group_scales or [])

    if single:
        sections.append("## Single-choice questions")
        sections.append("")
        for field_name in single:
            sections.append(_single_section(records, field_name))
            sections.append("")
    if multi:
        sections.append("## Multi-choice questions")
        sections.append("")
        for field_name in multi:
            sections.append(_multi_section(records, field_name, multi_delimiter))
            sections.append("")
    if scale:
        sections.append("## Scale questions")
        sections.append("")
        for field_name in scale:
            sections.append(_scale_section(records, field_name, ranges))
            sections.append("")
    if open_ended:
        sections.append("## Open-ended questions")
        sections.append("")
        for field_name in open_ended:
            sections.append(_open_section(records, field_name, keyword_top_n))
            sections.append("")
    if cross or grouped:
        sections.append("## Cross analysis")
        sections.append("")
        for row_field, col_field in cross:
            sections.append(_crosstab_section(records, row_field, col_field))
            sections.append("")
        for group_field, scale_field in grouped:
            sections.append(
                _group_scale_section(records, group_field, scale_field, ranges)
            )
            sections.append("")

    return "\n".join(sections).rstrip() + "\n"
