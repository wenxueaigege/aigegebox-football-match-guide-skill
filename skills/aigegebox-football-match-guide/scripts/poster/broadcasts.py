"""Select watchable China-mainland video channels for poster output."""

from __future__ import annotations

from typing import Any


MEDIA_TYPES = {"video", "audio", "text", "interactive", "unknown"}
OFFICIAL_SOURCE_KINDS = {
    "official-rights",
    "official-club",
    "official-broadcaster",
    "official-schedule",
}
NON_VIDEO_TERMS = (
    "互动直播",
    "图文直播",
    "文字直播",
    "比分直播",
    "数据直播",
    "赛况直播",
)
VIDEO_PLATFORM_HINTS = (
    "视频",
    "cctv5",
    "cctv5+",
    "央视体育",
    "电视",
)


def clean(value: Any) -> str:
    return str(value).strip() if value is not None else ""


def infer_media_type(item: dict[str, Any]) -> str:
    explicit = clean(item.get("mediaType")).lower()
    if explicit in MEDIA_TYPES:
        return explicit
    searchable = " ".join(
        clean(item.get(field)) for field in ("platform", "channel", "note")
    ).lower()
    if any(term.lower() in searchable for term in NON_VIDEO_TERMS):
        if "互动" in searchable:
            return "interactive"
        return "text"
    if any(term in searchable for term in VIDEO_PLATFORM_HINTS):
        return "video"
    return "unknown"


def filter_reason(item: Any) -> str | None:
    if not isinstance(item, dict):
        return "invalid"
    if item.get("region", "CN-mainland") != "CN-mainland":
        return "other-region"
    if clean(item.get("status")) in {"tbd", "pending"}:
        return "pending"
    media_type = infer_media_type(item)
    if media_type != "video":
        return media_type
    searchable = " ".join(
        clean(item.get(field)) for field in ("platform", "channel", "note")
    )
    if any(term in searchable for term in NON_VIDEO_TERMS):
        return "non-video-label"
    if not clean(item.get("platform")):
        return "unknown"
    return None


def is_displayable_video(item: Any) -> bool:
    return filter_reason(item) is None


def source_tier(item: dict[str, Any]) -> str:
    explicit = clean(item.get("sourceTier"))
    if explicit:
        return explicit
    return "official" if clean(item.get("sourceKind")) in OFFICIAL_SOURCE_KINDS else "reference"


def is_official_source(item: dict[str, Any]) -> bool:
    return source_tier(item) in {"official", *OFFICIAL_SOURCE_KINDS}


def _dedupe_key(item: dict[str, Any]) -> str:
    return clean(item.get("platform")).casefold()


def display_video_broadcasts(
    fixture: dict[str, Any],
    max_official: int = 1,
    max_reference: int = 1,
) -> list[dict[str, Any]]:
    candidates = [
        item for item in fixture.get("broadcasts", [])
        if is_displayable_video(item)
    ]
    candidates.sort(
        key=lambda item: (
            0 if is_official_source(item) else 1,
            clean(item.get("platform")).casefold(),
        )
    )
    selected: list[dict[str, Any]] = []
    seen: set[str] = set()
    official_count = 0
    reference_count = 0
    for item in candidates:
        key = _dedupe_key(item)
        if not key or key in seen:
            continue
        official = is_official_source(item)
        if official and official_count >= max_official:
            continue
        if not official and reference_count >= max_reference:
            continue
        selected.append(item)
        seen.add(key)
        if official:
            official_count += 1
        else:
            reference_count += 1
    return selected


def format_broadcast(item: dict[str, Any], separator: str = " · ") -> str:
    platform = clean(item.get("platform"))
    channel = clean(item.get("channel"))
    suffix = "（赛前复核）" if clean(item.get("status")) == "recheck" else ""
    if platform and channel:
        return f"{platform}{separator}{channel}{suffix}"
    return f"{platform or channel}{suffix}"


def broadcast_labels(fixture: dict[str, Any], separator: str = " · ") -> list[str]:
    labels: list[str] = []
    for item in display_video_broadcasts(fixture):
        label = format_broadcast(item, separator)
        if label and label not in labels:
            labels.append(label)
    return labels


def fixture_broadcast(fixture: dict[str, Any]) -> str:
    labels = broadcast_labels(fixture)
    return " / ".join(labels) if labels else "视频直播待定"
