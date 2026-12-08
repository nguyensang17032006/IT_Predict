import unittest
from src.roadmap.retrieval import context_for,batches,fingerprint,valid_entry
class CacheTests(unittest.TestCase):
 def lesson(self,i):return dict(id=i,skill='Java',chapter='Basics',topic='Syntax',retrieved_knowledge=[dict(chunk_id='a:0',resource_id='a',title='A',content='text',score=.8)])
 def test_dedup(self):self.assertEqual(len(context_for([self.lesson('1'),self.lesson('2')])['knowledge']),1)
 def test_batch(self):self.assertEqual(len(list(batches([self.lesson('1'),self.lesson('2')],max_topics=1))),2)
 def test_invalidate(self):
  a=self.lesson('1');b=self.lesson('1');b['retrieved_knowledge'][0]['content']='changed';self.assertNotEqual(fingerprint(a,'m','u'),fingerprint(b,'m','u'))
 def test_validate(self):self.assertFalse(valid_entry(self.lesson('1'),dict(coverage='full',resources=[dict(resource_id='a',chunk_ids=['fake'])]),{'a':{}}))
