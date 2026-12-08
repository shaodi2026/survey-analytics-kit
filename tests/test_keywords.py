import unittest

from survey_analytics.keywords import keyword_frequency, open_texts, tokenize


class TestTokenize(unittest.TestCase):
    def test_english(self):
        self.assertEqual(tokenize("Fast app, fast service!"), ["fast", "app", "fast", "service"])

    def test_single_letters_dropped(self):
        self.assertEqual(tokenize("a b cd"), ["cd"])

    def test_apostrophe(self):
        self.assertEqual(tokenize("don't stop"), ["don't", "stop"])

    def test_chinese_bigrams(self):
        self.assertEqual(tokenize("服务态度"), ["服务", "务态", "态度"])

    def test_chinese_single_char(self):
        self.assertEqual(tokenize("好"), ["好"])

    def test_mixed_order(self):
        self.assertEqual(tokenize("速度 fast 很快"), ["速度", "fast", "很快"])

    def test_digits_ignored(self):
        self.assertEqual(tokenize("123 45"), [])

    def test_type_error(self):
        with self.assertRaises(TypeError):
            tokenize(None)  # type: ignore[arg-type]


class TestKeywordFrequency(unittest.TestCase):
    def test_counts_and_docs(self):
        texts = ["fast app fast", "fast service", "slow service"]
        result = keyword_frequency(texts, top_n=None)
        by_kw = {row["keyword"]: row for row in result["keywords"]}
        self.assertEqual(result["documents"], 3)
        self.assertEqual(by_kw["fast"]["count"], 3)
        self.assertEqual(by_kw["fast"]["doc_count"], 2)
        self.assertAlmostEqual(by_kw["fast"]["doc_proportion"], 2 / 3)
        self.assertEqual(by_kw["service"]["count"], 2)
        self.assertEqual(result["keywords"][0]["keyword"], "fast")

    def test_stopwords_removed(self):
        result = keyword_frequency(["the app is fast and the service is good"], top_n=None)
        keywords = {row["keyword"] for row in result["keywords"]}
        self.assertNotIn("the", keywords)
        self.assertIn("app", keywords)

    def test_chinese_keywords(self):
        result = keyword_frequency(["服务态度好", "服务态度差"], top_n=None)
        by_kw = {row["keyword"]: row for row in result["keywords"]}
        self.assertEqual(by_kw["服务"]["count"], 2)
        self.assertEqual(by_kw["服务"]["doc_count"], 2)

    def test_empty_texts(self):
        result = keyword_frequency(["", "  ", None], top_n=None)  # type: ignore[list-item]
        self.assertEqual(result["documents"], 0)
        self.assertEqual(result["empty_documents"], 3)
        self.assertEqual(result["keywords"], [])

    def test_top_n_and_min_count(self):
        texts = ["apple banana cherry", "apple banana", "apple"]
        result = keyword_frequency(texts, top_n=1)
        self.assertEqual(len(result["keywords"]), 1)
        self.assertEqual(result["keywords"][0]["keyword"], "apple")
        result2 = keyword_frequency(texts, top_n=None, min_count=2)
        self.assertEqual({r["keyword"] for r in result2["keywords"]}, {"apple", "banana"})

    def test_extra_stopwords(self):
        result = keyword_frequency(["apple banana"], top_n=None, extra_stopwords=["apple"])
        self.assertEqual([r["keyword"] for r in result["keywords"]], ["banana"])

    def test_invalid_args(self):
        with self.assertRaises(ValueError):
            keyword_frequency([], min_count=0)
        with self.assertRaises(ValueError):
            keyword_frequency([], top_n=-1)

    def test_tie_break_alphabetical(self):
        result = keyword_frequency(["banana apple"], top_n=None)
        self.assertEqual([r["keyword"] for r in result["keywords"]], ["apple", "banana"])


class TestOpenTexts(unittest.TestCase):
    def test_collect(self):
        records = [{"f": " hello "}, {"f": ""}, {"f": None}, {"g": "x"}, {"f": 5}]
        self.assertEqual(open_texts(records, "f"), ["hello"])


if __name__ == "__main__":
    unittest.main()
