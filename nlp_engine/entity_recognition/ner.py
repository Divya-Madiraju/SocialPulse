"""Context-aware Named Entity Recognition (ORG, BRAND, PERSON, LOC, PRODUCT, EVENT, INSTITUTION).

Privacy guardrail: does not infer sensitive personal characteristics from public text.
"""

import re
from dataclasses import dataclass

_LOCATIONS = frozenset(
    {
        "North America", "Europe", "Asia Pacific", "Asia", "Global", "United States", "USA",
        "UK", "London", "Paris", "Berlin", "Tokyo", "India", "Canada", "Germany", "France",
        "California", "New York", "Singapore", "Sydney", "Toronto", "Dublin",
    }
)
_INSTITUTIONS = frozenset(
    {
        "Regulators", "European Commission", "SEC", "FTC", "FDA", "WHO", "United Nations",
        "Parliament", "Congress", "Central Bank", "Federal Reserve", "University", "NIST", "ISO",
    }
)
_EVENTS = frozenset(
    {
        "Black Friday", "Cyber Monday", "WinterPulse26", "Q1", "Q2", "Q3", "Q4", "CES", "WWDC",
        "Summit", "Keynote", "Conference", "Workshop",
    }
)
_KNOWN_BRANDS = frozenset(
    {
        "NovaCloud", "PulsePro", "EcoBrew", "SkyMetric", "AeroPhone", "SocialPulse",
        "OpenAI", "Google", "Microsoft", "Apple", "Amazon", "Meta",
    }
)
_PRODUCT_SUFFIX_RE = re.compile(r"\b([A-Z][A-Za-z0-9]+(?:\s+(?:Pro|Max|X|Ultra|Cloud|API|App|SDK|v\d+)))\b")
_ORG_SUFFIX_RE = re.compile(r"\b([A-Z][A-Za-z0-9&]+(?:\s+(?:Inc|Corp|Corporation|Labs|Systems|Analytics|Technologies|Group|Ltd)\.?))\b")
_CAP_PHRASE_RE = re.compile(r"\b([A-Z][a-zA-Z0-9]+(?:\s+[A-Z][a-zA-Z0-9]+)?)\b")

_STOP_CAPS = frozenset(
    {
        "The", "This", "That", "After", "Before", "Still", "Very", "Great", "Loved", "Tried",
        "Comparing", "Enterprise", "Documentation", "Frustrated", "Disappointed", "Excited",
        "Worried", "Regulators", "New", "Our", "Your", "Please", "Amazing", "Best", "Worst",
        "Zero", "Good", "Bad", "Slow", "Fast", "Awesome", "Open", "Made", "Did", "Not", "Really",
        "Genuine", "Today", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday",
        "Sunday", "Version", "Users", "Survey", "Release", "Public", "Average", "Scheduled",
        "Meeting", "Packaging", "Buy", "Now", "Click", "Here",
    }
)


@dataclass(slots=True)
class ExtractedEntity:
    text: str
    entity_type: str  # ORG, BRAND, PERSON, LOC, PRODUCT, EVENT, INSTITUTION
    confidence: float


def extract_entities(text: str, *, custom_brands: list[str] | None = None) -> list[ExtractedEntity]:
    """Extract public domain entities with conservative confidence scoring."""
    if not text or not text.strip():
        return []
    brand_set = {b.lower(): b for b in _KNOWN_BRANDS}
    for cb in custom_brands or []:
        if cb.strip():
            brand_set[cb.strip().lower()] = cb.strip()

    found: dict[tuple[str, str], ExtractedEntity] = {}

    def _add(ent_text: str, ent_type: str, confidence: float) -> None:
        key = (ent_text.lower(), ent_type)
        if key not in found or found[key].confidence < confidence:
            found[key] = ExtractedEntity(text=ent_text, entity_type=ent_type, confidence=confidence)

    # 1. Explicit institutions
    for inst in _INSTITUTIONS:
        if re.search(rf"\b{re.escape(inst)}\b", text):
            _add(inst, "INSTITUTION", 0.85)

    # 2. Explicit locations
    for loc in _LOCATIONS:
        if re.search(rf"\b{re.escape(loc)}\b", text):
            _add(loc, "LOC", 0.88)

    # 3. Explicit events
    for ev in _EVENTS:
        if re.search(rf"\b{re.escape(ev)}\b", text, re.IGNORECASE if ev.startswith("Q") is False else 0):
            _add(ev, "EVENT", 0.8)

    # 4. Organizations with corporate suffixes
    for match in _ORG_SUFFIX_RE.findall(text):
        _add(match.strip(), "ORG", 0.84)

    # 5. Product patterns (e.g., AeroPhone X, SkyMetric API)
    for match in _PRODUCT_SUFFIX_RE.findall(text):
        _add(match.strip(), "PRODUCT", 0.78)

    # 6. Known or custom brands
    for _, canonical in brand_set.items():
        if re.search(rf"\b{re.escape(canonical)}\b", text, re.IGNORECASE):
            _add(canonical, "BRAND", 0.9)

    # 7. Remaining CamelCase brand-like tokens
    for match in _CAP_PHRASE_RE.findall(text):
        clean = match.strip()
        if clean in _STOP_CAPS or len(clean) < 3:
            continue
        if clean.lower() in brand_set:
            continue
        if any(clean.lower() == existing[0] for existing in found):
            continue
        if re.search(r"[a-z][A-Z]", clean):
            _add(clean, "BRAND", 0.7)

    return sorted(found.values(), key=lambda e: (-e.confidence, e.text))
