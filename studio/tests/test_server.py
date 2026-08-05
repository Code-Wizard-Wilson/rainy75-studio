from __future__ import annotations

import importlib.util
import unittest
from datetime import date, timedelta
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "server.py"
SPEC = importlib.util.spec_from_file_location("rainy75_studio_server", MODULE_PATH)
assert SPEC and SPEC.loader
server = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(server)


class GitHubHeatmapTests(unittest.TestCase):
    def sample_days(self, count: int = 366) -> list[dict[str, object]]:
        start = date(2025, 8, 5)
        levels = [
            "NONE",
            "FIRST_QUARTILE",
            "SECOND_QUARTILE",
            "THIRD_QUARTILE",
            "FOURTH_QUARTILE",
        ]
        return [
            {
                "date": (start + timedelta(days=index)).isoformat(),
                "count": index % 8,
                "level": levels[index % len(levels)],
            }
            for index in range(count)
        ]

    def test_five_week_grid_is_monday_to_sunday(self) -> None:
        grid = server.github_five_week_grid(self.sample_days())
        self.assertEqual(len(grid), 35)
        for week in range(5):
            monday = date.fromisoformat(str(grid[week * 7]["date"]))
            sunday = date.fromisoformat(str(grid[week * 7 + 6]["date"]))
            self.assertEqual(monday.weekday(), 0)
            self.assertEqual(sunday.weekday(), 6)
            self.assertEqual(sunday - monday, timedelta(days=6))

    def test_heatmap_uses_only_calendar_keys(self) -> None:
        frame = server.github_heatmap_frame(self.sample_days())
        used = set(server.GITHUB_HEATMAP_POSITIONS)
        self.assertEqual(len(frame), 83)
        self.assertEqual(len(used), 35)
        for position, color in enumerate(frame):
            if position not in used:
                self.assertEqual(color, (0, 0, 0))

    def test_year_pages_are_complete_five_week_blocks(self) -> None:
        pages = server.github_year_pages(self.sample_days())
        self.assertGreater(len(pages), 1)
        self.assertTrue(all(len(page) == 35 for page in pages))
        self.assertTrue(
            all(date.fromisoformat(str(page[0]["date"])).weekday() == 0 for page in pages)
        )


    def test_today_reconciliation_lights_a_stale_calendar_cell(self) -> None:
        days = [
            {"date": "2026-08-04", "count": 0, "level": "NONE"},
            {"date": "2026-08-05", "count": 0, "level": "NONE"},
        ]
        result = server.reconcile_github_today(days, "2026-08-05", 2)
        self.assertEqual(result[1]["count"], 2)
        self.assertEqual(result[1]["level"], "FIRST_QUARTILE")
        self.assertEqual(result[0]["level"], "NONE")

    def test_today_reconciliation_preserves_a_stronger_calendar_level(self) -> None:
        days = [
            {"date": "2026-08-05", "count": 5, "level": "THIRD_QUARTILE"},
        ]
        result = server.reconcile_github_today(days, "2026-08-05", 2)
        self.assertEqual(result[0]["count"], 5)
        self.assertEqual(result[0]["level"], "THIRD_QUARTILE")

    def test_count_frame_is_always_83_positions(self) -> None:
        for count in (0, 1, 12, 99, 120):
            self.assertEqual(len(server.github_count_frame(count)), 83)


if __name__ == "__main__":
    unittest.main()
