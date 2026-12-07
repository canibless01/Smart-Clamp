"""Disposable PostgreSQL query/transaction checks; not a substitute for full Auth QA."""
import os,unittest
from contextlib import contextmanager
from unittest.mock import patch
from flask import Flask,g
from sqlalchemy import create_engine,text
from app.db import DomainError
from app.live_resources import manual_reading,manual_reading_history

@unittest.skipUnless(os.environ.get('SMARTCLAMP_INTEGRITY_TEST_DATABASE_URL'),'disposable PostgreSQL URL not supplied')
class ManualReadingPostgres(unittest.TestCase):
 def test_owner_scope_and_idempotent_save(self):
  engine=create_engine(os.environ['SMARTCLAMP_INTEGRITY_TEST_DATABASE_URL'].replace('postgresql://','postgresql+psycopg://',1))
  app=Flask(__name__);meter='00000000-0000-0000-0000-000000000001';owner='00000000-0000-0000-0000-000000000002';other='00000000-0000-0000-0000-000000000003';path='/api/v1/meters/'+meter+'/manual-reading'
  try:
   with engine.begin() as c:
    c.execute(text('CREATE TEMP TABLE devices(id uuid,linked_meter_id uuid,profile text) ON COMMIT DROP'))
    c.execute(text('CREATE TEMP TABLE linked_meters(id uuid,owner_id uuid) ON COMMIT DROP'))
    c.execute(text('CREATE TEMP TABLE manual_readings(id uuid DEFAULT gen_random_uuid(),linked_meter_id uuid,entered_by uuid,reading_kwh numeric(18,6),recorded_at timestamptz,created_at timestamptz DEFAULT now()) ON COMMIT DROP'))
    c.execute(text("CREATE TEMP TABLE idempotency_keys(payer_id uuid,scope text,key text,body_hash text,response jsonb,status_code int,expires_at timestamptz DEFAULT now()+interval '24 hours') ON COMMIT DROP"))
    c.execute(text('INSERT INTO linked_meters VALUES (:meter,:owner)'),{'meter':meter,'owner':owner})
    @contextmanager
    def tx():yield c
    with patch('app.live_resources.transaction',tx),patch('app.idempotency.transaction',tx),patch('app.live_resources.audit'):
     def post(actor,value='1.000001'):
      with app.test_request_context(path,method='POST',json={'reading_kwh':value,'recorded_at':'2025-01-01T00:00:00Z'},headers={'Idempotency-Key':'same-key'}):
       g.actor={'id':actor};return manual_reading.__wrapped__(meter)
     first=post(owner);second=post(owner);self.assertEqual(first.status_code,201);self.assertEqual(second[1],201)
     self.assertEqual(c.execute(text('SELECT count(*) FROM manual_readings')).scalar(),1)
     self.assertEqual(str(c.execute(text('SELECT reading_kwh FROM manual_readings')).scalar()),'1.000001')
     with self.assertRaises(DomainError) as conflict:post(owner,'2')
     self.assertEqual(conflict.exception.code,'idempotency_conflict')
     with self.assertRaises(DomainError) as denied:post(other)
     self.assertEqual(denied.exception.status,404)
     with app.test_request_context(path):
      g.actor={'id':owner};result=manual_reading_history.__wrapped__(meter).get_json();self.assertEqual(len(result['items']),1);self.assertEqual(result['items'][0]['source'],'manual');self.assertTrue(result['manual_entry_available'])
     c.execute(text("INSERT INTO manual_readings(linked_meter_id,entered_by,reading_kwh,recorded_at) SELECT :meter,:owner,n,'2025-01-01T00:00:00Z'::timestamptz FROM generate_series(1,55) n"),{'meter':meter,'owner':owner})
     with app.test_request_context(path):
      g.actor={'id':owner};first_page=manual_reading_history.__wrapped__(meter).get_json()
     self.assertEqual(len(first_page['items']),50);self.assertTrue(first_page['next_cursor'])
     with app.test_request_context(path,query_string={'cursor':first_page['next_cursor']}):
      g.actor={'id':owner};second_page=manual_reading_history.__wrapped__(meter).get_json()
     self.assertEqual(len(second_page['items']),6);self.assertIsNone(second_page['next_cursor'])
     self.assertFalse({x['id'] for x in first_page['items']} & {x['id'] for x in second_page['items']})
     with app.test_request_context(path,query_string={'cursor':first_page['next_cursor']}):
      g.actor={'id':other}
      with self.assertRaises(DomainError) as denied:manual_reading_history.__wrapped__(meter)
      self.assertEqual(denied.exception.status,404)
     with app.test_request_context(path,query_string={'cursor':'not-a-cursor'}):
      g.actor={'id':owner}
      with self.assertRaises(DomainError) as invalid:manual_reading_history.__wrapped__(meter)
      self.assertEqual(invalid.exception.code,'invalid_cursor')
     c.execute(text("INSERT INTO devices VALUES (:id,:meter,'ir_reader')"),{'id':other,'meter':meter})
     with app.test_request_context(path):
      g.actor={'id':owner};self.assertFalse(manual_reading_history.__wrapped__(meter).get_json()['manual_entry_available'])
     with app.test_request_context(path,method='POST',json={'reading_kwh':'5','recorded_at':'2025-01-01T00:00:00Z'},headers={'Idempotency-Key':'new-key'}):
      g.actor={'id':owner}
      with self.assertRaises(DomainError) as paired:manual_reading.__wrapped__(meter)
      self.assertEqual(paired.exception.code,'reader_paired')
     with app.test_request_context(path):
      g.actor={'id':other}
      with self.assertRaises(DomainError):manual_reading_history.__wrapped__(meter)
  finally:engine.dispose()
