"""Tokenization, stopword removal, lightweight lemmatization, language detection, and spam pre-filtering."""

import re
from dataclasses import dataclass, field

from data_engine.preprocessing.cleaner import CleanedTextResult, clean_social_text

_TOKEN_RE = re.compile(r"[a-zA-Z\u00C0-\u024F]{2,}")

ENGLISH_STOPWORDS: frozenset[str] = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "been", "being", "but", "by", "can",
        "could", "did", "do", "does", "for", "from", "get", "got", "had", "has", "have",
        "he", "her", "here", "hers", "him", "his", "how", "if", "in", "into", "is", "it",
        "its", "just", "me", "more", "most", "my", "no", "nor", "not", "now", "of", "on",
        "only", "or", "other", "our", "ours", "out", "over", "she", "should", "so", "some",
        "such", "than", "that", "the", "their", "theirs", "them", "then", "there", "these",
        "they", "this", "those", "through", "to", "too", "under", "up", "us", "very", "was",
        "we", "were", "what", "when", "where", "which", "while", "who", "will", "with", "would",
        "you", "your", "yours", "also", "about", "after", "again", "all", "am", "any", "because",
    }
)

_LANG_MARKERS: dict[str, frozenset[str]] = {
    "en": frozenset({"the", "and", "is", "for", "with", "that", "this", "was", "are", "have", "you"}),
    "es": frozenset({"el", "la", "los", "las", "que", "por", "para", "con", "una", "del", "pero", "muy"}),
    "fr": frozenset({"le", "la", "les", "des", "est", "pour", "dans", "que", "une", "avec", "sur", "pas"}),
    "de": frozenset({"der", "die", "das", "und", "ist", "ein", "eine", "für", "mit", "nicht", "auch"}),
    "pt": frozenset({"que", "para", "com", "uma", "por", "mais", "como", "dos", "das", "muito"}),
}

_SPAM_KEYWORDS: frozenset[str] = frozenset(
    {
        "buy now", "click here", "free money", "guaranteed profit", "dm for promo",
        "earn $", "crypto giveaway", "double your", "limited offer", "act now",
        "100% free", "winner selected", "follow for follow",
    }
)

_LEMMA_SUFFIXES = (
    ("ies", "y"),
    ("ation", "ate"),
    ("ments", "ment"),
    ("ness", ""),
    ("ingly", ""),
    ("ing", ""),
    ("ied", "y"),
    ("ers", "er"),
    ("ed", ""),
    ("es", ""),
    ("s", ""),
)


def simple_lemmatize(token: str) -> str:
    """Apply conservative rule-based lemmatization without requiring external downloads."""
    if len(token) <= 4:
        return token
    for suffix, replacement in _LEMMA_SUFFIXES:
        if token.endswith(suffix) and len(token) - len(suffix) >= 3:
            if suffix == "s" and token.endswith(("ss", "us", "is")):
                return token
            return token[: -len(suffix)] + replacement
    return token


def tokenize(text: str, *, remove_stopwords: bool = True, lemmatize: bool = True) -> list[str]:
    """Tokenize normalized text into clean lowercase terms."""
    raw_tokens = _TOKEN_RE.findall(text.lower())
    result: list[str] = []
    for tok in raw_tokens:
        if remove_stopwords and tok in ENGLISH_STOPWORDS:
            continue
        lemma = simple_lemmatize(tok) if lemmatize else tok
        if len(lemma) >= 2 and (not remove_stopwords or lemma not in ENGLISH_STOPWORDS):
            result.append(lemma)
    return result


def detect_language(text: str) -> tuple[str, float]:
    """Detect language using script checks and stopword overlap (returns ISO code, confidence)."""
    if not text or not text.strip():
        return "unknown", 0.0
    if re.search(r"[\u0900-\u097F]", text):
        return "hi", 0.92
    if re.search(r"[\u4E00-\u9FFF]", text):
        return "zh", 0.92
    if re.search(r"[\u3040-\u30FF]", text):
        return "ja", 0.92
    if re.search(r"[\u0600-\u06FF]", text):
        return "ar", 0.90
    if re.search(r"[\u0400-\u04FF]", text):
        return "ru", 0.88

    words = set(re.findall(r"[a-zA-Z\u00C0-\u024F]+", text.lower()))
    if not words:
        return "unknown", 0.0

    best_lang = "en"
    best_hits = 0
    total_hits = 0
    for lang, markers in _LANG_MARKERS.items():
        hits = len(words.intersection(markers))
        total_hits += hits
        if hits > best_hits:
            best_hits = hits
            best_lang = lang

    if best_hits == 0:
        return "en", 0.45
    confidence = round(min(0.98, 0.55 + (best_hits / max(1, total_hits)) * 0.4), 3)
    return best_lang, confidence


def is_spam_candidate(text: str, *, urls: list[str] | None = None, hashtags: list[str] | None = None) -> bool:
    """Fast heuristic spam pre-filter flagging suspicious promotional records."""
    lowered = text.lower()
    if any(phrase in lowered for phrase in _SPAM_KEYWORDS):
        return True
    if urls and len(urls) >= 4:
        return True
    if hashtags and len(hashtags) >= 10:
        return True
    words = lowered.split()
    if len(words) >= 8 and len(set(words)) / len(words) < 0.35:
        return True
    return False


@dataclass(slots=True)
class PreprocessedRecord:
    cleaned: CleanedTextResult
    tokens: list[str] = field(default_factory=list)
    language: str = "en"
    language_confidence: float = 0.5
    word_count: int = 0
    is_spam_candidate: bool = False


def preprocess_text(raw_text: str) -> PreprocessedRecord:
    """Execute the full reusable preprocessing pipeline on a single raw text string."""
    cleaned = clean_social_text(raw_text)
    tokens = tokenize(cleaned.normalized_text)
    language, lang_conf = detect_language(cleaned.cleaned_text)
    spam = is_spam_candidate(raw_text, urls=cleaned.urls, hashtags=cleaned.hashtags)
    return PreprocessedRecord(
        cleaned=cleaned,
        tokens=tokens,
        language=language,
        language_confidence=lang_conf,
        word_count=len(cleaned.cleaned_text.split()) if cleaned.cleaned_text else 0,
        is_spam_candidate=spam,
    )
