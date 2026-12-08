"""Randomized contrast tests.

Random datasets are generated with fixed seeds, and every result from
the library is compared item by item against a brute-force reference
implementation written independently in this file (plain loops, no
library calls for the reference values).
"""

import math
import random
import unittest

from survey_analytics.crosstab import crosstab, group_scale_stats
from survey_analytics.importer import clean_records
from survey_analytics.keywords import keyword_frequency
from survey_analytics.stats import (
    multi_choice_stats,
    scale_stats,
    single_choice_stats,
)

CHANNELS = ["App", "Web", "Store"]
AGES = ["18-25", "26-35", "36-45", "46+"]
FEATURES = ["Speed", "Price", "Support", "Design"]
WORDS = ["fast", "slow", "good", "price", "service", "app", "support", "easy"]
HAN_PHRASES = ["服务态度", "价格合理", "速度很快", "排队时间", "界面简单"]


def make_random_records(rng, n):
    records = []
    for i in range(n):
        channel = rng.choice(CHANNELS + [None, ""])
        age = rng.choice(AGES + [None])
        sat = rng.choice([1, 2, 3, 4, 5, None, "4", "bad"])
        picks = rng.sample(FEATURES, rng.randint(0, 3))
        features = ";".join(picks)
        if rng.random() < 0.3:
            feedback = " ".join(rng.choice(WORDS) for _ in range(rng.randint(1, 5)))
        else:
            feedback = "，".join(rng.choice(HAN_PHRASES) for _ in range(rng.randint(1, 3)))
        records.append(
            {
                "id": str(rng.randint(1, max(2, n // 2))),
                "channel": channel,
                "age": age,
                "sat": sat,
                "features": features,
                "feedback": feedback,
            }
        )
    return records


# --- Brute-force references (independent implementations) ---

def brute_single(records, field):
    counts = {}
    missing = 0
    for r in records:
        v = r.get(field)
        if v is None or (isinstance(v, str) and v.strip() == ""):
            missing += 1
        else:
            v = v.strip() if isinstance(v, str) else v
            counts[v] = counts.get(v, 0) + 1
    answered = 0
    for c in counts.values():
        answered += c
    options = []
    for v, c in counts.items():
        options.append((v, c, c / answered if answered else 0.0))
    options.sort(key=lambda t: (-t[1], str(t[0])))
    return answered, missing, options


def brute_multi(records, field, delimiter=";"):
    counts = {}
    respondents = 0
    missing = 0
    total_sel = 0
    for r in records:
        v = r.get(field)
        if v is None or (isinstance(v, str) and v.strip() == ""):
            missing += 1
            continue
        parts = []
        for p in str(v).split(delimiter):
            p = p.strip()
            if p and p not in parts:
                parts.append(p)
        if not parts:
            missing += 1
            continue
        respondents += 1
        total_sel += len(parts)
        for p in parts:
            counts[p] = counts.get(p, 0) + 1
    options = []
    for v, c in counts.items():
        options.append(
            (v, c, c / respondents if respondents else 0.0,
             c / total_sel if total_sel else 0.0)
        )
    options.sort(key=lambda t: (-t[1], t[0]))
    return respondents, missing, total_sel, options


def brute_scale(records, field, lo, hi):
    values = []
    missing = 0
    for r in records:
        v = r.get(field)
        if isinstance(v, bool) or v is None:
            missing += 1
            continue
        if isinstance(v, (int, float)):
            values.append(float(v))
            continue
        if isinstance(v, str):
            if v.strip() == "":
                missing += 1
                continue
            try:
                values.append(float(v.strip()))
            except ValueError:
                missing += 1
            continue
        missing += 1
    n = len(values)
    mean = sum(values) / n if n else None
    if n:
        ordered = sorted(values)
        median = ordered[n // 2] if n % 2 else (ordered[n // 2 - 1] + ordered[n // 2]) / 2
        var_pop = sum((x - mean) ** 2 for x in values) / n
        var_samp = sum((x - mean) ** 2 for x in values) / (n - 1) if n > 1 else 0.0
        vmin, vmax = min(values), max(values)
    else:
        median = vmin = vmax = None
        var_pop = var_samp = 0.0
    dist = {}
    p = math.ceil(lo)
    while p <= math.floor(hi):
        dist[int(p)] = 0
        p += 1
    for x in values:
        k = int(x) if float(x).is_integer() else x
        dist[k] = dist.get(k, 0) + 1
    dist = {k: dist[k] for k in sorted(dist, key=lambda k: float(k))}
    return {
        "count": n, "missing": missing, "mean": mean, "median": median,
        "stdev": math.sqrt(var_samp), "pstdev": math.sqrt(var_pop),
        "min": vmin, "max": vmax, "distribution": dist,
    }


def brute_crosstab(records, row_field, col_field):
    rows_set, cols_set = set(), set()
    pairs = {}
    excluded = 0
    for r in records:
        rv, cv = r.get(row_field), r.get(col_field)
        if rv is None or cv is None or (isinstance(rv, str) and rv.strip() == "") \
                or (isinstance(cv, str) and cv.strip() == ""):
            excluded += 1
            continue
        rv = rv.strip() if isinstance(rv, str) else rv
        cv = cv.strip() if isinstance(cv, str) else cv
        rows_set.add(rv)
        cols_set.add(cv)
        pairs[(rv, cv)] = pairs.get((rv, cv), 0) + 1
    rows = sorted(rows_set, key=str)
    cols = sorted(cols_set, key=str)
    counts = [[pairs.get((rv, cv), 0) for cv in cols] for rv in rows]
    row_totals = [sum(c) for c in counts]
    col_totals = [sum(counts[i][j] for i in range(len(rows))) for j in range(len(cols))]
    return rows, cols, counts, row_totals, col_totals, excluded


def brute_tokenize(text):
    text = text.lower()
    tokens = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if "a" <= ch <= "z":
            j = i
            while j < n and (("a" <= text[j] <= "z") or text[j].isdigit() or text[j] == "'"):
                j += 1
            tok = text[i:j].rstrip("'")
            if len(tok) >= 2:
                tokens.append(tok)
            i = j
        elif "\u4e00" <= ch <= "\u9fff":
            j = i
            while j < n and "\u4e00" <= text[j] <= "\u9fff":
                j += 1
            run = text[i:j]
            if len(run) == 1:
                tokens.append(run)
            else:
                for k in range(len(run) - 1):
                    tokens.append(run[k:k + 2])
            i = j
        else:
            i += 1
    return tokens


class TestRandomContrast(unittest.TestCase):
    SEEDS = [1, 7, 42, 2026, 9999]

    def test_single_choice_contrast(self):
        for seed in self.SEEDS:
            rng = random.Random(seed)
            records = make_random_records(rng, 120)
            result = single_choice_stats(records, "channel")
            answered, missing, options = brute_single(records, "channel")
            self.assertEqual(result["answered"], answered, f"seed {seed}")
            self.assertEqual(result["missing"], missing, f"seed {seed}")
            self.assertEqual(len(result["options"]), len(options), f"seed {seed}")
            for got, (value, count, prop) in zip(result["options"], options):
                self.assertEqual(got["value"], value)
                self.assertEqual(got["count"], count)
                self.assertAlmostEqual(got["proportion"], prop)

    def test_multi_choice_contrast(self):
        for seed in self.SEEDS:
            rng = random.Random(seed + 100)
            records = make_random_records(rng, 120)
            result = multi_choice_stats(records, "features")
            respondents, missing, total_sel, options = brute_multi(records, "features")
            self.assertEqual(result["respondents"], respondents, f"seed {seed}")
            self.assertEqual(result["missing"], missing, f"seed {seed}")
            self.assertEqual(result["total_selections"], total_sel, f"seed {seed}")
            self.assertEqual(len(result["options"]), len(options), f"seed {seed}")
            for got, (value, count, prop, share) in zip(result["options"], options):
                self.assertEqual(got["value"], value)
                self.assertEqual(got["count"], count)
                self.assertAlmostEqual(got["proportion"], prop)
                self.assertAlmostEqual(got["selection_share"], share)

    def test_scale_contrast(self):
        for seed in self.SEEDS:
            rng = random.Random(seed + 200)
            records = make_random_records(rng, 150)
            result = scale_stats(records, "sat", scale_min=1, scale_max=5)
            ref = brute_scale(records, "sat", 1, 5)
            for key in ("count", "missing", "distribution"):
                self.assertEqual(result[key], ref[key], f"seed {seed} key {key}")
            for key in ("mean", "median", "stdev", "pstdev", "min", "max"):
                if ref[key] is None:
                    self.assertIsNone(result[key], f"seed {seed} key {key}")
                else:
                    self.assertAlmostEqual(result[key], ref[key], places=9,
                                           msg=f"seed {seed} key {key}")

    def test_crosstab_contrast(self):
        for seed in self.SEEDS:
            rng = random.Random(seed + 300)
            records = make_random_records(rng, 150)
            result = crosstab(records, "age", "channel")
            rows, cols, counts, row_totals, col_totals, excluded = brute_crosstab(
                records, "age", "channel"
            )
            self.assertEqual(result["rows"], rows, f"seed {seed}")
            self.assertEqual(result["cols"], cols, f"seed {seed}")
            self.assertEqual(result["counts"], counts, f"seed {seed}")
            self.assertEqual(result["row_totals"], row_totals, f"seed {seed}")
            self.assertEqual(result["col_totals"], col_totals, f"seed {seed}")
            self.assertEqual(result["excluded"], excluded, f"seed {seed}")
            self.assertEqual(result["total"], sum(row_totals), f"seed {seed}")
            for i in range(len(rows)):
                for j in range(len(cols)):
                    expected = counts[i][j] / row_totals[i] if row_totals[i] else 0.0
                    self.assertAlmostEqual(result["row_proportions"][i][j], expected)
                    expected_c = counts[i][j] / col_totals[j] if col_totals[j] else 0.0
                    self.assertAlmostEqual(result["col_proportions"][i][j], expected_c)

    def test_group_scale_contrast(self):
        for seed in self.SEEDS:
            rng = random.Random(seed + 400)
            records = make_random_records(rng, 150)
            result = group_scale_stats(records, "age", "sat", scale_min=1, scale_max=5)
            # brute per-group
            groups = {}
            excluded = 0
            for r in records:
                age = r.get("age")
                if age is None or (isinstance(age, str) and age.strip() == ""):
                    excluded += 1
                else:
                    groups.setdefault(age, []).append(r)
            self.assertEqual(result["excluded"], excluded, f"seed {seed}")
            self.assertEqual(
                [row["group"] for row in result["groups"]],
                sorted(groups, key=str),
                f"seed {seed}",
            )
            for row in result["groups"]:
                ref = brute_scale(groups[row["group"]], "sat", 1, 5)
                self.assertEqual(row["count"], ref["count"])
                self.assertEqual(row["distribution"], ref["distribution"])
                if ref["mean"] is None:
                    self.assertIsNone(row["mean"])
                else:
                    self.assertAlmostEqual(row["mean"], ref["mean"], places=9)
                    self.assertAlmostEqual(row["median"], ref["median"], places=9)
                    self.assertAlmostEqual(row["stdev"], ref["stdev"], places=9)

    def test_keywords_contrast(self):
        for seed in self.SEEDS:
            rng = random.Random(seed + 500)
            records = make_random_records(rng, 80)
            texts = [r["feedback"] for r in records]
            result = keyword_frequency(texts, top_n=None)
            # brute counts (same stopword set is part of the spec; import
            # the constant only, counting logic is brute force)
            from survey_analytics.keywords import DEFAULT_STOPWORDS

            counts, doc_counts = {}, {}
            docs = 0
            for text in texts:
                if not text or text.strip() == "":
                    continue
                docs += 1
                seen = set()
                for tok in brute_tokenize(text):
                    if tok in DEFAULT_STOPWORDS:
                        continue
                    counts[tok] = counts.get(tok, 0) + 1
                    seen.add(tok)
                for tok in seen:
                    doc_counts[tok] = doc_counts.get(tok, 0) + 1
            expected = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
            self.assertEqual(result["documents"], docs, f"seed {seed}")
            self.assertEqual(len(result["keywords"]), len(expected), f"seed {seed}")
            for got, (kw, count) in zip(result["keywords"], expected):
                self.assertEqual(got["keyword"], kw)
                self.assertEqual(got["count"], count)
                self.assertEqual(got["doc_count"], doc_counts[kw])
                self.assertAlmostEqual(got["doc_proportion"], doc_counts[kw] / docs)

    def test_cleaning_contrast(self):
        for seed in self.SEEDS:
            rng = random.Random(seed + 600)
            records = make_random_records(rng, 100)
            cleaned, report = clean_records(
                records,
                id_field="id",
                required_fields=["channel"],
                numeric_fields=["sat"],
                numeric_ranges={"sat": (1, 5)},
                outlier_strategy="null",
            )
            # brute cleaning
            seen_ids = set()
            expected = []
            dup = 0
            dropped_required = 0
            outliers = 0
            for r in records:
                channel = r["channel"]
                if isinstance(channel, str):
                    channel = channel.strip() or None
                sat = r["sat"]
                if isinstance(sat, str):
                    try:
                        sat = int(sat)
                    except ValueError:
                        try:
                            sat = float(sat)
                        except ValueError:
                            sat = None
                if isinstance(sat, (int, float)) and (sat < 1 or sat > 5):
                    outliers += 1
                    sat = None
                if channel is None:
                    dropped_required += 1
                    continue
                if r["id"] in seen_ids:
                    dup += 1
                    continue
                seen_ids.add(r["id"])
                expected.append((r["id"], channel, sat))
            self.assertEqual(report.duplicates_removed, dup, f"seed {seed}")
            self.assertEqual(report.rows_dropped_missing_required, dropped_required,
                             f"seed {seed}")
            self.assertEqual(report.outlier_counts.get("sat", 0), outliers, f"seed {seed}")
            self.assertEqual(len(cleaned), len(expected), f"seed {seed}")
            for got, (eid, channel, sat) in zip(cleaned, expected):
                self.assertEqual(got["id"], eid)
                self.assertEqual(got["channel"], channel)
                self.assertEqual(got["sat"], sat)

    def test_empty_and_tiny_datasets(self):
        for records in ([], [{"channel": "App", "sat": 5, "features": "Speed",
                              "age": "18-25", "feedback": "good"}]):
            result = single_choice_stats(records, "channel")
            answered, missing, options = brute_single(records, "channel")
            self.assertEqual(result["answered"], answered)
            self.assertEqual(result["missing"], missing)
            self.assertEqual(len(result["options"]), len(options))
            scale = scale_stats(records, "sat", scale_min=1, scale_max=5)
            ref = brute_scale(records, "sat", 1, 5)
            self.assertEqual(scale["count"], ref["count"])
            self.assertEqual(scale["distribution"], ref["distribution"])


if __name__ == "__main__":
    unittest.main()
