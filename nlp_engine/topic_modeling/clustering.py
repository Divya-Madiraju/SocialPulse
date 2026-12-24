"""TF-IDF document clustering using K-Means and DBSCAN."""

from collections import Counter
from typing import Any

import numpy as np
from sklearn.cluster import DBSCAN, KMeans
from sklearn.feature_extraction.text import TfidfVectorizer

from data_engine.preprocessing.nlp_prep import ENGLISH_STOPWORDS, tokenize


def cluster_documents(
    texts: list[str],
    *,
    method: str = "kmeans",
    n_clusters: int = 4,
    eps: float = 0.85,
    min_samples: int = 2,
) -> dict[str, Any]:
    """Cluster texts into coherent thematic groups using K-Means or DBSCAN."""
    docs = [" ".join(tokenize(t, remove_stopwords=True, lemmatize=False)) for t in texts]
    valid_indices = [i for i, d in enumerate(docs) if d.strip()]
    if len(valid_indices) < 2:
        return {"method": method, "clusters": [], "noise_count": 0}

    valid_docs = [docs[i] for i in valid_indices]
    vec = TfidfVectorizer(max_features=800, stop_words=list(ENGLISH_STOPWORDS), sublinear_tf=True)
    X = vec.fit_transform(valid_docs)
    terms = vec.get_feature_names_out()

    if method.lower() == "dbscan":
        labels = DBSCAN(eps=eps, min_samples=min_samples, metric="cosine").fit_predict(X)
    else:
        method = "kmeans"
        k = max(1, min(n_clusters, len(valid_docs)))
        labels = KMeans(n_clusters=k, n_init=10, random_state=42).fit_predict(X)

    cluster_buckets: dict[int, list[int]] = {}
    for pos, lbl in enumerate(labels):
        cluster_buckets.setdefault(int(lbl), []).append(pos)

    clusters: list[dict[str, Any]] = []
    noise_count = len(cluster_buckets.pop(-1, []))
    for cid, positions in sorted(cluster_buckets.items()):
        sub_mean = np.asarray(X[positions].mean(axis=0)).ravel()
        top_idx = sub_mean.argsort()[::-1][:5]
        keywords = [str(terms[i]) for i in top_idx if sub_mean[i] > 0]
        clusters.append(
            {
                "cluster_id": cid,
                "label": " / ".join(w.title() for w in keywords[:3]) or f"Cluster {cid}",
                "keywords": keywords,
                "size": len(positions),
                "doc_indices": [valid_indices[p] for p in positions],
            }
        )

    counts = Counter(int(lbl) for lbl in labels if lbl != -1)
    return {
        "method": method,
        "clusters": sorted(clusters, key=lambda c: c["size"], reverse=True),
        "noise_count": noise_count,
        "cluster_count": len(counts),
    }
