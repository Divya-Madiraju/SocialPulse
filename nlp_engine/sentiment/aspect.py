"""Aspect-based, brand-specific, and product-specific sentiment analysis."""

import re
from dataclasses import dataclass

from nlp_engine.sentiment.lexicon import LexiconSentimentAnalyzer

DEFAULT_ASPECT_TERMS: dict[str, list[str]] = {
    "pricing": ["price", "pricing", "cost", "tier", "subscription", "overpriced", "expensive", "refund", "billing"],
    "support": ["support", "service", "ticket", "help", "response", "answered", "accountability"],
    "performance": ["fast", "slow", "loading", "latency", "uptime", "downtime", "outage", "crash", "crashes", "bug"],
    "usability": ["ui", "interface", "dashboard", "charts", "intuitive", "onboarding", "docs", "documentation", "export"],
    "quality": ["quality", "battery", "camera", "lens", "taste", "roast", "durable", "build"],
    "privacy_security": ["privacy", "security", "permissions", "compliance", "governance", "encryption"],
    "sustainability": ["sustainable", "sustainability", "compostable", "green", "packaging", "eco"],
}

_CLAUSE_SPLIT_RE = re.compile(r"[.!?;]+|\b(?:but|though|however|although|yet)\b", re.IGNORECASE)


@dataclass(slots=True)
class AspectSentimentItem:
    aspect: str
    label: str
    score: float
    confidence: float
    evidence_snippet: str


class AspectSentimentAnalyzer:
    """Splits text into clauses and scores sentiment per detected aspect or brand keyword."""

    def __init__(self, custom_aspects: dict[str, list[str]] | None = None) -> None:
        self.lexicon = LexiconSentimentAnalyzer()
        self.aspect_terms = {**DEFAULT_ASPECT_TERMS, **(custom_aspects or {})}

    def analyze(self, text: str, *, target_terms: list[str] | None = None) -> list[AspectSentimentItem]:
        if not text or not text.strip():
            return []
        clauses = [c.strip() for c in _CLAUSE_SPLIT_RE.split(text) if c.strip()]
        aspect_map = dict(self.aspect_terms)
        if target_terms:
            for term in target_terms:
                clean = term.strip()
                if clean:
                    aspect_map[f"target:{clean.lower()}"] = [clean.lower()]

        results: list[AspectSentimentItem] = []
        seen: set[str] = set()
        for clause in clauses:
            lowered = clause.lower()
            for aspect_name, keywords in aspect_map.items():
                if aspect_name in seen:
                    continue
                if any(re.search(rf"\b{re.escape(kw)}\b", lowered) for kw in keywords):
                    pred = self.lexicon.predict(clause)
                    results.append(
                        AspectSentimentItem(
                            aspect=aspect_name,
                            label=pred.label,
                            score=pred.score,
                            confidence=pred.confidence,
                            evidence_snippet=clause[:200],
                        )
                    )
                    seen.add(aspect_name)
        return results
