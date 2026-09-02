#!/usr/bin/env python3
"""Known China-mainland video schedule sources and conservative evidence helpers.

This module never claims that a match is broadcast merely because a source page
is reachable. It records source availability; fixture-level evidence remains in
the normalized broadcast record and is reviewed by ``refresh_broadcasts.py``.
"""

from __future__ import annotations

import html
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.parse import urlparse
from urllib.error import URLError
from urllib.request import Request, urlopen


SOURCE_REGISTRY = (
    {
        "id": "cctv5-epg",
        "label": "央视体育 CCTV-5 节目单",
        "tier": "official-schedule",
        "url": "https://tv.cctv.com/epg/?channel=cctv5",
    },
    {
        "id": "cctv5-live",
        "label": "央视体育 CCTV-5 直播页",
        "tier": "official-schedule",
        "url": "https://tv.cctv.com/live/cctv5/",
    },
    {
        "id": "migu-football",
        "label": "咪咕视频足球赛事页",
        "tier": "official-rights",
        "url": "https://www.miguvideo.com/p/home/",
    },
)

# Only reviewed source domains may be fetched by the refresher. It never follows
# arbitrary user-supplied or unreviewed dataset URLs.
ALLOWED_SOURCE_HOSTS = {
    "tv.cctv.com",
    "www.miguvideo.com",
    "m.miguvideo.com",
}


class _TextExtractor(HTMLParser):
    """Extract page text for conservative fixture evidence matching."""

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)

    def text(self) -> str:
        return " ".join(self.parts)


def checked_at() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def has_concrete_evidence(item: dict) -> bool:
    """A named video platform plus an auditable source is enough for recheck."""
    source = str(item.get("sourceUrl") or item.get("source") or "").strip()
    evidence = str(item.get("evidence") or item.get("note") or "").strip()
    return bool(str(item.get("platform") or "").strip() and (source or evidence))


def source_checks(network: bool) -> list[dict]:
    """Check registered entry-page availability without scraping or inferring games."""
    results: list[dict] = []
    for source in SOURCE_REGISTRY:
        result = {**source, "checkedAt": checked_at()}
        if not network:
            result.update({"status": "skipped", "reason": "offline"})
            results.append(result)
            continue
        try:
            request = Request(source["url"], headers={"User-Agent": "aigegebox-football-match-guide/1.2"})
            with urlopen(request, timeout=15) as response:
                result.update({"status": "available", "httpStatus": response.status})
        except (URLError, TimeoutError, OSError) as exc:
            result.update({"status": "unavailable", "reason": str(exc)})
        results.append(result)
    return results


def _normalise_text(value: str) -> str:
    return re.sub(r"\s+", "", html.unescape(value or "")).lower()


def _allowed_source_url(url: str) -> bool:
    try:
        host = (urlparse(url).hostname or "").lower()
    except ValueError:
        return False
    return host in ALLOWED_SOURCE_HOSTS


def _date_tokens(value: str) -> set[str]:
    try:
        fixture_date = datetime.strptime(value, "%Y-%m-%d")
    except (TypeError, ValueError):
        return set()
    return {
        fixture_date.strftime("%Y-%m-%d"),
        fixture_date.strftime("%Y/%m/%d"),
        f"{fixture_date.month}月{fixture_date.day}日",
        f"{fixture_date.month}/{fixture_date.day}",
        f"{fixture_date.month:02d}/{fixture_date.day:02d}",
    }


def _fetch_page_text(url: str, cache: dict[str, dict]) -> dict:
    if url in cache:
        return cache[url]
    if not _allowed_source_url(url):
        result = {"status": "skipped", "reason": "unregistered-source-domain"}
        cache[url] = result
        return result
    try:
        request = Request(url, headers={"User-Agent": "aigegebox-football-match-guide/1.2"})
        with urlopen(request, timeout=15) as response:
            raw = response.read(1_500_000).decode("utf-8", errors="ignore")
            extractor = _TextExtractor()
            extractor.feed(raw)
            result = {
                "status": "available",
                "httpStatus": response.status,
                "text": _normalise_text(extractor.text()),
            }
    except (URLError, TimeoutError, OSError) as exc:
        result = {"status": "unavailable", "reason": str(exc)}
    cache[url] = result
    return result


def fixture_evidence_check(
    fixture: dict,
    broadcast: dict,
    network: bool,
    page_cache: dict[str, dict] | None = None,
) -> dict:
    """Check one registered source against an existing fixture record.

    A generic schedule page never promotes a channel by itself: both the opponent
    and a date form must be present for a `matched` result.
    """
    result = {
        "fixtureId": str(fixture.get("fixtureId") or ""),
        "platform": str(broadcast.get("platform") or ""),
        "sourceUrl": str(broadcast.get("sourceUrl") or broadcast.get("source") or ""),
        "checkedAt": checked_at(),
    }
    if not network:
        result.update({"status": "skipped", "reason": "offline"})
        return result
    source_url = result["sourceUrl"]
    if not source_url.startswith(("https://", "http://")):
        result.update({"status": "reference-only", "reason": "no-fetchable-source-url"})
        return result
    page = _fetch_page_text(source_url, page_cache if page_cache is not None else {})
    if page["status"] != "available":
        result.update({"status": page["status"], "reason": page.get("reason", "source-unavailable")})
        return result
    page_text = page["text"]
    opponent = _normalise_text(str(fixture.get("opponent") or ""))
    date_tokens = {_normalise_text(token) for token in _date_tokens(str(fixture.get("date") or ""))}
    opponent_match = bool(opponent) and opponent in page_text
    date_match = any(token in page_text for token in date_tokens)
    result["status"] = "matched" if opponent_match and date_match else "partial" if opponent_match or date_match else "not-found"
    result.update({"opponentMatched": opponent_match, "dateMatched": date_match, "httpStatus": page.get("httpStatus")})
    return result


def classify_tier(item: dict) -> str:
    explicit = str(item.get("sourceTier") or "").strip()
    if explicit:
        return explicit
    source_url = str(item.get("sourceUrl") or item.get("source") or "").lower()
    if "miguvideo.com" in source_url:
        return "official-rights"
    if "cctv.com" in source_url:
        return "official-schedule"
    source_kind = str(item.get("sourceKind") or "").strip()
    if source_kind in {"official-rights", "official-club", "official-broadcaster", "official-schedule"}:
        return source_kind
    return "reference-listing"
