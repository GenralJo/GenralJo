import datetime as dt
import json
import unittest
import xml.etree.ElementTree as ET

from scripts.update_leetcode_streak import decode_calendar, longest_streak, current_streak, render


class StreakTests(unittest.TestCase):
    def test_consecutive_days_across_year_and_gap(self):
        days = {dt.date(2025, 12, 30): 2, dt.date(2025, 12, 31): 1,
                dt.date(2026, 1, 1): 1, dt.date(2026, 1, 3): 1,
                dt.date(2026, 1, 4): 0}
        self.assertEqual(longest_streak(days), 3)

    def test_current_streak_today_yesterday_and_gap(self):
        today = dt.date(2027, 1, 1)
        days = {dt.date(2026, 12, 30): 1, dt.date(2026, 12, 31): 2}
        self.assertEqual(current_streak(days, today), 2)
        days[today] = 1
        self.assertEqual(current_streak(days, today), 3)
        self.assertEqual(current_streak(days, dt.date(2027, 1, 3)), 0)

    def test_utc_calendar(self):
        self.assertEqual(decode_calendar(json.dumps({"0": 2, "86400": 1})),
                         {dt.date(1970, 1, 1): 2, dt.date(1970, 1, 2): 1})

    def test_invalid_counts_rejected(self):
        with self.assertRaises(ValueError):
            decode_calendar('{"0": -1}')

    def test_svg_is_valid(self):
        counts = {"All": 6, "Easy": 3, "Medium": 3, "Hard": 0}
        svg = render(counts, 2, {dt.date(2026, 1, 1): 1}, dt.date(2026, 1, 2))
        root = ET.fromstring(svg)
        self.assertEqual(root.attrib["viewBox"], "0 0 495 316")
        self.assertIn("2026-01-01: 1 submissions", svg)


if __name__ == "__main__":
    unittest.main()
