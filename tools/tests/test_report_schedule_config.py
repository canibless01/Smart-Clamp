import pathlib,sys,unittest
from datetime import datetime,timezone
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]/'apps/api'))
from app.report_schedule import worker_settings,next_month,LAGOS
class ReportWorkerConfiguration(unittest.TestCase):
 def test_capacity_bounds_and_calendar_months(self):
  self.assertEqual(worker_settings({}),(5,60))
  for name in ['REPORT_SCHEDULER_BATCH_SIZE','REPORT_SCHEDULER_TICK_SECONDS']:
   for value in ['0','10001','private-invalid-value']:
    with self.assertRaises(ValueError) as error:worker_settings({name:value})
    self.assertNotIn('private-invalid-value',str(error.exception))
  self.assertEqual(next_month(datetime(2028,2,29,12,tzinfo=LAGOS)),datetime(2028,3,1,tzinfo=LAGOS).astimezone(timezone.utc))
  self.assertEqual(next_month(datetime(2028,12,20,tzinfo=LAGOS)),datetime(2029,1,1,tzinfo=LAGOS).astimezone(timezone.utc))
