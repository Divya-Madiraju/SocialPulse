"""Ten-emotion detection engine with configurable lexicon scoring and distributions."""

import re
from dataclasses import dataclass, field

EMOTION_LEXICONS: dict[str, tuple[str, ...]] = {
    "happiness": ("happy", "joy", "cheerful", "delighted", "glad", "wonderful", "uplifting", "grateful", "celebrate", "smile", "pleasant", "loved", "love", "awesome"),
    "anger": ("angry", "furious", "mad", "outraged", "rage", "unfair", "hate", "hostile", "infuriating", "unacceptable", "backlash"),
    "sadness": ("sad", "heartbroken", "disappointed", "disappointing", "tragic", "grief", "unhappy", "regret", "regretting", "loss", "miserable", "lonely", "closing"),
    "fear": ("fear", "worried", "anxious", "scared", "nervous", "afraid", "concern", "breach", "uncertainty", "instability", "risk", "threat", "dangerous"),
    "surprise": ("surprise", "surprised", "shocked", "astonished", "unexpected", "whoa", "dramatic", "twist", "stunned", "wow", "didn't expect", "did not expect"),
    "disgust": ("disgust", "disgusting", "repulsed", "revolting", "foul", "rotten", "gross", "awful", "bitter", "watery", "spam", "clickbait", "manipulative"),
    "excitement": ("excited", "exciting", "thrilled", "pumped", "hyped", "energized", "keynote", "amazing", "fantastic", "brilliant", "can't wait", "cannot wait"),
    "frustration": ("frustrated", "frustrating", "annoying", "stuck", "fed up", "exasperated", "ugh", "crash", "crashes", "crashing", "timeout", "timeouts", "waiting", "slow", "broken", "bug", "forever"),
    "trust": ("trust", "trustworthy", "reliable", "reliability", "dependable", "confident", "assured", "solid", "transparent", "transparency", "verified", "secure", "zero downtime"),
    "anticipation": ("anticipation", "looking forward", "awaiting", "eagerly", "upcoming", "next quarter", "roadmap", "promising", "expecting", "expects", "preview", "starting"),
}

_WORD_RE = re.compile(r"[a-z]+")


@dataclass(slots=True)
class EmotionPrediction:
    primary_emotion: str
    confidence: float
    scores: dict[str, float] = field(default_factory=dict)
    model_name: str = "emotion_lexicon_v1"
    limitations: str = "Emotion detection reflects lexical cues and does not establish speaker intent or inner state."


class EmotionAnalyzer:
    """Scores text across 10 configurable emotion dimensions."""

    model_name = "emotion_lexicon_v1"

    def __init__(self, lexicons: dict[str, tuple[str, ...]] | None = None) -> None:
        self.lexicons = lexicons or EMOTION_LEXICONS

    def predict(self, text: str) -> EmotionPrediction:
        lowered = (text or "").lower()
        words = set(_WORD_RE.findall(lowered))
        raw_scores: dict[str, float] = {}
        for emotion, cues in self.lexicons.items():
            score = 0.0
            for cue in cues:
                if " " in cue:
                    if cue in lowered:
                        score += 1.6
                elif cue in words:
                    score += 1.0
            raw_scores[emotion] = round(score, 3)

        total = sum(raw_scores.values())
        if total == 0:
            uniform = {k: 0.0 for k in self.lexicons}
            uniform["trust"] = 0.1
            return EmotionPrediction(
                primary_emotion="trust",
                confidence=0.25,
                scores=uniform,
                model_name=self.model_name,
            )

        normalized = {k: round(v / total, 4) for k, v in raw_scores.items()}
        primary = max(normalized.items(), key=lambda item: item[1])
        confidence = round(min(0.95, 0.4 + primary[1] * 0.55), 4)
        return EmotionPrediction(
            primary_emotion=primary[0],
            confidence=confidence,
            scores=normalized,
            model_name=self.model_name,
        )
