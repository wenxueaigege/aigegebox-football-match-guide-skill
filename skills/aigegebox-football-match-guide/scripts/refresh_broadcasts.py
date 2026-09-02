#!/usr/bin/env python3
"""Prepare a local broadcast-refresh candidate without overwriting public data."""

from __future__ import annotations

import argparse
import copy
import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path

from broadcast_source_registry import (
    classify_tier,
    fixture_evidence_check,
    has_concrete_evidence,
    source_checks,
)
from poster.broadcasts import infer_media_type


def now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _is_future_or_today(fixture: dict, as_of: date) -> bool:
    try:
        return date.fromisoformat(str(fixture.get("date") or "")) >= as_of
    except ValueError:
        return False


def refresh(payload: dict, network: bool, as_of: date | None = None) -> dict:
    candidate = copy.deepcopy(payload)
    changed: list[dict] = []
    fixture_checks: list[dict] = []
    page_cache: dict[str, dict] = {}
    query_date = as_of or date.today()
    for fixture in candidate.get("fixtures", []):
        if not isinstance(fixture, dict):
            continue
        for broadcast in fixture.get("broadcasts", []):
            if not isinstance(broadcast, dict):
                continue
            broadcast["mediaType"] = infer_media_type(broadcast)
            broadcast["sourceTier"] = classify_tier(broadcast)
            source_text = str(broadcast.get("source") or "")
            if "用户提供" in source_text or "WorkBuddy" in source_text:
                broadcast["sourceTier"] = "reference-listing"
            status = str(broadcast.get("status") or "tbd")
            if (
                status in {"tbd", "pending"}
                and broadcast["mediaType"] == "video"
                and has_concrete_evidence(broadcast)
            ):
                broadcast["status"] = "recheck"
                broadcast["checkedAt"] = now()
                note = str(broadcast.get("note") or "").strip()
                suffix = "有视频渠道参考，赛前需复核具体节目排期。"
                broadcast["note"] = f"{note} {suffix}".strip()
                changed.append({
                    "fixtureId": str(fixture.get("fixtureId") or ""),
                    "platform": str(broadcast.get("platform") or ""),
                    "change": "tbd -> recheck",
                })
            if broadcast["mediaType"] == "video" and _is_future_or_today(fixture, query_date):
                fixture_checks.append(fixture_evidence_check(fixture, broadcast, network, page_cache))
    candidate["broadcastRefresh"] = {
        "checkedAt": now(),
        "mode": "network" if network else "offline-candidate",
        "asOf": query_date.isoformat(),
        "sourceChecks": source_checks(network),
        "fixtureChecks": fixture_checks,
        "changedRecords": changed,
        "note": "本文件是本地候选快照；来源逐场匹配只核验登记域名，不会自动覆盖公共资料库。",
    }
    candidate["lastCheckedAt"] = candidate["broadcastRefresh"]["checkedAt"]
    return candidate


def main() -> int:
    parser = argparse.ArgumentParser(description="刷新并生成本地直播渠道候选快照")
    parser.add_argument("input", type=Path)
    parser.add_argument("-o", "--output", type=Path, required=True)
    parser.add_argument("--offline", action="store_true", help="不访问来源页，只整理已有证据")
    parser.add_argument("--as-of", help="仅检查该日期及之后的比赛，格式 YYYY-MM-DD")
    args = parser.parse_args()
    try:
        payload = json.loads(args.input.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("顶层 JSON 必须是对象。")
        as_of = date.fromisoformat(args.as_of) if args.as_of else None
        result = refresh(payload, network=not args.offline, as_of=as_of)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"刷新失败：{exc}", file=sys.stderr)
        return 1
    print(f"已生成本地直播候选快照：{args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
