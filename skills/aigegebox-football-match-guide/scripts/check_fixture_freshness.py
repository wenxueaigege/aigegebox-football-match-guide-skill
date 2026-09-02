#!/usr/bin/env python3
"""Block formal poster rendering when fixture research is stale or incomplete."""

from __future__ import annotations

import argparse
import json
from datetime import date, datetime
from pathlib import Path
from typing import Any


REQUIRED_SOURCE_SCOPES = {
    "club": ("俱乐部", "Arsenal", "球队官网"),
    "competition": ("UEFA", "Premier League", "The FA", "EFL", "赛事组织"),
    "amendments": ("改期", "当前复核", "amendment"),
    "broadcast": ("转播", "直播", "版权"),
}


def _parse_day(value: Any) -> date | None:
    try:
        return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def audit_freshness(payload: dict[str, Any], as_of: str | date | None = None) -> dict[str, Any]:
    today = as_of if isinstance(as_of, date) else (_parse_day(as_of) or date.today())
    checked = _parse_day(payload.get("lastCheckedAt"))
    blocking: list[str] = []
    warnings: list[str] = []
    if checked is None:
        blocking.append("缺少 lastCheckedAt")
    elif (today - checked).days > 7:
        blocking.append(f"赛程已超过 7 天未核验（最后核验 {checked.isoformat()}）")

    recent_sources = [
        item for item in payload.get("sources", []) if isinstance(item, dict)
        and (day := _parse_day(item.get("checkedAt"))) is not None
        and 0 <= (today - day).days <= 7
    ]
    source_text = "\n".join(
        " ".join(str(item.get(key) or "") for key in ("organization", "scope", "kind"))
        for item in recent_sources
    )
    missing_scopes = [
        name for name, markers in REQUIRED_SOURCE_SCOPES.items()
        if not any(marker.lower() in source_text.lower() for marker in markers)
    ]
    if missing_scopes:
        blocking.append("本次缺少来源核验：" + "、".join(missing_scopes))

    stale_draws = []
    near_term_stale = []
    for fixture in payload.get("fixtures", []):
        if not isinstance(fixture, dict):
            continue
        stage = str(fixture.get("stage") or "")
        opponent = str(fixture.get("opponent") or "")
        note = str(fixture.get("note") or "")
        if (
            fixture.get("competitionType") == "continental"
            and stage.startswith("Matchday ")
            and (not fixture.get("date") or not opponent or opponent == stage)
            and "待抽签" in note
        ):
            stale_draws.append(stage)
        match_day = _parse_day(fixture.get("date"))
        updated = _parse_day(fixture.get("updatedAt"))
        if match_day and 0 <= (match_day - today).days <= 3 and (updated is None or (today - updated).days > 1):
            near_term_stale.append(str(fixture.get("fixtureId") or stage or opponent))
    if stale_draws:
        blocking.append("仍有已过期的欧冠待抽签占位：" + "、".join(stale_draws))
    if near_term_stale:
        blocking.append("72 小时内比赛未在 24 小时内复核：" + "、".join(near_term_stale))
    return {
        "fresh": not blocking,
        "checkedAt": checked.isoformat() if checked else "",
        "asOfDate": today.isoformat(),
        "blockingIssues": blocking,
        "warnings": warnings,
        "recentSourceCount": len(recent_sources),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="检查正式海报生成前的赛程新鲜度")
    parser.add_argument("input", type=Path)
    parser.add_argument("--as-of", default="")
    parser.add_argument("-o", "--output", type=Path)
    args = parser.parse_args()
    report = audit_freshness(json.loads(args.input.read_text(encoding="utf-8")), args.as_of or None)
    serialized = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(serialized, encoding="utf-8")
    else:
        print(serialized, end="")
    return 0 if report["fresh"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
