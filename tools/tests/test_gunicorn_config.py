import os,pathlib,runpy,unittest
from unittest.mock import patch
CONFIG=pathlib.Path(__file__).resolve().parents[2]/'apps/api/gunicorn.conf.py'
class ServingConfiguration(unittest.TestCase):
 def load(self,values):
  with patch.dict(os.environ,values,clear=True):return runpy.run_path(str(CONFIG))
 def test_defaults_support_parallel_streams_and_do_not_log_capability_urls(self):
  data=self.load({});self.assertEqual(data['worker_class'],'gthread');self.assertEqual((data['workers'],data['threads']),(2,8));self.assertEqual(data['bind'],'0.0.0.0:5000')
  self.assertNotIn('%(r)',data['access_log_format']);self.assertNotIn('%(U)',data['access_log_format']);self.assertNotIn('%(q)',data['access_log_format']);self.assertIn('x-request-id',data['access_log_format'])
 def test_capacity_is_bounded_and_errors_do_not_echo_values(self):
  data=self.load({'GUNICORN_WORKERS':'1','GUNICORN_THREADS':'4','PORT':'18560'});self.assertEqual((data['workers'],data['threads']),(1,4))
  for value in ['0','1','129','private-malformed-value']:
   with self.assertRaises(ValueError) as error:self.load({'GUNICORN_THREADS':value})
   self.assertNotIn('private-malformed-value',str(error.exception))
