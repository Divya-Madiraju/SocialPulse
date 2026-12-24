"""CSV, JSON, and manual batch text import connectors with strict validation."""

import csv
import io
import json
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

from data_engine.connectors.base import BaseConnector, CollectedRecord


def parse_timestamp(value: Any) -> datetime:
    """Parse ISO-8601 or common date strings into timezone-aware UTC datetimes."""
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=UTC)
    if not value:
        return datetime.now(UTC)
    raw = str(value).strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(raw)
        return dt if dt.tzinfo else dt.replace(tzinfo=UTC)
    except ValueError:
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y"):
            try:
                return datetime.strptime(raw, fmt).replace(tzinfo=UTC)
            except ValueError:
                continue
    return datetime.now(UTC)


def _optional_int(value: Any) -> int | None:
    """Convert numeric string to int while preserving missing values as None."""
    if value is None or str(value).strip() == "":
        return None
    try:
        return max(0, int(float(str(value).strip())))
    except (ValueError, TypeError):
        return None


def row_to_record(row: dict[str, Any], source_type: str, is_synthetic: bool = False) -> CollectedRecord | None:
    """Map an arbitrary CSV/JSON row dict onto a normalized CollectedRecord."""
    text = str(row.get("text") or row.get("content") or row.get("body") or row.get("message") or "").strip()
    if not text:
        return None
    synth_raw = row.get("is_synthetic", is_synthetic)
    if isinstance(synth_raw, str):
        synth_flag = synth_raw.strip().lower() in {"true", "1", "yes"}
    else:
        synth_flag = bool(synth_raw) or is_synthetic

    return CollectedRecord(
        text=text,
        source_type=str(row.get("source_type") or source_type).lower(),
        published_at=parse_timestamp(row.get("published_at") or row.get("timestamp") or row.get("date")),
        external_id=str(row["external_id"]) if row.get("external_id") else (str(row["id"]) if row.get("id") else None),
        source_url=str(row["source_url"]) if row.get("source_url") else (str(row["url"]) if row.get("url") else None),
        author_label=str(row["author_label"] or row["author"]) if (row.get("author_label") or row.get("author")) else None,
        title=str(row["title"]) if row.get("title") else None,
        region=str(row["region"]) if row.get("region") else None,
        category=str(row["category"]) if row.get("category") else None,
        is_synthetic=synth_flag,
        engagement={
            "likes": _optional_int(row.get("likes") if "likes" in row else row.get("like_count")),
            "comments": _optional_int(row.get("comments") if "comments" in row else row.get("comment_count")),
            "shares": _optional_int(row.get("shares") if "shares" in row else row.get("share_count")),
            "views": _optional_int(row.get("views") if "views" in row else row.get("view_count")),
        },
        metadata={k: v for k, v in row.items() if k not in {"text", "content", "body", "message"}},
    )


class CsvDatasetConnector(BaseConnector):
    """Ingests normalized records from UTF-8 CSV content."""

    source_type = "csv"

    def __init__(self, raw_csv: str | bytes, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.raw_csv = raw_csv.decode("utf-8-sig", errors="replace") if isinstance(raw_csv, bytes) else raw_csv

    def validate_config(self) -> tuple[bool, str]:
        if not self.raw_csv.strip():
            return False, "CSV payload is empty."
        reader = csv.DictReader(io.StringIO(self.raw_csv))
        fields = {f.strip().lower() for f in (reader.fieldnames or [])}
        if not fields.intersection({"text", "content", "body", "message"}):
            return False, "CSV must include one of: text, content, body, message."
        return True, "Valid CSV schema."

    def fetch(self, *, limit: int = 1000, cursor: str | None = None) -> Iterator[CollectedRecord]:
        reader = csv.DictReader(io.StringIO(self.raw_csv))
        count = 0
        for row in reader:
            normalized_row = {str(k).strip().lower(): v for k, v in row.items() if k is not None}
            record = row_to_record(normalized_row, self.source_type, is_synthetic=self.is_synthetic)
            if record is not None:
                yield record
                count += 1
                if count >= limit:
                    break


class JsonDatasetConnector(BaseConnector):
    """Ingests normalized records from JSON array or `{\"records\": [...]}` payload."""

    source_type = "json"

    def __init__(self, raw_json: str | bytes, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.raw_json = raw_json.decode("utf-8", errors="replace") if isinstance(raw_json, bytes) else raw_json

    def _parse(self) -> list[dict[str, Any]]:
        data = json.loads(self.raw_json)
        if isinstance(data, list):
            return [item for item in data if isinstance(item, dict)]
        if isinstance(data, dict) and isinstance(data.get("records"), list):
            return [item for item in data["records"] if isinstance(item, dict)]
        if isinstance(data, dict) and isinstance(data.get("items"), list):
            return [item for item in data["items"] if isinstance(item, dict)]
        if isinstance(data, dict):
            return [data]
        raise ValueError("JSON payload must be an object or array of objects.")

    def validate_config(self) -> tuple[bool, str]:
        try:
            items = self._parse()
        except Exception as exc:
            return False, f"Invalid JSON payload: {exc}"
        if not items:
            return False, "JSON dataset contains zero records."
        return True, f"Valid JSON dataset ({len(items)} objects)."

    def fetch(self, *, limit: int = 1000, cursor: str | None = None) -> Iterator[CollectedRecord]:
        count = 0
        for item in self._parse():
            normalized = {str(k).strip().lower(): v for k, v in item.items()}
            record = row_to_record(normalized, self.source_type, is_synthetic=self.is_synthetic)
            if record is not None:
                yield record
                count += 1
                if count >= limit:
                    break


class ManualTextConnector(BaseConnector):
    """Ingests manually submitted text lines or entries."""

    source_type = "manual"

    def __init__(self, texts: list[str], *, category: str | None = None, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.texts = texts
        self.category = category

    def validate_config(self) -> tuple[bool, str]:
        non_empty = [t for t in self.texts if t and t.strip()]
        if not non_empty:
            return False, "At least one non-empty text entry is required."
        return True, f"{len(non_empty)} manual text entries ready."

    def fetch(self, *, limit: int = 1000, cursor: str | None = None) -> Iterator[CollectedRecord]:
        for idx, text in enumerate(self.texts[:limit]):
            cleaned = text.strip()
            if not cleaned:
                continue
            yield CollectedRecord(
                text=cleaned,
                source_type=self.source_type,
                external_id=f"manual-{idx + 1}",
                category=self.category,
                is_synthetic=self.is_synthetic,
            )
