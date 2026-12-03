"""Separate provider-billing worker: external billing latency must not stall electricity work."""
import logging,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'apps/api'))
from app import create_app
from app.platform_billing import process_due,worker_settings
logging.basicConfig(level=logging.INFO)
app=create_app()
if app.db_engine is None:raise RuntimeError('DATABASE_URL is required for the platform billing worker')
batch,tick=worker_settings(app.config)
if __name__=='__main__':
 with app.app_context():
  while True:
   try:process_due(batch)
   except Exception as error:logging.error('Platform billing iteration failed: %s',type(error).__name__)
   time.sleep(tick)
