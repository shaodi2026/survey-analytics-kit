# Changelog

All notable changes to this project are documented here.
The format follows Keep a Changelog, and versions follow Semantic Versioning.

## [1.0.0] - 2026-12-09

### Added

- CSV import (`load_csv`, `load_csv_text`) and cleaning (`clean_records`)
  with missing-token handling, numeric conversion, outlier strategies
  (null / clip / drop), required-field dropping, and de-duplication by id
  or full row, plus a `CleaningReport` with per-field counts.
- Single-choice statistics: counts, proportions, answered/missing totals.
- Multi-choice statistics: respondent share and selection share, with
  per-respondent de-duplication of repeated selections.
- Scale statistics: count, mean, median, sample and population standard
  deviation, min/max, and a zero-filled distribution over a declared range.
- Cross-tabulation with row/column proportions, grouped scale statistics,
  and grouped single-choice statistics.
- Open-ended keyword extraction with documented English token rules and
  Chinese overlapping-bigram rules, stopword filtering, mention counts,
  and document frequencies.
- Markdown report generation with tables for every question type,
  crosstabs, grouped scales, and an optional data-quality section.
- Runnable demo (`examples/demo.py`) and a unittest suite including
  randomized contrast tests against brute-force reference implementations.
