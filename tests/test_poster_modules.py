import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL_ROOT = ROOT / "skills" / "aigegebox-football-match-guide"
sys.path.insert(0, str(SKILL_ROOT / "scripts"))

from poster.classic_layout import group_fixtures_by_month, render_competition_grid  # noqa: E402
from poster.registry import build_registry, short_label_for, specs_for_section  # noqa: E402
from render_poster import footer_site_text, make_classic_svg, team_profile  # noqa: E402


class PosterModuleTests(unittest.TestCase):
    def setUp(self):
        self.profile = json.loads((SKILL_ROOT / "teams" / "real-madrid.json").read_text(encoding="utf-8"))
        self.arsenal_payload = json.loads(
            (SKILL_ROOT / "examples" / "arsenal-2026-27-real-2026-08-09.json").read_text(encoding="utf-8")
        )
        self.arsenal_profile = team_profile(
            self.arsenal_payload,
            SKILL_ROOT / "teams" / "arsenal.json",
        )

    def test_expected_competitions_never_leak_into_cup_section(self):
        fixtures = [
            {"competition": "La Liga", "competitionType": "domestic-league"},
            {"competition": "Copa del Rey", "competitionType": "domestic-cup"},
        ]
        registry = build_registry(fixtures, {**self.profile, "competitionSpecs": []})
        cup_names = {spec.name for spec in specs_for_section(registry, "cup")}
        league_names = {spec.name for spec in specs_for_section(registry, "league")}
        self.assertNotIn("La Liga", cup_names)
        self.assertIn("La Liga", league_names)
        self.assertIn("Copa del Rey", cup_names)

    def test_configured_pending_competitions_are_kept(self):
        registry = build_registry([], self.profile)
        cup_names = [spec.name for spec in specs_for_section(registry, "cup")]
        self.assertEqual(cup_names, ["Copa del Rey", "Supercopa de España", "UEFA Champions League"])

    def test_long_competition_renders_every_row(self):
        fixtures = [
            {"competition": "UEFA Champions League", "competitionType": "continental", "stage": f"第{i}轮"}
            for i in range(1, 9)
        ]
        registry = build_registry(fixtures, self.profile)
        rendered = []

        def fake_panel(parts, x, y, width, name, rows, palette):
            rendered.append((name, len(rows)))
            return y + len(rows)

        render_competition_grid([], 0, specs_for_section(registry, "cup"), fixtures, {}, fake_panel)
        self.assertEqual(sum(count for name, count in rendered if name == "UEFA Champions League"), 8)
        self.assertEqual(len([name for name, count in rendered if name == "UEFA Champions League"]), 2)

    def test_custom_footer_url_is_shortened_without_query(self):
        self.assertEqual(footer_site_text("https://example.com/guide?from=test"), "example.com/guide")

    def test_monthly_groups_keep_every_arsenal_fixture(self):
        groups = group_fixtures_by_month(self.arsenal_payload["fixtures"])
        self.assertEqual(sum(len(items) for _, items in groups), 72)
        self.assertNotIn("待定", {month for month, _ in groups})
        september = dict(groups)["2026-09"]
        self.assertEqual(september[0]["date"], "2026-09-06")
        self.assertTrue(any(item.get("competition") == "EFL Cup" for item in september))
        self.assertTrue(any(item.get("competition") == "UEFA Champions League" for item in september))

    def test_date_windows_use_their_first_possible_day_for_sorting(self):
        fixtures = [
            {"competition": "League", "date": "2027-01-20", "time": "20:00"},
            {"competition": "Cup", "dateLabel": "2027年1月8-11日", "status": "tbd"},
            {"competition": "Europe", "dateLabel": "2027年1月19/20日", "status": "tbd"},
        ]
        january = dict(group_fixtures_by_month(fixtures))["2027-01"]
        self.assertEqual([item["competition"] for item in january], ["Cup", "Europe", "League"])

    def test_month_only_windows_infer_year_from_season(self):
        fixtures = [
            {"competition": "Cup", "dateLabel": "9月5-6日", "status": "tbd"},
            {"competition": "Cup", "dateLabel": "1月8-10日", "status": "tbd"},
        ]
        groups = dict(group_fixtures_by_month(fixtures, "2026/27"))
        self.assertIn("2026-09", groups)
        self.assertIn("2027-01", groups)

    def test_monthly_layout_is_default_body_without_competition_sections(self):
        svg = make_classic_svg(
            self.arsenal_payload,
            self.arsenal_profile,
            "http://www.wenxueaigege.com",
        )
        self.assertNotIn("完整赛季 · 按月查看", svg)
        self.assertIn("2026年9月", svg)
        self.assertIn(">欧冠</text>", svg)
        self.assertIn("对手待定 · 视频直播待定", svg)
        self.assertNotIn("杯赛 · 欧冠", svg)
        self.assertNotIn("直播渠道汇总", svg)

    def test_competition_layout_remains_available(self):
        svg = make_classic_svg(
            self.arsenal_payload,
            self.arsenal_profile,
            "http://www.wenxueaigege.com",
            layout="competition",
        )
        self.assertIn("杯赛 · 欧冠", svg)
        self.assertIn("直播渠道汇总", svg)

    def test_unknown_competition_keeps_normalized_name(self):
        self.assertEqual(short_label_for("Example Invitational", "friendly"), "Example Invitational")


if __name__ == "__main__":
    unittest.main()
