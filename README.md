# survey-analytics-kit

Zero-dependency Python 3.11+ toolkit for analyzing questionnaire responses:
CSV import and cleaning, single/multi-choice and scale statistics,
cross-tabulation, open-ended keyword extraction (Chinese + English), and
Markdown report generation with tables.

## Use cases

- Customer-satisfaction, employee-engagement, course-feedback, and
  market-research surveys exported as CSV from any survey platform.
- Quick, reproducible analysis without pandas: the same input always
  produces the same numbers, because every rule (missing tokens, outlier
  handling, tie-breaking, tokenization) is explicit and tested.
- Feeding a Markdown report into a wiki, a client deliverable, or a
  data-analysis service pipeline (see "Monetization" below).
- Teaching and auditing: small, readable modules whose statistics are
  verified against brute-force reference implementations on random data.

## Installation

No third-party dependencies. Python 3.11 or newer.

Option A - run from a checkout without installing:

```bash
PYTHONPATH=src python3 examples/demo.py
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Option B - install with pip (setuptools, src layout):

```bash
pip install .
```

Then import it anywhere:

```python
from survey_analytics import clean_records, load_csv, scale_stats
```

## Quick start

```python
from survey_analytics import (
    clean_records, crosstab, generate_markdown_report,
    keyword_frequency, load_csv, open_texts, scale_stats,
    single_choice_stats,
)

raw = load_csv("responses.csv")
records, report = clean_records(
    raw,
    id_field="id",
    required_fields=["channel"],
    numeric_fields=["satisfaction"],
    numeric_ranges={"satisfaction": (1, 5)},
    outlier_strategy="null",   # or "clip" / "drop"
)

print(single_choice_stats(records, "channel"))
print(scale_stats(records, "satisfaction", scale_min=1, scale_max=5))
print(crosstab(records, "age_group", "channel"))
print(keyword_frequency(open_texts(records, "feedback"), top_n=15))

markdown = generate_markdown_report(
    records,
    title="Q4 Customer Survey",
    single_fields=["channel"],
    multi_fields=["features"],
    scale_fields=["satisfaction"],
    open_fields=["feedback"],
    crosstabs=[("age_group", "channel")],
    group_scales=[("age_group", "satisfaction")],
    scale_ranges={"satisfaction": (1, 5)},
    cleaning_summary=report.to_dict(),
)
open("report.md", "w", encoding="utf-8").write(markdown)
```

## API overview

| Module | Main functions | Purpose |
| --- | --- | --- |
| `survey_analytics.importer` | `load_csv`, `load_csv_text`, `clean_records`, `import_csv`, `CleaningReport` | CSV parsing; missing/outlier handling; de-duplication; cleaning audit counts |
| `survey_analytics.stats` | `single_choice_stats`, `multi_choice_stats`, `scale_stats`, `mean`, `median`, `stdev`, `pstdev`, `top_option` | Per-question frequencies, proportions, means, distributions |
| `survey_analytics.crosstab` | `crosstab`, `group_scale_stats`, `group_single_choice_stats` | Group comparisons such as age group x satisfaction |
| `survey_analytics.keywords` | `tokenize`, `keyword_frequency`, `open_texts` | Open-ended keyword ranking with document frequencies |
| `survey_analytics.report` | `generate_markdown_report`, `markdown_table` | Markdown report with tables |

Key conventions (also documented in each module):

- Missing tokens (case-insensitive for ASCII): empty, `NA`, `N/A`,
  `null`, `None`, `-`, `--`, and the Chinese tokens for "none" and
  "not filled in". Missing values become `None` and are excluded from
  denominators but counted separately.
- Multi-choice answers may be delimiter-joined strings (default `;`)
  or lists; repeated selections inside one answer count once.
- Scale `stdev` is the sample standard deviation; `pstdev` is the
  population version. Distributions zero-fill every integer point in a
  declared range.
- Chinese keyword tokenization uses overlapping character bigrams
  (no dictionary needed); English uses lowercase word tokens of
  length >= 2. Built-in stopwords are removable and replaceable.

## Real example (verified output)

`examples/demo.py` builds an 11-row sample survey in code (including one
duplicate id, one out-of-range satisfaction score, and one row missing a
required channel), cleans it, and prints every analysis plus a full
Markdown report. The block below is the program's actual stdout,
captured by running `PYTHONPATH=src python3 examples/demo.py` and
checked verbatim against a fresh run.

```text
=== Cleaning ===
rows in: 11, rows out: 9
duplicates removed: 1
dropped (missing required): 1
outliers nulled: {'satisfaction': 1}

=== Channel (single choice) ===
App: 5 (55.6%)
Store: 2 (22.2%)
Web: 2 (22.2%)

=== Satisfaction (scale 1-5) ===
count=8 mean=4.00 median=4.00 stdev=1.07
distribution: {1: 0, 2: 1, 3: 1, 4: 3, 5: 3}

=== Features (multi choice) ===
Speed: 5 (55.6% of respondents)
Support: 5 (55.6% of respondents)
Price: 4 (44.4% of respondents)

=== Age group x channel (crosstab) ===
rows=['18-25', '26-35', '36-45', '46+'] cols=['App', 'Store', 'Web']
18-25: [1, 0, 1]
26-35: [2, 1, 0]
36-45: [1, 0, 1]
46+: [1, 1, 0]

=== Feedback keywords ===
务态: 4 mentions in 4 answers
态度: 4 mentions in 4 answers
服务: 4 mentions in 4 answers
价格: 3 mentions in 3 answers
app: 2 mentions in 2 answers
fast: 2 mentions in 2 answers
speed: 2 mentions in 2 answers
合理: 2 mentions in 2 answers

=== Markdown report ===
# Demo Survey Report

Responses: 9

## Data quality

| Metric | Value |
| --- | --- |
| Rows in | 11 |
| Rows out | 9 |
| Duplicates removed | 1 |
| Dropped (missing required) | 1 |
| Dropped (outlier) | 0 |

## Single-choice questions

### channel (single choice)

Answered: 9 / 9 (missing: 0)

| Option | Count | Share |
| --- | --- | --- |
| App | 5 | 55.6% |
| Store | 2 | 22.2% |
| Web | 2 | 22.2% |

## Multi-choice questions

### features (multi choice)

Respondents: 9 / 9 (missing: 0, total selections: 14)

| Option | Count | Respondent share | Selection share |
| --- | --- | --- | --- |
| Speed | 5 | 55.6% | 35.7% |
| Support | 5 | 55.6% | 35.7% |
| Price | 4 | 44.4% | 28.6% |

## Scale questions

### satisfaction (scale)

| Metric | Value |
| --- | --- |
| Count | 8 |
| Missing | 1 |
| Mean | 4.00 |
| Median | 4.00 |
| Std dev (sample) | 1.07 |
| Min | 2.00 |
| Max | 5.00 |

Distribution:

| Value | Count | Share |
| --- | --- | --- |
| 1 | 0 | 0.0% |
| 2 | 1 | 12.5% |
| 3 | 1 | 12.5% |
| 4 | 3 | 37.5% |
| 5 | 3 | 37.5% |

## Open-ended questions

### feedback (open ended)

Answers: 9 (tokens kept: 51)

| Keyword | Mentions | Documents | Document share |
| --- | --- | --- | --- |
| 务态 | 4 | 4 | 44.4% |
| 态度 | 4 | 4 | 44.4% |
| 服务 | 4 | 4 | 44.4% |
| 价格 | 3 | 3 | 33.3% |
| app | 2 | 2 | 22.2% |
| fast | 2 | 2 | 22.2% |
| speed | 2 | 2 | 22.2% |
| 合理 | 2 | 2 | 22.2% |
| 格合 | 2 | 2 | 22.2% |
| good | 1 | 1 | 11.1% |
| great | 1 | 1 | 11.1% |
| helpful | 1 | 1 | 11.1% |
| outlier | 1 | 1 | 11.1% |
| patient | 1 | 1 | 11.1% |
| price | 1 | 1 | 11.1% |

## Cross analysis

### age_group x channel (crosstab, row %)

Included: 9 (excluded: 0)

| age_group \ channel | App | Store | Web | Total |
| --- | --- | --- | --- | --- |
| 18-25 | 1 (50.0%) | 0 (0.0%) | 1 (50.0%) | 2 |
| 26-35 | 2 (66.7%) | 1 (33.3%) | 0 (0.0%) | 3 |
| 36-45 | 1 (50.0%) | 0 (0.0%) | 1 (50.0%) | 2 |
| 46+ | 1 (50.0%) | 1 (50.0%) | 0 (0.0%) | 2 |
| Total | 5 | 2 | 2 | 9 |

### satisfaction by age_group (grouped scale)

Excluded (missing group): 0

| Group | Count | Mean | Median | Std dev |
| --- | --- | --- | --- | --- |
| 18-25 | 2 | 4.50 | 4.50 | 0.71 |
| 26-35 | 2 | 4.00 | 4.00 | 1.41 |
| 36-45 | 2 | 3.00 | 3.00 | 1.41 |
| 46+ | 2 | 4.50 | 4.50 | 0.71 |
```

## Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

The suite covers each module plus `tests/test_random_contrast.py`, which
generates randomized survey datasets (fixed seeds, 80-150 rows each) and
compares every statistic item by item against independent brute-force
reference implementations written in the test file.

## Limitations

- CSV only: no Excel, SPSS, or survey-platform API importers yet.
  Convert other formats to CSV first.
- Descriptive statistics only: no significance tests, confidence
  intervals, weighting, or regression. Crosstab percentages describe
  the sample; they do not establish that group differences are real.
- Chinese segmentation is bigram-based, not dictionary-based, so
  cross-word bigrams (for example the middle bigram of a four-character
  phrase) can appear in keyword lists. Treat keywords as a triage aid,
  then read the underlying answers before drawing conclusions.
- Scale questions are treated as numeric; ordinal-only analysis
  (for example medians by group) is available, but the mean of a
  Likert scale still assumes equal spacing.
- Everything runs in memory; extremely large exports (millions of
  rows) should be pre-filtered or processed in chunks by the caller.
- No chart rendering: output is tables and Markdown text, by design.

## Monetization: data-analysis services

This toolkit is built to sit behind a paid survey-analysis service:

- Offer tiered deliverables: cleaning + frequency tables for small
  surveys; add crosstabs and grouped comparisons for the standard tier;
  add keyword themes from open-ended answers and a written Markdown
  report for the premium tier.
- Because the library is deterministic and dependency-free, the same
  pipeline can run in a freelancer workflow, a small agency, or a
  scheduled batch job that turns a client's CSV export into a report
  with no manual spreadsheet work.
- The `CleaningReport` doubles as a data-quality appendix that shows
  clients exactly which rows were dropped and why, which supports
  trust and repeat business.
- Natural upsells the roadmap enables: significance testing, chart
  packs, and platform connectors (survey-tool APIs) as paid add-ons.

## Roadmap

- 1.1: chi-square and proportion-difference tests for crosstabs;
  confidence intervals for proportions and means.
- 1.2: survey weighting (post-stratification) and weighted statistics.
- 1.3: optional chart export (SVG bar charts) embedded in reports.
- 1.4: dictionary-assisted Chinese segmentation as an optional mode,
  keeping bigrams as the zero-dependency default.
- 1.5: importers for common survey-platform CSV dialects and a small
  CLI (`survey-analytics report responses.csv --config survey.json`).

## License

MIT. See `LICENSE`.
