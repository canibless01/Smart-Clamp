"""Exercise the actual scheduled aggregate SQL on local SQLite fixtures.

PostgreSQL integration remains separately covered by test_report_schedule when QA services exist.
"""
import json
import sqlite3
import unittest
from datetime import datetime, timezone, timedelta
from unittest.mock import patch
from flask import Flask
from app.report_schedule import issue_summary


class BoolOr:
    def __init__(self): self.value = False
    def step(self, value): self.value = self.value or bool(value)
    def finalize(self): return self.value


class ScheduledReportQuery(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.row_factory = sqlite3.Row
        self.db.create_aggregate('bool_or', 1, BoolOr)
        self.db.executescript('''CREATE TABLE readings(id text, device_id text, occurred_at_ms integer, quality text, clock_quality text, voltage_mv integer, real_power_mw integer);
          CREATE TABLE usage_postings(reading_id text, interval_start_ms integer, consumed_mwh integer, accounting_quality text);''')
        self.start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.base = int(self.start.timestamp() * 1000)
        self.end = self.start + timedelta(days=1)

    def add(self, rid, begin, end, energy, clock='trusted'):
        self.db.execute('INSERT INTO readings VALUES(?,?,?,?,?,?,?)', (rid, 'device', self.base+end, 'valid', clock, 230000, None))
        self.db.execute('INSERT INTO usage_postings VALUES(?,?,?,?)', (rid, self.base+begin, energy, 'measured'))

    def issue(self):
        captured = {}
        class Key:
            def sign(self, *args): return b'signature'
        def one(_c, sql, **params):
            if 'FROM occupancies' in sql: return None
            return dict(self.db.execute(sql, params).fetchone())
        def canonical(value):
            captured.update(value)
            return json.dumps(value, sort_keys=True).encode()
        app = Flask(__name__); app.testing = True
        with app.app_context(), patch('app.report_schedule.one', side_effect=one), patch('app.reports.one', side_effect=one), \
             patch('app.report_schedule.signer', return_value=(Key(), 'public', 'key')), \
             patch('app.report_schedule.canonical', side_effect=canonical), \
             patch('app.report_schedule.query'), patch('app.report_schedule.audit'), patch('app.work.notify'):
            issue_summary(None, {'id':'owner'}, {'id':'device','room_id':None}, self.start, self.end)
        return captured

    def test_empty_then_genuine_zero_and_untrusted(self):
        empty = self.issue()
        self.assertIsNone(empty['measured_consumption_mwh'])
        self.assertEqual(empty['coverage']['counter_interval_ms'], 0)
        self.add('a', 0, 100, 0)
        self.add('b', 100, 200, 42, 'estimated')
        result = self.issue()
        self.assertEqual(result['measured_consumption_mwh'], 0)
        self.assertEqual(result['coverage']['eligible_intervals'], 1)
        self.assertEqual(result['coverage']['counter_interval_ms'], 100)

    def test_nested_overlap_does_not_turn_into_measured_coverage(self):
        self.add('a', 0, 500, 10)
        self.add('b', 100, 200, 20)
        self.add('c', 300, 400, 30)
        result = self.issue()
        self.assertEqual(result['consumption_status'], 'overlapping_intervals')
        self.assertIsNone(result['measured_consumption_mwh'])
        self.assertIsNone(result['coverage']['counter_interval_ms'])
        self.assertEqual(result['coverage']['eligible_intervals'], 3)


if __name__ == '__main__': unittest.main()
