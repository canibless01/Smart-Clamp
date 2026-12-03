import pathlib,sys,unittest
from datetime import datetime,timezone
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]/'apps/api'))
from app.platform_billing import worker_settings,months_after
class PlatformBillingConfiguration(unittest.TestCase):
 def test_worker_bounds_and_calendar_paid_periods(self):
  self.assertEqual(worker_settings({}),(5,30))
  for name in ['PLATFORM_BILLING_BATCH_SIZE','PLATFORM_BILLING_TICK_SECONDS']:
   for value in ['0','10001','private-invalid-value']:
    with self.assertRaises(ValueError) as error:worker_settings({name:value})
    self.assertNotIn('private-invalid-value',str(error.exception))
  self.assertEqual(months_after(datetime(2028,1,31,12,tzinfo=timezone.utc),1),datetime(2028,2,29,12,tzinfo=timezone.utc))
  self.assertEqual(months_after(datetime(2028,2,29,12,tzinfo=timezone.utc),12),datetime(2029,2,28,12,tzinfo=timezone.utc))
