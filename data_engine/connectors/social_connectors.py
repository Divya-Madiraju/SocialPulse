"""Authorized public API connectors for Reddit and YouTube (with sandbox notice)."""

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import httpx

from data_engine.connectors.base import BaseConnector, CollectedRecord


class RedditPublicConnector(BaseConnector):
    """Authorized Reddit API connector respecting OAuth credentials and rate limits.

    Does not scrape restricted or private endpoints. When credentials are absent,
    validation reports that authorized credentials are required.
    """

    source_type = "reddit"

    def __init__(
        self,
        *,
        subreddit: str,
        client_id: str | None = None,
        client_secret: str | None = None,
        user_agent: str = "SocialPulse/0.1 (public analytics research)",
        sort: str = "new",
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.subreddit = subreddit.lstrip("r/").strip()
        self.client_id = client_id
        self.client_secret = client_secret
        self.user_agent = user_agent
        self.sort = sort if sort in {"new", "hot", "top"} else "new"

    def validate_config(self) -> tuple[bool, str]:
        if not self.subreddit:
            return False, "Subreddit name is required."
        if not self.client_id or not self.client_secret:
            return (
                False,
                "Authorized Reddit OAuth credentials (client_id and client_secret) are not configured. "
                "Use CSV/JSON import or clearly labeled synthetic sandbox datasets instead.",
            )
        return True, f"Reddit connector ready for r/{self.subreddit}."

    def _obtain_token(self, client: httpx.Client) -> str:
        resp = client.post(
            "https://www.reddit.com/api/v1/access_token",
            auth=(self.client_id or "", self.client_secret or ""),
            data={"grant_type": "client_credentials"},
            headers={"User-Agent": self.user_agent},
        )
        resp.raise_for_status()
        return str(resp.json()["access_token"])

    def fetch(self, *, limit: int = 100, cursor: str | None = None) -> Iterator[CollectedRecord]:
        ok, msg = self.validate_config()
        if not ok:
            raise RuntimeError(msg)
        with httpx.Client(timeout=self.timeout_seconds) as client:
            token = self._obtain_token(client)
            params: dict[str, Any] = {"limit": min(limit, 100)}
            if cursor:
                params["after"] = cursor
            resp = client.get(
                f"https://oauth.reddit.com/r/{self.subreddit}/{self.sort}",
                params=params,
                headers={"Authorization": f"Bearer {token}", "User-Agent": self.user_agent},
            )
            resp.raise_for_status()
            children = resp.json().get("data", {}).get("children", [])
            for child in children:
                post = child.get("data", {})
                title = str(post.get("title") or "").strip()
                body = str(post.get("selftext") or "").strip()
                text = f"{title}. {body}".strip(". ").strip()
                if not text:
                    continue
                created_utc = post.get("created_utc")
                published_at = (
                    datetime.fromtimestamp(float(created_utc), tz=UTC)
                    if created_utc
                    else datetime.now(UTC)
                )
                yield CollectedRecord(
                    text=text,
                    title=title or None,
                    source_type=self.source_type,
                    external_id=str(post.get("id")) if post.get("id") else None,
                    source_url=f"https://www.reddit.com{post.get('permalink', '')}" if post.get("permalink") else None,
                    author_label=None,  # privacy-by-design: omit individual usernames
                    category=self.subreddit,
                    published_at=published_at,
                    engagement={
                        "likes": post.get("ups"),
                        "comments": post.get("num_comments"),
                        "shares": None,
                        "views": None,
                    },
                    metadata={"subreddit": self.subreddit, "is_self": post.get("is_self", False)},
                )


class YouTubePublicConnector(BaseConnector):
    """Authorized YouTube Data API v3 connector for public video comments."""

    source_type = "youtube"

    def __init__(
        self,
        *,
        video_id: str,
        api_key: str | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.video_id = video_id.strip()
        self.api_key = api_key

    def validate_config(self) -> tuple[bool, str]:
        if not self.video_id:
            return False, "YouTube video_id is required."
        if not self.api_key:
            return (
                False,
                "Authorized YouTube Data API key is not configured. "
                "Use CSV/JSON import or clearly labeled synthetic sandbox datasets instead.",
            )
        return True, f"YouTube connector ready for video {self.video_id}."

    def fetch(self, *, limit: int = 100, cursor: str | None = None) -> Iterator[CollectedRecord]:
        ok, msg = self.validate_config()
        if not ok:
            raise RuntimeError(msg)
        with httpx.Client(timeout=self.timeout_seconds) as client:
            params: dict[str, Any] = {
                "part": "snippet",
                "videoId": self.video_id,
                "maxResults": min(limit, 100),
                "textFormat": "plainText",
                "key": self.api_key,
            }
            if cursor:
                params["pageToken"] = cursor
            resp = client.get("https://www.googleapis.com/youtube/v3/commentThreads", params=params)
            resp.raise_for_status()
            for item in resp.json().get("items", []):
                snippet = item.get("snippet", {}).get("topLevelComment", {}).get("snippet", {})
                text = str(snippet.get("textDisplay") or "").strip()
                if not text:
                    continue
                pub_raw = snippet.get("publishedAt")
                published = (
                    datetime.fromisoformat(pub_raw.replace("Z", "+00:00"))
                    if pub_raw
                    else datetime.now(UTC)
                )
                yield CollectedRecord(
                    text=text,
                    source_type=self.source_type,
                    external_id=str(item.get("id")) if item.get("id") else None,
                    source_url=f"https://www.youtube.com/watch?v={self.video_id}",
                    author_label=None,  # privacy-by-design
                    published_at=published,
                    engagement={
                        "likes": snippet.get("likeCount"),
                        "comments": item.get("snippet", {}).get("totalReplyCount"),
                        "shares": None,
                        "views": None,
                    },
                    metadata={"video_id": self.video_id},
                )
