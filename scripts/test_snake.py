import datetime as dt
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from generate_cards import fetch_profile
from generate_snake import LEVELS, THEMES, WEEKS, calendar_cells, center, route, snake_svg


class SnakeTests(unittest.TestCase):
    def test_calendar_crosses_years_and_omits_future_days(self):
        saturday = dt.date(2026, 12, 26)
        sunday = saturday + dt.timedelta(days=1)
        today = dt.date(2027, 1, 1)
        cells = dict(calendar_cells({saturday: LEVELS[3], sunday: LEVELS[4]}, today))
        self.assertEqual(cells[51, 6], 3)
        self.assertEqual(cells[52, 0], 4)
        self.assertEqual(cells[52, 5], 0)
        self.assertNotIn((52, 6), cells)
        self.assertEqual(len(cells), WEEKS * 7 - 1)

    def test_route_is_a_closed_loop_and_visits_each_active_day_once(self):
        full = {(x, y) for x in range(WEEKS) for y in range(7)}
        for active in (set(), {(52, 0)}, {(0, 6), (0, 5), (17, 3), (52, 1)}, full):
            with self.subTest(days=len(active)):
                path = route(active)
                self.assertEqual(len(path), len(set(path)))
                for (x, y), (a, b) in zip(path, path[1:] + path[:1]):
                    self.assertEqual(abs(x - a) + abs(y - b), 1)
                    cx, cy = center(x, y)
                    self.assertTrue(9 <= cx <= 896 - 9 and 9 <= cy <= 164 - 9)
                for x, y in active:
                    self.assertLess(path.index((x, y)), path.index((x, -1)))

    def test_both_themes_render_real_calendar_levels(self):
        today = dt.date(2026, 12, 29)
        day = {"date": today.isoformat(), "contributionCount": 4, "contributionLevel": LEVELS[3]}
        user = {
            "y2026": {"contributionCalendar": {"weeks": [{"contributionDays": [day]}]}},
            "repositories": {"nodes": [], "totalCount": 0},
            "followers": {"totalCount": 0}, "issues": {"totalCount": 0}, "pullRequests": {"totalCount": 0},
        }
        with patch("generate_cards.utcnow", return_value=dt.datetime(2026, 12, 29, 8)), patch(
            "generate_cards.gql", side_effect=[{"user": {"createdAt": "2026-01-01T00:00:00Z"}}, {"user": user}]
        ):
            data = fetch_profile("example", "unused")
        self.assertEqual(data["days"][today], 4)
        for theme, (_, palette, _) in THEMES.items():
            root = ET.fromstring(snake_svg(data["levels"], today, theme))
            self.assertEqual(len(root.findall(f'{{*}}rect[@fill="{palette[3]}"]')), 1)
            css = root.find("{*}style").text
            self.assertEqual(css.count("@keyframes day"), 1)
            self.assertIn("prefers-reduced-motion", css)


if __name__ == "__main__":
    unittest.main()
