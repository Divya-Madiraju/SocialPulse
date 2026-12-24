"""Topic evolution analysis tracking new, persistent, merging, splitting, and declining topics."""

from typing import Any


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a.intersection(b)) / len(a.union(b))


def analyze_topic_evolution(
    previous_topics: list[dict[str, Any]],
    current_topics: list[dict[str, Any]],
    *,
    window_label: str = "recent_window",
    similarity_threshold: float = 0.25,
) -> list[dict[str, Any]]:
    """Compare topic keyword sets across two time windows to classify lifecycle events."""
    events: list[dict[str, Any]] = []
    prev_sets = {t["label"]: set(w.lower() for w in t.get("keywords", [])) for t in previous_topics}
    curr_sets = {t["label"]: set(w.lower() for w in t.get("keywords", [])) for t in current_topics}

    matched_prev: dict[str, list[str]] = {label: [] for label in prev_sets}
    for curr_label, c_words in curr_sets.items():
        matches = []
        best_sim = 0.0
        for prev_label, p_words in prev_sets.items():
            sim = _jaccard(c_words, p_words)
            if sim >= similarity_threshold:
                matches.append(prev_label)
                matched_prev[prev_label].append(curr_label)
                best_sim = max(best_sim, sim)

        if not matches:
            event_type = "new"
        elif len(matches) >= 2:
            event_type = "merging"
        else:
            event_type = "persistent"
        events.append(
            {
                "topic_label": curr_label,
                "event_type": event_type,
                "window_label": window_label,
                "similarity_score": round(best_sim, 4),
                "related_topics": matches,
            }
        )

    for prev_label, children in matched_prev.items():
        if not children:
            events.append(
                {
                    "topic_label": prev_label,
                    "event_type": "declining",
                    "window_label": window_label,
                    "similarity_score": 0.0,
                    "related_topics": [],
                }
            )
        elif len(children) >= 2:
            events.append(
                {
                    "topic_label": prev_label,
                    "event_type": "splitting",
                    "window_label": window_label,
                    "similarity_score": 0.5,
                    "related_topics": children,
                }
            )
    return events
