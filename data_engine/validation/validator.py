"""Record validation, content hashing, duplicate detection, and completeness scoring."""

import hashlib
import re
from dataclasses import dataclass, field

from data_engine.connectors.base import CollectedRecord

_WHITESPACE_RE = re.compile(r"\s+")
_ALNUM_RE = re.compile(r"[a-zA-Z0-9\u00C0-\u024F\u0400-\u04FF\u0900-\u097F]+")


def compute_content_hash(text: str) -> str:
    """Compute a normalized SHA-256 hash for deterministic duplicate detection."""
    normalized = _WHITESPACE_RE.sub(" ", text.strip().lower())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


@dataclass(slots=True)
class ValidationOutcome:
    valid_records: list[CollectedRecord] = field(default_factory=list)
    duplicate_records: list[tuple[CollectedRecord, str]] = field(default_factory=list)
    rejected_records: list[tuple[CollectedRecord, str]] = field(default_factory=list)
    hashes_by_index: list[str] = field(default_factory=list)

    @property
    def summary(self) -> dict[str, int]:
        return {
            "received": len(self.valid_records) + len(self.duplicate_records) + len(self.rejected_records),
            "accepted": len(self.valid_records),
            "duplicates": len(self.duplicate_records),
            "rejected": len(self.rejected_records),
        }


class RecordValidator:
    """Validates collected records for length, readability, safety, and duplicates."""

    def __init__(
        self,
        *,
        min_length: int = 3,
        max_length: int = 20000,
        existing_hashes: set[str] | None = None,
    ) -> None:
        self.min_length = min_length
        self.max_length = max_length
        self.seen_hashes: set[str] = set(existing_hashes or set())

    def validate_one(self, record: CollectedRecord) -> tuple[bool, str | None, str]:
        text = (record.text or "").strip()
        if not text:
            return False, "empty_text", ""
        if len(text) < self.min_length:
            return False, "too_short", ""
        if len(text) > self.max_length:
            return False, "exceeds_max_length", ""
        if not _ALNUM_RE.search(text):
            return False, "no_readable_tokens", ""

        digest = compute_content_hash(text)
        if digest in self.seen_hashes:
            return False, "duplicate_content", digest
        self.seen_hashes.add(digest)
        return True, None, digest

    def validate_batch(self, records: list[CollectedRecord]) -> ValidationOutcome:
        outcome = ValidationOutcome()
        for record in records:
            ok, reason, digest = self.validate_one(record)
            if ok:
                outcome.valid_records.append(record)
                outcome.hashes_by_index.append(digest)
            elif reason == "duplicate_content":
                outcome.duplicate_records.append((record, digest))
            else:
                outcome.rejected_records.append((record, reason or "invalid"))
        return outcome


def score_record_quality(
    cleaned_text: str,
    *,
    has_source_url: bool = False,
    has_category: bool = False,
    is_spam_candidate: bool = False,
) -> float:
    """Compute a 0.0-1.0 data quality score for an ingested text record."""
    if not cleaned_text:
        return 0.0
    score = 0.5
    length = len(cleaned_text)
    if length >= 20:
        score += 0.2
    if length >= 60:
        score += 0.1
    if has_source_url:
        score += 0.1
    if has_category:
        score += 0.1
    if is_spam_candidate:
        score -= 0.35
    return round(max(0.0, min(1.0, score)), 3)
