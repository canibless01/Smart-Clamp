import unittest
from app.db import DomainError
from app.live_resources import validate_manual_reading

class ManualReadingValidation(unittest.TestCase):
 def test_exact_and_zero(self):
  for text in ['0','0.000001','999999999999.999999']:
   value,at=validate_manual_reading({'reading_kwh':text,'recorded_at':'2025-01-01T01:00:00+01:00'})
   self.assertEqual(str(value),text)
 def test_reject_invalid_and_rounding(self):
  for value in ['-1','1000000000000','1.0000001','NaN','Infinity','1e3',1.1,True,None,' 1','']:
   with self.subTest(value=value),self.assertRaises(DomainError):validate_manual_reading({'reading_kwh':value,'recorded_at':'2025-01-01T00:00:00Z'})
 def test_timestamp_and_attachment(self):
  for at in ['2025-01-01T00:00:00','9999-01-01T00:00:00Z','bad',None]:
   with self.subTest(at=at),self.assertRaises(DomainError):validate_manual_reading({'reading_kwh':'1','recorded_at':at})
  with self.assertRaises(DomainError):validate_manual_reading({'reading_kwh':'1','recorded_at':'2025-01-01T00:00:00Z','photo_url':'https://example.invalid'})
if __name__=='__main__':unittest.main()
