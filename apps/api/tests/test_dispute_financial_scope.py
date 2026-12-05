"""Dispute creation must request financial, not shared-viewer, authority."""
import unittest
from contextlib import contextmanager
from unittest.mock import patch
from flask import Flask, g
from app.db import DomainError
from app.live_resources import dispute_create


class DisputeFinancialScope(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.bill = {'id': '00000000-0000-4000-8000-000000000001', 'subject_type': 'device',
                     'subject_id': '00000000-0000-4000-8000-000000000002', 'period_start': '2026-01-01', 'period_end': '2026-02-01'}

    def issue(self, device_access):
        @contextmanager
        def transaction(): yield None
        with self.app.test_request_context('/api/v1/disputes', method='POST', json={'bill_id': self.bill['id'], 'note': 'Review bill'}):
            g.actor = {'id': 'actor', 'role': 'homeowner'}
            with patch('app.live_resources.transaction', transaction), patch('app.live_resources.one', return_value=self.bill), \
                 patch('app.live_resources.query'), patch('app.live_resources.device', side_effect=device_access) as guard:
                with self.assertRaises(DomainError) as error:
                    dispute_create.__wrapped__.__wrapped__()
                return guard, error.exception

    def test_read_only_access_cannot_open_case(self):
        def access(c, actor, did, write=False):
            if write: raise DomainError('not_found', 'Device not found.', 404)
            return {'id': did, 'room_id': None}
        guard, error = self.issue(access)
        self.assertEqual(error.status, 404)
        self.assertTrue(guard.call_args.kwargs['write'])

    def test_authority_is_rechecked_after_handover_lock(self):
        calls = 0
        def access(c, actor, did, write=False):
            nonlocal calls
            self.assertTrue(write)
            calls += 1
            if calls == 2: raise DomainError('not_found', 'Device not found.', 404)
            return {'id': did, 'room_id': 'room'}
        guard, error = self.issue(access)
        self.assertEqual(error.status, 404)
        self.assertEqual(guard.call_count, 2)


if __name__ == '__main__': unittest.main()
