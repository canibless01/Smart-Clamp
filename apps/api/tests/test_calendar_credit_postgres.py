"""Real PostgreSQL temporary-table queries, with scope/auth dependencies mocked."""
import os,unittest,uuid
from contextlib import contextmanager
from datetime import datetime,timezone,timedelta
from unittest.mock import patch
from flask import Flask,g
from sqlalchemy import create_engine,text
from app.credit_estimate import credit_estimate
from app.history_summary import history_summary,calendar_windows

@unittest.skipUnless(os.environ.get('SMARTCLAMP_INTEGRITY_TEST_DATABASE_URL'),'disposable PostgreSQL URL not supplied')
class CalendarCreditPostgres(unittest.TestCase):
 def test_real_queries_and_access_floor(self):
  engine=create_engine(os.environ['SMARTCLAMP_INTEGRITY_TEST_DATABASE_URL'].replace('postgresql://','postgresql+psycopg://',1));app=Flask(__name__);did=str(uuid.uuid4());rid=str(uuid.uuid4());now=datetime.now(timezone.utc);yesterday=calendar_windows(now)[0][0];start=int((yesterday[0]+timedelta(hours=1)).timestamp()*1000);end=start+3600000
  try:
   with engine.begin() as c:
    for sql in ['CREATE TEMP TABLE devices(id uuid,room_id uuid)', 'CREATE TEMP TABLE wallets(device_id uuid,available_mwh bigint,updated_at timestamptz)', 'CREATE TEMP TABLE readings(id uuid,device_id uuid,occurred_at_ms bigint,quality text,clock_quality text,real_power_mw int)', 'CREATE TEMP TABLE usage_postings(reading_id uuid,interval_start_ms bigint,consumed_mwh bigint,accounting_quality text)']:
     c.execute(text(sql))
    c.execute(text('INSERT INTO devices VALUES (:id,NULL)'),{'id':did});c.execute(text('INSERT INTO wallets VALUES (:id,2000000,now())'),{'id':did});c.execute(text("INSERT INTO readings VALUES (:rid,:id,:end,'valid','trusted',123000)"),{'rid':rid,'id':did,'end':end});c.execute(text("INSERT INTO usage_postings VALUES (:rid,:start,1000000,'measured')"),{'rid':rid,'start':start})
    @contextmanager
    def tx():yield c
    policy={'estimate.window_days':30,'estimate.minimum_coverage_bps':1,'estimate.max_age_minutes':1440}
    with patch('app.history_summary.transaction',tx),patch('app.credit_estimate.transaction',tx),patch('app.history_summary.device',return_value={'id':did,'room_id':None}),patch('app.credit_estimate.device',return_value={'id':did,'room_id':None}),patch('app.history_summary.reading_since',return_value=None),patch('app.credit_estimate.reading_since',return_value=None),patch('app.credit_estimate.device_scope',return_value={}),patch('app.credit_estimate.resolve',side_effect=lambda c,k,scope,at: {'value':policy[k]}):
     with app.test_request_context():
      g.actor={'id':str(uuid.uuid4())};history=history_summary.__wrapped__(did).get_json();credit=credit_estimate.__wrapped__(did).get_json()
     self.assertEqual(history['daily'][0]['measured_mwh'],1000000);self.assertEqual(history['daily'][0]['coverage'],1/24);self.assertEqual(history['observed_peak']['real_power_mw'],123000)
     self.assertEqual(credit['period']['measured_mwh'],1000000);self.assertIn(credit['reason'],('estimated','stale_measurements'))
     with patch('app.history_summary.reading_since',return_value=yesterday[1]):
      with app.test_request_context():
       g.actor={'id':str(uuid.uuid4())};private=history_summary.__wrapped__(did).get_json()
     self.assertIsNone(private['daily'][0]['measured_mwh']);self.assertIsNone(private['observed_peak'])
  finally:engine.dispose()
