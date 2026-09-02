#!/usr/bin/env python3
"""Minimal regression checks for video-channel selection and refresh behaviour."""

from __future__ import annotations

import sys
import unittest
from datetime import date
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from poster.broadcasts import fixture_broadcast  # noqa: E402
from refresh_broadcasts import refresh  # noqa: E402
from check_fixture_freshness import audit_freshness  # noqa: E402
from render_poster import make_classic_svg  # noqa: E402


class BroadcastPipelineTests(unittest.TestCase):
    def test_keeps_reference_video_but_excludes_interactive_listing(self) -> None:
        payload = {
            "fixtures": [{
            "fixtureId": "fixture-1",
            "date": "2026-08-21",
            "opponent": "考文垂",
                "broadcasts": [
                    {
                        "platform": "咪咕视频",
                        "status": "scheduled",
                        "mediaType": "video",
                        "source": "https://www.miguvideo.com/p/home/",
                        "sourceKind": "user-reference",
                    },
                    {
                        "platform": "CCTV5",
                        "status": "tbd",
                        "mediaType": "video",
                        "source": "用户提供的 WorkBuddy 参考海报",
                        "sourceKind": "official-broadcaster",
                    },
                    {
                        "platform": "CCTV5",
                        "channel": "互动直播",
                        "status": "scheduled",
                        "mediaType": "interactive",
                        "source": "https://m.zhibo8.com",
                    },
                ],
            }],
        }
        result = refresh(payload, network=False, as_of=date(2026, 8, 1))
        broadcasts = result["fixtures"][0]["broadcasts"]
        self.assertEqual(broadcasts[0]["sourceTier"], "official-rights")
        self.assertEqual(broadcasts[1]["status"], "recheck")
        self.assertEqual(broadcasts[1]["sourceTier"], "reference-listing")
        self.assertEqual(fixture_broadcast(result["fixtures"][0]), "咪咕视频 / CCTV5（赛前复核）")
        self.assertEqual(result["broadcastRefresh"]["fixtureChecks"][0]["status"], "skipped")

    def test_blocks_stale_champions_league_draw_placeholders(self) -> None:
        payload = {
            "lastCheckedAt": "2026-09-02",
            "sources": [
                {"organization": "Arsenal", "scope": "俱乐部赛程", "checkedAt": "2026-09-02"},
                {"organization": "UEFA", "scope": "赛事组织方", "checkedAt": "2026-09-02"},
                {"organization": "Premier League", "scope": "当前改期复核", "checkedAt": "2026-09-02"},
                {"organization": "爱奇艺体育", "scope": "欧冠直播版权", "checkedAt": "2026-09-02"},
            ],
            "fixtures": [{
                "fixtureId": "ucl-md1",
                "competitionType": "continental",
                "stage": "Matchday 1",
                "opponent": "Matchday 1",
                "date": None,
                "note": "具体信息待抽签",
            }],
        }
        report = audit_freshness(payload, "2026-09-02")
        self.assertFalse(report["fresh"])
        self.assertTrue(any("待抽签" in issue for issue in report["blockingIssues"]))

    def test_arsenal_current_snapshot_is_fresh_and_has_ucl_opponents(self) -> None:
        payload = json.loads((ROOT / "examples" / "arsenal-2026-27-real-2026-08-09.normalized.json").read_text(encoding="utf-8"))
        report = audit_freshness(payload, "2026-09-02")
        league_phase = [
            fixture for fixture in payload["fixtures"]
            if fixture.get("competition") == "UEFA Champions League"
            and str(fixture.get("stage", "")).startswith("Matchday ")
        ]
        self.assertTrue(report["fresh"], report["blockingIssues"])
        self.assertEqual(len(league_phase), 8)
        self.assertTrue(all(fixture.get("date") and fixture.get("time") and fixture.get("opponent") for fixture in league_phase))
        self.assertEqual(league_phase[0]["date"], "2026-09-10")

    def test_monthly_cards_show_prominent_competition_labels_without_redundant_heading(self) -> None:
        payload = {
            "season": "2026/27",
            "asOfDate": "2026-09-02",
            "lastCheckedAt": "2026-09-02",
            "fixtures": [{
                "fixtureId": "ucl-1", "competition": "UEFA Champions League",
                "competitionType": "continental", "stage": "Matchday 1",
                "date": "2026-09-10", "time": "03:00", "opponent": "那不勒斯",
                "venue": "away", "location": "马拉多纳球场", "status": "confirmed",
                "broadcasts": [], "source": "https://www.uefa.com/", "updatedAt": "2026-09-02",
            }],
        }
        team = {"nameZh": "阿森纳", "nameEn": "Arsenal", "colors": {"primary": "#d71920", "secondary": "#ffffff", "accent": "#f4c542", "text": "#241b19"}}
        svg = make_classic_svg(payload, team)
        self.assertIn(">欧冠</text>", svg)
        self.assertIn('font-size="13px"', svg)
        self.assertNotIn("完整赛季 · 按月查看", svg)


if __name__ == "__main__":
    unittest.main()
