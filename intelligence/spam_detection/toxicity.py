"""Explainable toxicity, harassment, abuse, and threat indicator scoring."""

import re
from typing import Any

_CATEGORIES: dict[str, tuple[str, ...]] = {
    "harassment": ("idiot", "stupid", "moron", "pathetic", "loser", "trash", "garbage", "shut up"),
    "threat": ("destroy you", "hurt you", "kill", "burn it down", "attack them", "bomb"),
    "abuse": ("scum", "disgusting pig", "worthless", "hate you", "die"),
    "hate_indicator": ("subhuman", "inferior race", "go back to"),
}


def analyze_toxicity(text: str) -> dict[str, Any]:
    """Flag potentially toxic language with transparent cue matching and disclaimers."""
    lowered = (text or "").lower()
    matched: list[str] = []
    best_cat = "clean"
    best_hits = 0
    total_hits = 0

    for category, terms in _CATEGORIES.items():
        hits = 0
        for term in terms:
            if re.search(rf"\b{re.escape(term)}\b", lowered):
                hits += 1
                total_hits += 1
                matched.append(f"{category}:{term}")
        if hits > best_hits:
            best_hits = hits
            best_cat = category

    score = round(min(0.98, total_hits * 0.35), 3)
    return {
        "toxicity_score": score,
        "primary_category": best_cat,
        "is_flagged": score >= 0.35,
        "matched_signals": matched,
        "disclaimer": (
            "Automated cue-based moderation signal intended for human review; "
            "do not label individuals as harmful based solely on isolated text."
        ),
    }
