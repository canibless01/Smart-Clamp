"""Historical reporting must not cross another resident's occupancy."""
import sqlite3
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from app.db import DomainError
from app.reports import ensure_resident_report_scope


class ReportResidentScope(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.row_factory = sqlite3.Row
        self.db.execute('CREATE TABLE occupancies(id text, room_id text, tenant_id text, start_at timestamp, end_at timestamp)')
        self.start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.end = self.start + timedelta(days=10)

    def add(self, tenant, start, end, room='room'):
        self.db.execute('INSERT INTO occupancies VALUES(?,?,?,?,?)', (tenant, room, tenant, start, end))

    def check(self, actor='resident', room='room'):
        def one(_c, sql, **params):
            row = self.db.execute(sql, params).fetchone()
            return dict(row) if row else None
        with patch('app.reports.one', side_effect=one):
            ensure_resident_report_scope(None, {'id': actor}, {'room_id': room}, self.start, self.end)

    def test_other_residency_blocks_owner_even_after_it_ended(self):
        self.add('other', self.start - timedelta(days=1), self.start + timedelta(days=5))
        with self.assertRaises(DomainError) as error: self.check(actor='owner')
        self.assertEqual(error.exception.code, 'report_resident_scope')
        self.check(actor='owner', room='unrelated')

    def test_full_own_residency_allowed_but_partial_or_other_rejected(self):
        self.add('resident', self.start, self.end)
        self.check()
        self.db.execute('DELETE FROM occupancies')
        self.add('resident', self.start + timedelta(days=1), None)
        with self.assertRaises(DomainError): self.check()
        self.db.execute('DELETE FROM occupancies')
        self.add('other', self.start, None)
        with self.assertRaises(DomainError): self.check()

    def test_half_open_boundaries_and_no_room_are_allowed(self):
        self.add('other', self.start - timedelta(days=10), self.start)
        self.add('later', self.end, None)
        self.check(actor='owner')
        self.check(actor='owner', room=None)


if __name__ == '__main__': unittest.main()
