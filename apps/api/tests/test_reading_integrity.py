import hashlib
import unittest
from app.db import json_text
from app.reading_integrity import LIMIT, summarize


def record(n, prev=None, value=0, at=1000):
    rid = str(n)
    digest = hashlib.sha256(((prev or '')+'|'+rid+'|'+json_text({'import_mwh':value,'occurred_at_ms':at})).encode()).hexdigest()
    return {'reading_id':rid,'prev_hash':prev,'chain_hash':digest,'import_mwh':value,'occurred_at_ms':at}


class ReadingIntegrity(unittest.TestCase):
    def test_genesis_and_valid_chain(self):
        a=record(1); b=record(2,a['chain_hash']); result=summarize([b,a],False,False)
        self.assertEqual(result['status'],'consistent');self.assertTrue(result['starts_at_genesis'])
        self.assertEqual(result['checked_entries'],2)
    def test_mutation_and_removed_link(self):
        a=record(1); b=record(2,a['chain_hash']); c=record(3,b['chain_hash'])
        b['import_mwh']=5
        self.assertEqual(summarize([c,b,a],False,False)['status'],'mismatch')
        self.assertEqual(summarize([c,a],False,False)['status'],'mismatch')
        self.assertEqual(summarize([c,a],True,False)['status'],'inconclusive')
    def test_bounded_and_empty_and_unlinked(self):
        chain=[];prev=None
        for i in range(LIMIT+1):
            r=record(i,prev);chain.insert(0,r);prev=r['chain_hash']
        result=summarize(chain,False,True)
        self.assertEqual(result['status'],'consistent');self.assertEqual(result['checked_entries'],LIMIT)
        self.assertTrue(result['has_more_visible_entries']);self.assertTrue(result['unchained_readings_present']);self.assertFalse(result['starts_at_genesis'])
        self.assertEqual(summarize([],True,True)['status'],'no_entries')
    def test_nulls_and_bad_digest(self):
        a=record(1,value=None,at=None);self.assertEqual(summarize([a],False,False)['status'],'consistent')
        a['chain_hash']=None;self.assertEqual(summarize([a],False,False)['status'],'mismatch')

if __name__=='__main__': unittest.main()
