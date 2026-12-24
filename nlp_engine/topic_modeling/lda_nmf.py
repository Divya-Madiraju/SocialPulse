"""LDA and NMF topic modeling with keyword extraction and lightweight coherence proxy."""

from typing import Any

import numpy as np
from sklearn.decomposition import NMF, LatentDirichletAllocation
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer

from data_engine.preprocessing.nlp_prep import ENGLISH_STOPWORDS, tokenize


def _coherence_proxy(top_words: list[str], tokenized_docs: list[set[str]]) -> float:
    """Compute a normalized UMass-like pairwise co-occurrence coherence score in [0, 1]."""
    if len(top_words) < 2 or not tokenized_docs:
        return 0.0
    pairs = 0
    hits = 0.0
    for i in range(len(top_words)):
        for j in range(i + 1, len(top_words)):
            a, b = top_words[i], top_words[j]
            da = sum(1 for doc in tokenized_docs if a in doc)
            dab = sum(1 for doc in tokenized_docs if a in doc and b in doc)
            if da > 0:
                hits += dab / da
            pairs += 1
    return round(hits / max(1, pairs), 4)


def run_topic_modeling(
    texts: list[str],
    *,
    method: str = "nmf",
    n_topics: int = 5,
    top_words_per_topic: int = 6,
) -> dict[str, Any]:
    """Discover latent topics using NMF or LDA and return assignments + keyword labels."""
    tokenized = [tokenize(t, remove_stopwords=True, lemmatize=False) for t in texts]
    joined = [" ".join(toks) for toks in tokenized]
    valid_indices = [i for i, d in enumerate(joined) if d.strip()]
    if len(valid_indices) < 2:
        return {"method": method, "topics": [], "assignments": []}

    valid_docs = [joined[i] for i in valid_indices]
    doc_sets = [set(tokenized[i]) for i in valid_indices]
    actual_topics = max(1, min(n_topics, len(valid_docs) - 1 if len(valid_docs) > 2 else 1))

    if method.lower() == "lda":
        vec = CountVectorizer(max_features=800, stop_words=list(ENGLISH_STOPWORDS), min_df=1)
        matrix = vec.fit_transform(valid_docs)
        model: Any = LatentDirichletAllocation(
            n_components=actual_topics, random_state=42, max_iter=15
        )
    else:
        method = "nmf"
        vec = TfidfVectorizer(
            max_features=800,
            stop_words=list(ENGLISH_STOPWORDS),
            sublinear_tf=True,
            min_df=1,
        )
        matrix = vec.fit_transform(valid_docs)
        model = NMF(n_components=actual_topics, random_state=42, init="nndsvda" if actual_topics <= min(matrix.shape) else "random", max_iter=300)

    doc_topic = model.fit_transform(matrix)
    feature_names = vec.get_feature_names_out()

    topics: list[dict[str, Any]] = []
    topic_members: dict[int, list[dict[str, Any]]] = {k: [] for k in range(actual_topics)}
    assignments: list[dict[str, Any]] = []

    for local_pos, orig_idx in enumerate(valid_indices):
        weights = doc_topic[local_pos]
        best_topic = int(np.argmax(weights))
        best_weight = float(weights[best_topic])
        assignments.append(
            {"doc_index": orig_idx, "topic_index": best_topic, "weight": round(best_weight, 4)}
        )
        topic_members[best_topic].append({"doc_index": orig_idx, "weight": round(best_weight, 4)})

    for k in range(actual_topics):
        comp = model.components_[k]
        top_idx = comp.argsort()[::-1][:top_words_per_topic]
        keywords = [str(feature_names[i]) for i in top_idx if comp[i] > 0]
        if not keywords:
            keywords = [f"topic_{k + 1}"]
        label = " / ".join(w.title() for w in keywords[:3])
        topics.append(
            {
                "topic_index": k,
                "label": label,
                "auto_label": label,
                "keywords": keywords,
                "record_count": len(topic_members[k]),
                "coherence_score": _coherence_proxy(keywords, doc_sets),
                "doc_indices": [m["doc_index"] for m in topic_members[k]],
            }
        )

    # Pairwise cosine-like overlap similarity between topic keyword vectors
    comp_norm = model.components_ / (np.linalg.norm(model.components_, axis=1, keepdims=True) + 1e-12)
    sim_matrix = np.round(comp_norm @ comp_norm.T, 4).tolist()

    return {
        "method": method,
        "topics": topics,
        "assignments": assignments,
        "similarity_matrix": sim_matrix,
    }
