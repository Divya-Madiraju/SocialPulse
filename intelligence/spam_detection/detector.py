"""Spam and suspicious repetitive engagement pattern scoring."""

from collections import Counter
import re
from typing import Any

_SPAM_PHRASES = (
    "buy now", "click here", "free money", "guaranteed profit", "crypto giveaway",
    "double your money", "act now", "100% free", "limited offer", "dm for promo",
    "follow for follow", "winner selected", "cash prize", "urgent claim",
)
_URL_RE = re.compile(r"https?://\S+")
_HASHTAG_RE = re.compile(r"#\w+")


def score_spam(text: str, *, corpus_frequency: int = 1) -> dict[str, Any]:
    """Compute explainable spam probability (0..1) without declaring accounts as bots."""
    raw = text or ""
    lowered = raw.lower()
    signals: list[str] = []
    score = 0.0

    phrase_hits = [p for p in _SPAM_PHRASES if p in lowered]
    if phrase_hits:
        score += min(0.65, 0.25 * len(phrase_hits))
        signals.append(f"Promotional phrases: {', '.join(phrase_hits[:4])}")

    urls = _URL_RE.findall(raw)
    if len(urls) >= 3:
        score += 0.2
        signals.append(f"High URL count ({len(urls)})")

    tags = _HASHTAG_RE.findall(raw)
    if len(tags) >= 8:
        score += 0.15
        signals.append(f"Excessive hashtags ({len(tags)})")

    if raw.count("!") >= 4:
        score += 0.12
        signals.append(f"Repeated exclamation marks ({raw.count('!')})")

    alpha = [c for c in raw if c.isalpha()]
    if len(alpha) >= 15 and sum(1 for c in alpha if c.isupper()) / len(alpha) > 0.65:
        score += 0.15
        signals.append("Excessive uppercase ratio")

    words = re.findall(r"[a-z0-9]+", lowered)
    if len(words) >= 8:
        unique_ratio = len(set(words)) / len(words)
        if unique_ratio < 0.45:
            score += 0.2
            signals.append(f"High word repetition (unique ratio {unique_ratio:.2f})")

    if corpus_frequency >= 3:
        score += 0.25
        signals.append(f"Near-duplicate text repeated {corpus_frequency} times")

    prob = round(min(0.99, score), 3)
    return {
        "spam_probability": prob,
        "is_flagged": prob >= 0.45,
        "signals": signals,
        "disclaimer": "Pattern-based spam indicator; not definitive proof of automated bot activity.",
    }


def analyze_corpus_spam(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    norm_counts = Counter(str(r.get("text") or "").strip().lower() for r in records)
    results = []
    for rec in records:
        text = str(rec.get("text") or "")
        res = score_spam(text, corpus_frequency=norm_counts[text.strip().lower()])
        results.append({"raw_content_id": rec.get("id"), "text_preview": text[:140], **res})
    return results
