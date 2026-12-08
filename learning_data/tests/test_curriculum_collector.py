import unittest,tempfile,json
from pathlib import Path
from unittest.mock import patch,Mock
from learning_data.curriculum.collector import collect,validated

def pair(slug):
 return {'slug':slug,'nodes':[{'id':'a','type':'topic','position':{'x':0,'y':0},'data':{'label':'Basics'}}]},[{'nodeId':'a','text':slug+' > Basics'}]
class Collector(unittest.TestCase):
 def test_resume_refresh_and_preserve(self):
  with tempfile.TemporaryDirectory() as d:
   out=Path(d)/'out'; cache=Path(d)/'cache'
   with patch('learning_data.curriculum.collector.fetch',side_effect=pair('java')) as f:
    self.assertEqual(collect(['java'],out,cache,session=Mock())['java']['status'],'new')
    self.assertEqual(f.call_count,2)
   with patch('learning_data.curriculum.collector.fetch') as f:
    self.assertEqual(collect(['java'],out,cache,session=Mock())['java']['status'],'cached');f.assert_not_called()
   with patch('learning_data.curriculum.collector.fetch',side_effect=pair('java')):
    self.assertEqual(collect(['java'],out,cache,True,session=Mock())['java']['status'],'unchanged')
   with patch('learning_data.curriculum.collector.fetch',side_effect=pair('react')):
    collect(['react'],out,cache,session=Mock())
   before=(out/'skill_topics.csv').read_bytes()
   with patch('learning_data.curriculum.collector.fetch',side_effect=ValueError('bad response')):
    self.assertEqual(collect(['java'],out,cache,True,session=Mock())['java']['status'],'failed')
   self.assertEqual(before,(out/'skill_topics.csv').read_bytes());self.assertIn(b'react',before);self.assertIn(b'java',before)
 def test_mismatch(self):
  g,t=pair('java');t[0]['nodeId']='wrong'
  with self.assertRaises(ValueError):validated('java',g,t)
 def test_stop(self):
  with tempfile.TemporaryDirectory() as d,patch('learning_data.curriculum.collector.fetch',side_effect=PermissionError('403')) as f:
   self.assertEqual(len(collect(['java','react'],Path(d),Path(d)/'cache',session=Mock())),1);self.assertEqual(f.call_count,1)
 def test_reconcile_duplicates_and_nonknowledge(self):
  g,t=pair('java');g['nodes'].append(dict(g['nodes'][0]));t.append(dict(t[0]));g['nodes'].append({'id':'label','type':'label'});t.append({'nodeId':'label','text':'Java'})
  self.assertEqual(len(validated('java',g,t)),1)
 def test_conflict_and_raw_diagnostics(self):
  with tempfile.TemporaryDirectory() as d:
   out=Path(d);cache=out/'cache';g,t=pair('java');t.append({'nodeId':'missing','text':'Java > Missing'})
   with patch('learning_data.curriculum.collector.fetch',side_effect=(g,t)):
    r=collect(['java'],out,cache,session=Mock())
   self.assertEqual(r['java']['validation']['tree_only'],['missing']);self.assertFalse((cache/'raw/java.json').exists());self.assertTrue((cache/'java.json').exists());self.assertIn('False',(out/'skill_topics.csv').read_text(encoding='utf-8-sig'))
   with patch('learning_data.curriculum.collector.fetch',side_effect=pair('react')):
    collect(['react'],out,cache,session=Mock())
   self.assertEqual(set(json.loads((out/'collection_report.json').read_bytes())),{'java','react'})
 def test_conflicting_duplicate_rejected(self):
  g,t=pair('java');t.append({'nodeId':'a','text':'Java > Different'})
  with self.assertRaises(ValueError):validated('java',g,t)
