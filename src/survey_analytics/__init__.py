"""survey-analytics-kit: zero-dependency survey response analysis."""

from .crosstab import crosstab, group_scale_stats, group_single_choice_stats
from .importer import (
    CleaningReport,
    clean_records,
    import_csv,
    load_csv,
    load_csv_text,
)
from .keywords import keyword_frequency, open_texts, tokenize
from .report import generate_markdown_report, markdown_table
from .stats import (
    mean,
    median,
    multi_choice_stats,
    pstdev,
    scale_stats,
    single_choice_stats,
    stdev,
    top_option,
)

__version__ = "1.0.0"

__all__ = [
    "CleaningReport",
    "clean_records",
    "crosstab",
    "generate_markdown_report",
    "group_scale_stats",
    "group_single_choice_stats",
    "import_csv",
    "keyword_frequency",
    "load_csv",
    "load_csv_text",
    "markdown_table",
    "mean",
    "median",
    "multi_choice_stats",
    "open_texts",
    "pstdev",
    "scale_stats",
    "single_choice_stats",
    "stdev",
    "tokenize",
    "top_option",
    "__version__",
]
