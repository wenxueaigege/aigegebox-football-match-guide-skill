"""Generic classic-poster panel layout."""

from __future__ import annotations

import re
from collections import defaultdict
from datetime import date
from typing import Any, Callable

from .registry import CompetitionSpec, fixtures_for_spec, pending_fixture


PanelRenderer = Callable[[list[str], int, int, int, str, list[dict[str, Any]], dict[str, str]], int]


DATE_LABEL_PATTERN = re.compile(r"(?P<year>20\d{2})年(?P<month>\d{1,2})月(?P<day>\d{1,2})")
MONTH_DAY_PATTERN = re.compile(r"(?P<month>\d{1,2})月(?P<day>\d{1,2})")


def season_year_for_month(season: str, month: int) -> int | None:
    match = re.search(r"(?P<start>20\d{2})\D+(?P<end>\d{2,4})", str(season or ""))
    if not match:
        return None
    start = int(match.group("start"))
    raw_end = int(match.group("end"))
    end = raw_end if raw_end >= 2000 else (start // 100) * 100 + raw_end
    return start if month >= 7 else end


def date_label_parts(fixture: dict[str, Any], season: str = "") -> tuple[int, int, int] | None:
    label = str(fixture.get("dateLabel") or "")
    match = DATE_LABEL_PATTERN.search(label)
    if match:
        return int(match.group("year")), int(match.group("month")), int(match.group("day"))
    match = MONTH_DAY_PATTERN.search(label)
    if match:
        month = int(match.group("month"))
        year = season_year_for_month(season, month)
        if year is not None:
            return year, month, int(match.group("day"))
    return None


def fixture_month_key(fixture: dict[str, Any], season: str = "") -> str:
    """Resolve YYYY-MM from an exact date or the first day of a Chinese date window."""
    value = fixture.get("date")
    if isinstance(value, str):
        try:
            parsed = date.fromisoformat(value[:10])
            return f"{parsed.year:04d}-{parsed.month:02d}"
        except ValueError:
            pass
    parts = date_label_parts(fixture, season)
    if parts:
        year, month, _ = parts
        return f"{year:04d}-{month:02d}"
    return "待定"


def fixture_chronology_key(fixture: dict[str, Any], index: int = 0, season: str = "") -> tuple[str, str, int]:
    """Sort exact dates and date windows together using their earliest possible day."""
    value = fixture.get("date")
    if isinstance(value, str):
        try:
            parsed = date.fromisoformat(value[:10])
            return parsed.isoformat(), str(fixture.get("time") or "99:99"), index
        except ValueError:
            pass
    parts = date_label_parts(fixture, season)
    if parts:
        earliest = date(*parts)
        return earliest.isoformat(), "99:99", index
    return "9999-99-99", "99:99", index


def group_fixtures_by_month(fixtures: list[dict[str, Any]], season: str = "") -> list[tuple[str, list[dict[str, Any]]]]:
    """Group all competition types into one chronological monthly timeline."""
    months: dict[str, list[tuple[int, dict[str, Any]]]] = defaultdict(list)
    for index, fixture in enumerate(fixtures):
        if not isinstance(fixture, dict) or fixture.get("status") == "cancelled":
            continue
        months[fixture_month_key(fixture, season)].append((index, fixture))
    result = []
    for month, indexed in months.items():
        ordered = [
            fixture
            for index, fixture in sorted(
                indexed,
                key=lambda pair: fixture_chronology_key(pair[1], pair[0], season),
            )
        ]
        result.append((month, ordered))
    return sorted(result, key=lambda item: (item[0] == "待定", item[0]))


def render_competition_grid(
    parts: list[str],
    y: int,
    specs: list[CompetitionSpec],
    fixtures: list[dict[str, Any]],
    palette: dict[str, str],
    render_panel: PanelRenderer,
) -> int:
    """Render every configured competition without special-casing a team.

    Long competitions such as continental tournaments split their rows into
    two panels. Short competitions occupy one panel and are paired with the
    next short competition.
    """
    panels: list[tuple[str, list[dict[str, Any]]]] = []
    for spec in specs:
        rows = fixtures_for_spec(fixtures, spec)
        if not rows and spec.show_pending:
            rows = [pending_fixture(spec)]
        if not rows:
            continue
        if spec.layout == "split-rows" and len(rows) > 1:
            split = (len(rows) + 1) // 2
            panels.append((spec.name, rows[:split]))
            panels.append((spec.name, rows[split:]))
        else:
            panels.append((spec.name, rows))

    for index in range(0, len(panels), 2):
        left_name, left_rows = panels[index]
        right = panels[index + 1] if index + 1 < len(panels) else None
        left_bottom = render_panel(parts, 32, y, 500, left_name, left_rows, palette)
        right_bottom = y
        if right:
            right_bottom = render_panel(parts, 548, y, 500, right[0], right[1], palette)
        y = max(left_bottom, right_bottom) + 8
    return y
