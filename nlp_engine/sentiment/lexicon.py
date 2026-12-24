"""Rule/lexicon-based sentiment analyzer with negation, intensifiers, emoji polarity, and sentence scoring."""

import math
import re
from dataclasses import dataclass, field

_POSITIVE_LEXICON: dict[str, float] = {
    "love": 2.4, "loved": 2.4, "great": 2.0, "awesome": 2.5, "excellent": 2.6, "amazing": 2.5,
    "fantastic": 2.5, "wonderful": 2.4, "best": 2.3, "brilliant": 2.4, "good": 1.4, "happy": 2.1,
    "delighted": 2.4, "thrilled": 2.5, "excited": 2.1, "impressed": 2.0, "impressive": 2.0,
    "smooth": 1.5, "smoothly": 1.5, "fast": 1.3, "reliable": 1.9, "reliability": 1.6, "trustworthy": 2.0,
    "helpful": 1.7, "clear": 1.2, "concise": 1.2, "clean": 1.2, "intuitive": 1.8, "effortless": 1.8,
    "painless": 1.7, "polished": 1.5, "strong": 1.3, "promising": 1.5, "sustainable": 1.3,
    "sustainability": 1.1, "recommend": 1.8, "satisfied": 1.9, "appreciate": 1.7, "outstanding": 2.5,
    "accurate": 1.7, "accuracy": 1.5, "zero": 0.0, "praise": 1.9, "super": 1.6, "win": 1.6,
    "outperform": 1.8, "positive": 1.5, "value": 1.1, "durable": 1.5, "easy": 1.3, "quickly": 1.2,
    "immediately": 0.8, "saved": 1.3, "sharpness": 1.1, "richer": 1.2, "simpler": 1.2,
}

_NEGATIVE_LEXICON: dict[str, float] = {
    "hate": -2.6, "terrible": -2.6, "awful": -2.5, "worst": -2.7, "bad": -1.8, "poor": -1.9,
    "disappointed": -2.2, "disappointing": -2.2, "frustrated": -2.2, "frustrating": -2.1,
    "annoying": -1.9, "broken": -2.2, "crash": -2.1, "crashes": -2.1, "crashing": -2.1, "bug": -1.6,
    "outage": -2.4, "downtime": -2.3, "slow": -1.6, "delay": -1.4, "delays": -1.4, "delayed": -1.4,
    "waiting": -0.9, "bitter": -1.8, "watery": -1.6, "overpriced": -2.1, "unacceptable": -2.5,
    "unreliable": -2.2, "fail": -1.9, "failed": -1.9, "failures": -2.0, "error": -1.4, "errors": -1.4,
    "backlash": -2.0, "complaint": -1.6, "refund": -1.1, "spam": -2.0, "scam": -2.6, "worried": -1.6,
    "dangerous": -2.3, "confusing": -1.5, "cluttered": -1.6, "miserable": -2.4, "regretting": -2.2,
    "weak": -1.6, "exhausted": -1.7, "unresolved": -1.8, "issue": -0.8, "issues": -0.8,
    "problem": -1.1, "congestion": -1.2, "painfully": -1.8, "worse": -2.0, "accountability": -0.9,
    "doubled": -0.8, "timeout": -1.5, "timeouts": -1.5, "forever": -0.9,
}

_NEGATIONS = frozenset({"not", "no", "never", "neither", "nor", "hardly", "barely", "without", "didn't", "don't", "isn't", "wasn't", "won't", "can't", "cannot"})
_INTENSIFIERS = {"very": 1.35, "extremely": 1.5, "really": 1.25, "super": 1.35, "absolutely": 1.45, "completely": 1.4, "totally": 1.3, "genuinely": 1.25, "honestly": 1.15, "slightly": 0.6, "somewhat": 0.7}
_EMOJI_POLARITY = {"😊": 1.5, "😍": 2.0, "🔥": 1.3, "👍": 1.4, "🚀": 1.3, "🎉": 1.6, "❤️": 2.0, "😡": -2.0, "😠": -1.8, "😢": -1.6, "👎": -1.8, "💔": -1.9, "😞": -1.7}

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")
_WORD_RE = re.compile(r"[a-zA-Z']+|[😊😍🔥👍🚀🎉😡😠😢👎😞❤️💔]")


@dataclass(slots=True)
class SentimentPrediction:
    label: str
    score: float  # -1.0 .. 1.0
    confidence: float  # 0.0 .. 1.0
    model_name: str = "lexicon_v1"
    sentence_scores: list[dict[str, object]] = field(default_factory=list)
    explanation: str = ""
    limitations: str = (
        "Lexicon scoring may miss sarcasm, subtle idioms, or domain-specific phrasing. "
        "Treat predictions as probabilistic indicators, not guaranteed facts."
    )


def _score_sentence(sentence: str) -> tuple[float, list[str]]:
    tokens = _WORD_RE.findall(sentence)
    raw = 0.0
    evidence: list[str] = []
    for idx, tok in enumerate(tokens):
        if tok in _EMOJI_POLARITY:
            val = _EMOJI_POLARITY[tok]
            raw += val
            evidence.append(f"{tok}({val:+.1f})")
            continue
        lower = tok.lower()
        base = _POSITIVE_LEXICON.get(lower, _NEGATIVE_LEXICON.get(lower, 0.0))
        if base == 0.0:
            continue

        # Handle special phrasing like "zero downtime" / "zero errors"
        if idx > 0 and tokens[idx - 1].lower() == "zero" and base < 0:
            base = abs(base) * 0.7

        window_prev = [t.lower() for t in tokens[max(0, idx - 3) : idx]]
        negated = any(w in _NEGATIONS for w in window_prev)
        multiplier = 1.0
        if idx > 0 and tokens[idx - 1].lower() in _INTENSIFIERS:
            multiplier = _INTENSIFIERS[tokens[idx - 1].lower()]

        contribution = base * multiplier * (-0.75 if negated else 1.0)
        raw += contribution
        tag = f"not_{lower}" if negated else lower
        evidence.append(f"{tag}({contribution:+.2f})")

    if sentence.count("!") > 0 and abs(raw) > 0:
        raw *= min(1.25, 1.0 + 0.08 * sentence.count("!"))

    normalized = math.tanh(raw / 3.0)
    return round(normalized, 4), evidence


class LexiconSentimentAnalyzer:
    """Fast, explainable rule-based sentiment analyzer with sentence-level breakdown."""

    model_name = "lexicon_v1"

    def predict(self, text: str) -> SentimentPrediction:
        if not text or not text.strip():
            return SentimentPrediction(label="neutral", score=0.0, confidence=0.35, explanation="Empty text.")

        sentences = [s.strip() for s in _SENTENCE_SPLIT_RE.split(text.strip()) if s.strip()]
        if not sentences:
            sentences = [text.strip()]

        sentence_results: list[dict[str, object]] = []
        scores: list[float] = []
        all_evidence: list[str] = []
        for sent in sentences:
            sc, ev = _score_sentence(sent)
            lbl = "positive" if sc >= 0.15 else ("negative" if sc <= -0.15 else "neutral")
            sentence_results.append({"sentence": sent[:240], "score": sc, "label": lbl})
            scores.append(sc)
            all_evidence.extend(ev)

        avg_score = round(sum(scores) / len(scores), 4)
        if avg_score >= 0.15:
            label = "positive"
            confidence = min(0.95, 0.55 + abs(avg_score) * 0.4)
        elif avg_score <= -0.15:
            label = "negative"
            confidence = min(0.95, 0.55 + abs(avg_score) * 0.4)
        else:
            label = "neutral"
            confidence = max(0.45, 0.78 - abs(avg_score) * 1.2)

        explanation = (
            f"Lexicon cues: {', '.join(all_evidence[:6])}"
            if all_evidence
            else "No strong polarity terms detected; classified as neutral."
        )
        return SentimentPrediction(
            label=label,
            score=avg_score,
            confidence=round(confidence, 4),
            model_name=self.model_name,
            sentence_scores=sentence_results,
            explanation=explanation,
        )
