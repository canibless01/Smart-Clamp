import unittest
from datetime import datetime,timezone
from app.history_summary import calendar_windows
class CalendarWindows(unittest.TestCase):
 def test_lagos_midnight_and_year_rollover(self):
  days,months=calendar_windows(datetime(2026,1,1,0,30,tzinfo=timezone.utc))
  self.assertEqual(days[0][0].isoformat(),'2025-12-31T00:00:00+01:00')
  self.assertEqual(days[0][1].isoformat(),'2026-01-01T00:00:00+01:00')
  self.assertEqual(months[0][0].isoformat(),'2025-12-01T00:00:00+01:00')
  self.assertEqual(months[0][1].isoformat(),'2026-01-01T00:00:00+01:00')
  self.assertEqual(len(days),7);self.assertEqual(len(months),6)
 def test_utc_new_year_before_lagos_midnight(self):
  days,months=calendar_windows(datetime(2025,12,31,22,30,tzinfo=timezone.utc))
  self.assertEqual(months[0][0].isoformat(),'2025-11-01T00:00:00+01:00')
  self.assertEqual(days[0][1].day,31)
