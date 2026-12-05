"""Keep the owner's progress counts consistent with the curated source."""
import json,re,unittest
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
class BuildRegister(unittest.TestCase):
 def test_published_counts_and_requirement_statuses_match_source(self):
  data=json.loads((ROOT/'docs/implementation/complete-register.json').read_text())
  launch=Counter(row['status'] for row in data['items'] if row['scope']=='Launch')
  table='| Launch | '+' | '.join(str(launch[key]) for key in ('Built','Partial','Stub','Missing'))+' | '+str(sum(launch.values()))+' |'
  for file in ['docs/BUILD_STATUS.md','docs/REMAINING-IMPLEMENTATION.md']:
   self.assertIn(table,(ROOT/file).read_text(),file)
  prose=(ROOT/'docs/FULL-REMAINING-2026-12-04.md').read_text()
  for row in data['items']:
   line=next((line for line in prose.splitlines() if line.startswith('- **'+row['id']+' —')),None)
   self.assertIsNotNone(line,row['id'])
   self.assertIn('('+row['scope']+'; '+row['status']+')',line,row['id'])
