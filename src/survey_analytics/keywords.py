"""Keyword extraction for open-ended answers.

Tokenization rules (deterministic, no external dictionaries):
- Text is lowercased first.
- English/ASCII tokens: runs matching ``[a-z][a-z0-9']*``; trailing
  apostrophes are stripped and tokens shorter than 2 characters are
  dropped (single letters carry no signal in survey text).
- Chinese (Han) tokens: each maximal run of Han characters
  (U+4E00-U+9FFF) of length L contributes its overlapping character
  bigrams when L >= 2 (e.g. "服务态度" -> 服务, 务态, 态度). A run of
  length 1 contributes that single character. Bigrams approximate word
  segmentation without a dictionary; spurious cross-word bigrams can
  appear, which is a documented limitation.
- Digits alone are not tokens. Mixed runs are split at script borders.
- Stopwords: a small built-in English and Chinese stopword set is
  removed by default; callers can pass ``stopwords`` to replace it, or
  ``extra_stopwords`` to extend it.

``keyword_frequency`` reports per keyword: ``count`` (total mentions),
``doc_count`` (number of texts containing it), and ``doc_proportion``
(doc_count / number of non-empty texts).
"""

from __future__ import annotations

import re
from typing import Iterable, Optional, Sequence

ENGLISH_STOPWORDS = frozenset(
    {
        "the", "a", "an", "and", "or", "but", "if", "of", "to", "in", "on",
        "for", "with", "is", "are", "was", "were", "be", "been", "it",
        "its", "this", "that", "i", "we", "you", "he", "she", "they",
        "my", "our", "your", "me", "us", "very", "really", "just", "so",
        "as", "at", "by", "not", "no", "yes", "do", "does", "did", "have",
        "has", "had", "would", "could", "should", "can", "will", "too",
        "more", "most", "much", "many", "also", "than", "then", "there",
        "here", "what", "when", "where", "which", "who", "how", "all",
        "any", "some", "one", "get", "got", "make", "made",
    }
)

CHINESE_STOPWORDS = frozenset(
    {
        "的", "了", "是", "我", "我们", "你", "你们", "他", "她", "他们",
        "这", "这个", "那", "那个", "和", "与", "及", "也", "都", "就",
        "在", "有", "没有", "不", "很", "非常", "比较", "觉得", "感觉",
        "可以", "应该", "需要", "希望", "什么", "怎么", "为什", "什么的",
        "一个", "一些", "时候", "时候的", "但是", "因为", "所以", "如果",
        "还", "还是", "就是", "真的", "太", "更", "最", "呢", "吧", "啊",
        "吗", "嗯", "哦", "对", "好", "好的", "行", "可以的",
    }
)

DEFAULT_STOPWORDS = ENGLISH_STOPWORDS | CHINESE_STOPWORDS

_ASCII_TOKEN_RE = re.compile(r"[a-z][a-z0-9']*")
_HAN_RUN_RE = re.compile(r"[\u4e00-\u9fff]+")


def tokenize(text: str) -> list[str]:
    """Split text into tokens by the rules in the module docstring.

    Tokens are returned in order of appearance across both scripts,
    scanning the text left to right. Stopwords are NOT removed here;
    use ``keyword_frequency`` for stopword filtering.
    """
    if not isinstance(text, str):
        raise TypeError("text must be a str")
    lowered = text.lower()
    tokens: list[tuple[int, str]] = []
    for match in _ASCII_TOKEN_RE.finditer(lowered):
        token = match.group(0).rstrip("'")
        if len(token) >= 2:
            tokens.append((match.start(), token))
    for match in _HAN_RUN_RE.finditer(lowered):
        run = match.group(0)
        start = match.start()
        if len(run) == 1:
            tokens.append((start, run))
        else:
            for i in range(len(run) - 1):
                tokens.append((start + i, run[i : i + 2]))
    tokens.sort(key=lambda item: item[0])
    return [token for _, token in tokens]


def keyword_frequency(
    texts: Sequence[str],
    *,
    top_n: Optional[int] = 20,
    min_count: int = 1,
    stopwords: Optional[Iterable[str]] = None,
    extra_stopwords: Optional[Iterable[str]] = None,
) -> dict:
    """Rank keywords across open-ended answers.

    Returns {"documents", "empty_documents", "total_tokens",
    "keywords": [{"keyword", "count", "doc_count", "doc_proportion"},
    ]} sorted by count descending, then keyword ascending.
    ``top_n=None`` returns every keyword meeting ``min_count``.
    """
    if min_count < 1:
        raise ValueError("min_count must be >= 1")
    if top_n is not None and top_n < 0:
        raise ValueError("top_n must be >= 0 or None")
    stops = (
        set(DEFAULT_STOPWORDS)
        if stopwords is None
        else {str(word).lower() for word in stopwords}
    )
    if extra_stopwords is not None:
        stops |= {str(word).lower() for word in extra_stopwords}

    counts: dict[str, int] = {}
    doc_counts: dict[str, int] = {}
    documents = 0
    empty_documents = 0
    total_tokens = 0
    for text in texts:
        if text is None or (isinstance(text, str) and text.strip() == ""):
            empty_documents += 1
            continue
        documents += 1
        seen_in_doc: set[str] = set()
        for token in tokenize(str(text)):
            if token in stops:
                continue
            total_tokens += 1
            counts[token] = counts.get(token, 0) + 1
            seen_in_doc.add(token)
        for token in seen_in_doc:
            doc_counts[token] = doc_counts.get(token, 0) + 1

    keywords = [
        {
            "keyword": keyword,
            "count": count,
            "doc_count": doc_counts.get(keyword, 0),
            "doc_proportion": (doc_counts.get(keyword, 0) / documents) if documents else 0.0,
        }
        for keyword, count in counts.items()
        if count >= min_count
    ]
    keywords.sort(key=lambda row: (-row["count"], row["keyword"]))
    if top_n is not None:
        keywords = keywords[:top_n]
    return {
        "documents": documents,
        "empty_documents": empty_documents,
        "total_tokens": total_tokens,
        "keywords": keywords,
    }


def open_texts(records: Sequence[dict], field: str) -> list[str]:
    """Collect the non-empty string answers for an open-ended field."""
    texts: list[str] = []
    for record in records:
        value = record.get(field)
        if isinstance(value, str) and value.strip() != "":
            texts.append(value.strip())
    return texts
