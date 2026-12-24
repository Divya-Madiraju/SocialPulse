"""HTML stripping, Unicode normalization, and URL/mention/hashtag/emoji extraction."""

import html
import re
import unicodedata
from dataclasses import dataclass, field

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_URL_RE = re.compile(r"https?://[^\s<>\"']+|www\.[^\s<>\"']+")
_HASHTAG_RE = re.compile(r"(?<!\w)#([A-Za-z0-9_]{2,64})")
_MENTION_RE = re.compile(r"(?<!\w)@([A-Za-z0-9_]{2,64})")
_EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001F5FF"
    "\U0001F600-\U0001F64F"
    "\U0001F680-\U0001F6FF"
    "\U0001F700-\U0001F77F"
    "\U0001F780-\U0001F7FF"
    "\U0001F800-\U0001F8FF"
    "\U0001F900-\U0001F9FF"
    "\U0001FA00-\U0001FAFF"
    "\u2600-\u26FF"
    "\u2700-\u27BF"
    "]+"
)
_REPEATED_CHAR_RE = re.compile(r"(.)\1{3,}")
_MULTI_SPACE_RE = re.compile(r"\s+")


@dataclass(slots=True)
class CleanedTextResult:
    original_text: str
    cleaned_text: str
    normalized_text: str
    hashtags: list[str] = field(default_factory=list)
    mentions: list[str] = field(default_factory=list)
    urls: list[str] = field(default_factory=list)
    emojis: list[str] = field(default_factory=list)
    is_empty: bool = False


def clean_social_text(raw_text: str) -> CleanedTextResult:
    """Clean raw social media text while preserving extracted metadata separately."""
    if not raw_text:
        return CleanedTextResult(original_text="", cleaned_text="", normalized_text="", is_empty=True)

    # Unicode NFKC normalization + HTML unescape + tag removal
    text = html.unescape(unicodedata.normalize("NFKC", raw_text))
    text = _HTML_TAG_RE.sub(" ", text)

    urls = list(dict.fromkeys(_URL_RE.findall(text)))
    hashtags = list(dict.fromkeys(h.lower() for h in _HASHTAG_RE.findall(text)))
    mentions = list(dict.fromkeys(m.lower() for m in _MENTION_RE.findall(text)))
    emojis: list[str] = []
    for chunk in _EMOJI_RE.findall(text):
        emojis.extend(list(chunk))

    cleaned = _URL_RE.sub(" ", text)
    cleaned = _EMOJI_RE.sub(" ", cleaned)
    cleaned = _MULTI_SPACE_RE.sub(" ", cleaned).strip()

    # Normalized form for NLP matching (lowercase, collapse excessive repeats, strip @ prefix)
    normalized = cleaned.lower()
    normalized = _MENTION_RE.sub(" ", normalized)
    normalized = _REPEATED_CHAR_RE.sub(r"\1\1", normalized)
    normalized = re.sub(r"[#]+", "", normalized)
    normalized = _MULTI_SPACE_RE.sub(" ", normalized).strip()

    return CleanedTextResult(
        original_text=raw_text,
        cleaned_text=cleaned,
        normalized_text=normalized,
        hashtags=hashtags,
        mentions=mentions,
        urls=urls,
        emojis=emojis,
        is_empty=len(normalized) == 0,
    )
