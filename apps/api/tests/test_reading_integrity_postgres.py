"""Query-level checks on an explicitly supplied disposable PostgreSQL connection."""
import os
import unittest
from datetime import datetime, timezone
from unittest.mock import patch
from sqlalchemy import create_engine, text
from app.reading_integrity import reading_integrity
from test_reading_integrity import record

@unittest.skipUnless(os.environ.get('SMARTCLAMP_INTEGRITY_TEST_DATABASE_URL'), 'disposable PostgreSQL URL not supplied')
class ReadingIntegrityPostgres(unittest.TestCase):
    def test_scope_floor_unknown_time_and_unchained(self):
        url=os.environ['SMARTCLAMP_INTEGRITY_TEST_DATABASE_URL'].replace('postgresql://','postgresql+psycopg://',1)
        engine=create_engine(url)
        try:
            with engine.begin() as c:
                c.execute(text('CREATE TEMP TABLE readings (id uuid PRIMARY KEY,device_id uuid,clock_quality text,occurred_at_ms bigint,import_mwh bigint) ON COMMIT DROP'))
                c.execute(text('CREATE TEMP TABLE usage_event_chain (id bigint,reading_id uuid,device_id uuid,chain_hash text,prev_hash text) ON COMMIT DROP'))
                dev='00000000-0000-0000-0000-000000000001';other='00000000-0000-0000-0000-000000000002'
                prev=None
                for n,when,clock,did,linked in [(1,1000,'trusted',dev,True),(2,2000,'trusted',dev,True),(3,None,'unknown',dev,True),(4,3000,'trusted',dev,True),(5,3500,'trusted',dev,False),(6,4000,'trusted',other,False)]:
                    rid=f'00000000-0000-0000-0000-{n:012d}'
                    c.execute(text('INSERT INTO readings VALUES (:id,:dev,:clock,:at,0)'),dict(id=rid,dev=did,clock=clock,at=when))
                    if linked:
                        r=record(rid,prev,at=when);prev=r['chain_hash']
                        c.execute(text('INSERT INTO usage_event_chain VALUES (:n,:id,:dev,:hash,:prev)'),dict(n=n,id=rid,dev=did,hash=r['chain_hash'],prev=r['prev_hash']))
                with patch('app.reading_integrity.reading_since',return_value=datetime.fromtimestamp(2,tz=timezone.utc)):
                    result=reading_integrity(c,{'id':'actor'},{'id':dev})
                self.assertEqual(result['checked_entries'],2)
                self.assertEqual(result['status'],'inconclusive') # hidden unknown-time link
                self.assertTrue(result['unchained_readings_present'])
                with patch('app.reading_integrity.reading_since',return_value=None):
                    result=reading_integrity(c,{'id':'actor'},{'id':dev})
                self.assertEqual(result['checked_entries'],4);self.assertEqual(result['status'],'consistent')
        finally:engine.dispose()

    def test_paging_anchor_boundaries_and_scope_recheck(self):
        from app.db import DomainError
        url=os.environ['SMARTCLAMP_INTEGRITY_TEST_DATABASE_URL'].replace('postgresql://','postgresql+psycopg://',1)
        engine=create_engine(url);dev='00000000-0000-0000-0000-000000000001'
        try:
            with engine.begin() as c:
                c.execute(text('CREATE TEMP TABLE readings (id uuid PRIMARY KEY,device_id uuid,clock_quality text,occurred_at_ms bigint,import_mwh bigint) ON COMMIT DROP'))
                c.execute(text('CREATE TEMP TABLE usage_event_chain (id bigint,reading_id uuid,device_id uuid,chain_hash text,prev_hash text) ON COMMIT DROP'))
                def insert(n,prev):
                    rid=f'00000000-0000-0000-0000-{n:012d}';r=record(rid,prev,at=n*1000)
                    c.execute(text("INSERT INTO readings VALUES (:id,:dev,'trusted',:at,0)"),dict(id=rid,dev=dev,at=n*1000))
                    c.execute(text('INSERT INTO usage_event_chain VALUES (:n,:id,:dev,:hash,:prev)'),dict(n=n,id=rid,dev=dev,hash=r['chain_hash'],prev=r['prev_hash']))
                    return r['chain_hash']
                prev=None
                for n in range(1,106):prev=insert(n,prev)
                with patch('app.reading_integrity.reading_since',return_value=None):
                    first=reading_integrity(c,{'id':'actor'},{'id':dev});self.assertEqual(first['checked_entries'],100);self.assertTrue(first['next_cursor']);self.assertEqual(first['status'],'consistent')
                    insert(106,prev)
                    second=reading_integrity(c,{'id':'actor'},{'id':dev},first['next_cursor']);self.assertEqual(second['checked_entries'],5);self.assertIsNone(second['next_cursor']);self.assertTrue(second['starts_at_genesis'])
                    c.execute(text("UPDATE usage_event_chain SET chain_hash=repeat('0',64) WHERE id=6"))
                    bad=reading_integrity(c,{'id':'actor'},{'id':dev});self.assertEqual(bad['status'],'mismatch') # boundary lookahead
                with patch('app.reading_integrity.reading_since',return_value=datetime.fromtimestamp(7,tz=timezone.utc)):
                    with self.assertRaises(DomainError):reading_integrity(c,{'id':'actor'},{'id':dev},first['next_cursor'])
                with patch('app.reading_integrity.reading_since',return_value=None):
                    with self.assertRaises(DomainError):reading_integrity(c,{'id':'actor'},{'id':dev},'not-a-cursor')
        finally:engine.dispose()
