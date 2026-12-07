import unittest
from app.credit_estimate import estimate
from app.business_rules import validate
from app.db import DomainError
class CreditEstimate(unittest.TestCase):
 def setUp(self):
  self.policy={'window_days':1,'minimum_coverage_bps':5000,'max_age_minutes':60};self.summary={'coverage':0.5,'period_ms':86400000,'covered_ms':43200000,'measured_mwh':1000000,'overlapping_intervals':False}
 def test_pace_and_zero_balance(self):
  self.assertEqual(estimate(2000000,self.summary,100000,100000,self.policy)['days_remaining'],'1.00')
  self.assertEqual(estimate(0,self.summary,100000,100000,self.policy)['days_remaining'],'0.00')
 def test_never_estimates_unknown_or_conflict(self):
  for changes,reason in [({'covered_ms':1},'insufficient_coverage'),({'covered_ms':None},'insufficient_coverage'),({'overlapping_intervals':True},'conflicting_intervals'),({'measured_mwh':0},'zero_or_unknown_pace'),({'measured_mwh':None},'zero_or_unknown_pace')]:
   self.assertEqual(estimate(1,{**self.summary,**changes},100000,100000,self.policy)['reason'],reason)
  self.assertEqual(estimate(1,self.summary,0,10000000,self.policy)['reason'],'stale_measurements')
  self.assertEqual(estimate(1,self.summary,200000,100000,self.policy)['reason'],'stale_measurements')
  self.assertEqual(estimate(None,self.summary,100000,100000,self.policy)['reason'],'wallet_unavailable')
  self.assertEqual(estimate(1,self.summary,100000,100000,{**self.policy,'window_days':None})['reason'],'policy_unconfigured')
 def test_policy_bounds_and_defaults(self):
  for key,bad in [('estimate.window_days',31),('estimate.minimum_coverage_bps',0),('estimate.max_age_minutes',1441)]:
   self.assertIsNone(validate(key,None))
   with self.assertRaises(DomainError):validate(key,bad)
