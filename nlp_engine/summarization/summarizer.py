"""Traceable extractive summarizer producing executive, positive, negative, and complaint digests."""

from typing import Any

from nlp_engine.keyword_extraction.extractor import extract_keywords_corpus


def summarize_discussions(
    items: list[dict[str, Any]],
    *,
    scope_type: str = "overall",
    scope_key: str | None = None,
    max_highlights: int = 3,
) -> dict[str, Any]:
    """Build an explainable discussion summary citing the exact source record IDs."""
    if not items:
        return {
            "scope_type": scope_type,
            "scope_key": scope_key,
            "summary_text": "No records matched this scope yet. Import content and run NLP analysis.",
            "positive_highlights": [],
            "negative_highlights": [],
            "key_themes": [],
            "source_record_ids": [],
            "record_count": 0,
        }

    positives = sorted(
        [i for i in items if i.get("sentiment") == "positive"],
        key=lambda x: float(x.get("score") or 0.0),
        reverse=True,
    )
    negatives = sorted(
        [i for i in items if i.get("sentiment") == "negative"],
        key=lambda x: float(x.get("score") or 0.0),
    )
    neutrals = [i for i in items if i.get("sentiment") not in {"positive", "negative"}]

    total = len(items)
    pos_pct = round((len(positives) / total) * 100, 1)
    neg_pct = round((len(negatives) / total) * 100, 1)
    neu_pct = round((len(neutrals) / total) * 100, 1)

    themes = [
        k["term"]
        for k in extract_keywords_corpus([str(i.get("text") or "") for i in items], top_k=6, ngram_range=(1, 2))
    ]
    pos_highlights = [str(p.get("text") or "")[:180].strip() for p in positives[:max_highlights]]
    neg_highlights = [str(n.get("text") or "")[:180].strip() for n in negatives[:max_highlights]]

    cited_ids: list[str] = []
    for entry in positives[:max_highlights] + negatives[:max_highlights] + neutrals[:2]:
        rid = str(entry.get("id") or "")
        if rid and rid not in cited_ids:
            cited_ids.append(rid)

    theme_str = ", ".join(themes[:4]) if themes else "general discussion"
    tone = "generally positive" if pos_pct >= neg_pct + 10 else ("generally negative" if neg_pct >= pos_pct + 10 else "mixed/balanced")
    summary = (
        f"Across {total} analyzed records ({scope_type}"
        f"{f': {scope_key}' if scope_key else ''}), public tone is {tone}: "
        f"{pos_pct}% positive, {neg_pct}% negative, and {neu_pct}% neutral. "
        f"Dominant themes include {theme_str}. "
        f"Summary statements trace directly to {len(cited_ids)} supporting source record(s)."
    )

    return {
        "scope_type": scope_type,
        "scope_key": scope_key,
        "summary_text": summary,
        "positive_highlights": pos_highlights,
        "negative_highlights": neg_highlights,
        "key_themes": themes,
        "source_record_ids": cited_ids,
        "record_count": total,
    }
