"""TF-IDF keyword extraction, bigrams, relevance scoring, and co-occurrence matrix."""

from collections import Counter
from itertools import combinations
from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer

from data_engine.preprocessing.nlp_prep import ENGLISH_STOPWORDS, tokenize


def extract_keywords_corpus(
    texts: list[str],
    *,
    top_k: int = 25,
    ngram_range: tuple[int, int] = (1, 2),
) -> list[dict[str, Any]]:
    """Extract corpus-level top keywords ranked by mean TF-IDF relevance."""
    cleaned_docs = [" ".join(tokenize(t, remove_stopwords=True, lemmatize=False)) for t in texts]
    cleaned_docs = [d for d in cleaned_docs if d.strip()]
    if not cleaned_docs:
        return []

    vectorizer = TfidfVectorizer(
        ngram_range=ngram_range,
        max_features=500,
        stop_words=list(ENGLISH_STOPWORDS),
        sublinear_tf=True,
    )
    matrix = vectorizer.fit_transform(cleaned_docs)
    terms = vectorizer.get_feature_names_out()
    mean_scores = matrix.mean(axis=0).A1

    tf_counts: Counter[str] = Counter()
    for doc in cleaned_docs:
        for tok in doc.split():
            tf_counts[tok] += 1

    ranked = sorted(
        zip(terms, mean_scores, strict=False),
        key=lambda item: float(item[1]),
        reverse=True,
    )[:top_k]

    return [
        {
            "term": str(term),
            "relevance_score": round(float(score), 4),
            "frequency": int(tf_counts.get(term, sum(1 for d in cleaned_docs if term in d))),
        }
        for term, score in ranked
        if score > 0
    ]


def extract_keywords_single(text: str, *, top_k: int = 8) -> list[dict[str, Any]]:
    """Extract top keywords and frequencies for a single document."""
    tokens = tokenize(text, remove_stopwords=True, lemmatize=False)
    if not tokens:
        return []
    counts = Counter(tokens)
    total = len(tokens)
    return [
        {
            "term": term,
            "frequency": count,
            "relevance_score": round(count / total, 4),
        }
        for term, count in counts.most_common(top_k)
    ]


def compute_keyword_cooccurrence(
    texts: list[str],
    *,
    max_pairs: int = 40,
) -> list[dict[str, Any]]:
    """Compute top co-occurring keyword pairs across a set of documents."""
    pair_counts: Counter[tuple[str, str]] = Counter()
    for text in texts:
        unique_tokens = sorted(set(tokenize(text, remove_stopwords=True, lemmatize=False)))[:25]
        for pair in combinations(unique_tokens, 2):
            pair_counts[pair] += 1
    return [
        {"source": a, "target": b, "weight": count}
        for (a, b), count in pair_counts.most_common(max_pairs)
        if count >= 2
    ]
