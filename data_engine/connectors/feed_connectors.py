"""Authorized public RSS/Atom and news feed connectors."""

import xml.etree.ElementTree as ET
from collections.abc import Iterator
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import urlparse

import httpx

from data_engine.connectors.base import BaseConnector, CollectedRecord


def _safe_http_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def _parse_rss_date(raw: str | None) -> datetime:
    if not raw:
        return datetime.now(UTC)
    try:
        dt = parsedate_to_datetime(raw)
        return dt if dt.tzinfo else dt.replace(tzinfo=UTC)
    except (TypeError, ValueError):
        try:
            iso = raw.strip().replace("Z", "+00:00")
            dt = datetime.fromisoformat(iso)
            return dt if dt.tzinfo else dt.replace(tzinfo=UTC)
        except ValueError:
            return datetime.now(UTC)


def parse_rss_xml(xml_text: str, *, source_type: str = "rss", limit: int = 100) -> list[CollectedRecord]:
    """Parse RSS 2.0 or Atom XML safely using stdlib ElementTree."""
    root = ET.fromstring(xml_text)
    records: list[CollectedRecord] = []

    # RSS 2.0 <item>
    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        desc = (item.findtext("description") or "").strip()
        link = (item.findtext("link") or "").strip() or None
        guid = (item.findtext("guid") or link or "").strip() or None
        pub = _parse_rss_date(item.findtext("pubDate"))
        category = (item.findtext("category") or "").strip() or None
        text = f"{title}. {desc}".strip(". ").strip()
        if not text:
            continue
        records.append(
            CollectedRecord(
                text=text,
                title=title or None,
                source_type=source_type,
                source_url=link,
                external_id=guid,
                category=category,
                published_at=pub,
                metadata={"feed_format": "rss"},
            )
        )
        if len(records) >= limit:
            return records

    # Atom <entry>
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    entries = root.findall(".//atom:entry", ns) or root.findall(".//entry")
    for entry in entries:
        title = (entry.findtext("atom:title", namespaces=ns) or entry.findtext("title") or "").strip()
        summary = (
            entry.findtext("atom:summary", namespaces=ns)
            or entry.findtext("atom:content", namespaces=ns)
            or entry.findtext("summary")
            or ""
        ).strip()
        link_el = entry.find("atom:link", ns)
        if link_el is None:
            link_el = entry.find("link")
        link = link_el.attrib.get("href") if link_el is not None else None
        entry_id = (entry.findtext("atom:id", namespaces=ns) or entry.findtext("id") or link or "").strip() or None
        updated = (
            entry.findtext("atom:published", namespaces=ns)
            or entry.findtext("atom:updated", namespaces=ns)
            or entry.findtext("updated")
        )
        text = f"{title}. {summary}".strip(". ").strip()
        if not text:
            continue
        records.append(
            CollectedRecord(
                text=text,
                title=title or None,
                source_type=source_type,
                source_url=link,
                external_id=entry_id,
                published_at=_parse_rss_date(updated),
                metadata={"feed_format": "atom"},
            )
        )
        if len(records) >= limit:
            break
    return records


class RssFeedConnector(BaseConnector):
    """Fetches public RSS or Atom feeds using authorized HTTP GET."""

    source_type = "rss"

    def __init__(self, feed_url: str, *, xml_payload: str | None = None, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.feed_url = feed_url
        self.xml_payload = xml_payload

    def validate_config(self) -> tuple[bool, str]:
        if self.xml_payload is not None:
            return True, "Inline RSS XML payload provided."
        if not _safe_http_url(self.feed_url):
            return False, "Feed URL must use http or https scheme."
        return True, "RSS feed URL is valid."

    def fetch(self, *, limit: int = 100, cursor: str | None = None) -> Iterator[CollectedRecord]:
        xml_text = self.xml_payload
        if xml_text is None:
            with httpx.Client(timeout=self.timeout_seconds, follow_redirects=True) as client:
                resp = client.get(self.feed_url, headers={"User-Agent": "SocialPulse/0.1 RSS Reader"})
                resp.raise_for_status()
                xml_text = resp.text
        yield from parse_rss_xml(xml_text, source_type=self.source_type, limit=limit)


class NewsFeedConnector(RssFeedConnector):
    """Public news feed connector extending RSS/Atom parsing."""

    source_type = "news"
