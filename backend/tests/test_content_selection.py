import unittest
from src.roadmap.retrieval import apply_selection
class SelectionTests(unittest.TestCase):
    def setUp(self):
        self.rows={'a':dict(title='Variables',url='https://www.geeksforgeeks.org/java/variables-in-java/',status='active'),'b':dict(title='Syntax',url='https://www.geeksforgeeks.org/java/java-syntax/',status='active')}
    def lesson(self):return dict(practice_hours=0,retrieved_knowledge=[dict(chunk_id='a:0',resource_id='a'),dict(chunk_id='b:0',resource_id='b')])
    def entry(self):return dict(coverage='full',resources=[dict(resource_id='a',chunk_ids=['a:0'])],practice='test')
    def test_reuse(self):
        a,b=self.lesson(),self.lesson()
        for l in (a,b):self.assertTrue(apply_selection(l,self.entry(),self.rows));self.assertEqual(l['resource']['url'],self.rows['a']['url']);self.assertNotIn('llm_practice',l)
    def test_multiple(self):
        l=self.lesson();e=self.entry();e['resources'].append(dict(resource_id='b',chunk_ids=['b:0']));apply_selection(l,e,self.rows);self.assertEqual(len(l['resources']),2)
    def test_wrong_chunk(self):
        l=self.lesson();e=self.entry();e['resources'][0]['chunk_ids']=['b:0'];apply_selection(l,e,self.rows);self.assertIsNone(l['resource']);self.assertEqual(l['coverage'],'none')
    def test_partial(self):
        l=self.lesson();e=self.entry();e['coverage']='partial';apply_selection(l,e,self.rows);self.assertEqual(l['resource_status'],'partial')
    def test_fake_id(self):
        l=self.lesson();e=self.entry();e['resources'][0]['resource_id']='fake';apply_selection(l,e,self.rows);self.assertFalse(l['resources'])
