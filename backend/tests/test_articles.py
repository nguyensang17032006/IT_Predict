import unittest,tempfile
from pathlib import Path
from src.roadmap.engine import article_match,curriculum_plan,load_resources
from learning_data.run_sync import sync,write,export
class Articles(unittest.TestCase):
 def test_sync(self):
  s={};r=dict(skill='Java',title='Variables in Java',url='https://www.geeksforgeeks.org/java/variables-in-java/',status='active');sync(s,[r]);sync(s,[r]);self.assertEqual(next(iter(s.values()))['version'],1);sync(s,[{**r,'status':'inactive'}]);self.assertEqual(next(iter(s.values()))['version'],2);self.assertIsNone(article_match('Java','Variables and Scopes',list(s.values()),'both'))
 def test_plan(self):
  s={};sync(s,[dict(skill='Java',title='Variables in Java',url='https://www.geeksforgeeks.org/java/variables-in-java/')]);p=curriculum_plan({'Java'},set(),dict(hours=2,days=5,weeks=1,language='both'),list(s.values()));self.assertTrue(any(l['resource'] for w in p['schedule'] for l in w['lessons']));self.assertTrue(p['additional_weeks']>0)
 def test_missing(self):
  self.assertEqual(load_resources('/nonexistent/article-state.json'),[])

 def test_quality(self):
  s={};report={};r=dict(skill='java',title='  Variables in Java  - GeeksforGeeks ',url='http://geeksforgeeks.org/java/variables-in-java/?ref=1');sync(s,[r,r,{**r,'url':'https://example.org/java/x/'},{**r,'title':'Java Quiz'}],report=report);self.assertEqual(len(s),1);self.assertEqual(report['counts']['duplicate'],1);self.assertEqual(report['counts']['rejected'],2);self.assertEqual(next(iter(s.values()))['title'],'Variables in Java')
 def test_history(self):
  s={};r=dict(skill='Java',title='Variables in Java',url='https://www.geeksforgeeks.org/java/variables-in-java/',status='active');sync(s,[r]);sync(s,[{**r,'status':'inactive'}]);sync(s,[r]);v=next(iter(s.values()));self.assertEqual(v['version'],3);self.assertEqual(v['history'][-1]['event'],'reactivated')
 def test_conservative_mapping(self):
  s={};sync(s,[dict(skill='Java',title='Java Data Types Interview Questions',url='https://www.geeksforgeeks.org/java/data-types-interview-questions/')]);self.assertFalse(s)
 def test_origins(self):
  from learning_data.run_sync import hub_id
  s={};r=dict(skill='Java',title='Variables in Java',url='https://www.geeksforgeeks.org/java/variables-in-java/',status='active');h=hub_id('https://www.geeksforgeeks.org/java/java/');sync(s,[{**r,'collection_method':'initial','hub_id':h},{**r,'collection_method':'on_demand','search_keyword':'Java Variables'}]);v=next(iter(s.values()));self.assertEqual(v['skill_ids'],['java']);self.assertEqual(len(v['origins']),2);self.assertEqual(v['origins'][0]['hub_id'],h);sync(s,[r]);self.assertEqual(len(next(iter(s.values()))['origins']),2)
 def test_search_parser(self):
  from learning_data.skill_registry import parse_search
  html='<div class="gsc-webResult"><div class="gs-title"><a href="https://www.geeksforgeeks.org/cpp/c-plus-plus/">C++ Programming Language - GeeksforGeeks</a></div></div><a href="https://www.geeksforgeeks.org/java/java/">Unrelated</a>'
  r=parse_search(html,'C++','C++');self.assertEqual(len(r),1);self.assertEqual(r[0]['title'],'C++ Programming Language')

 def test_mapping_requires_active_current_version(self):
  from src.roadmap.engine import mapped_article
  state={};sync(state,[dict(skill='Java',title='Variables in Java',url='https://www.geeksforgeeks.org/java/variables-in-java/')]);r=next(iter(state.values()));topic=dict(topic_id='x',topic_name='Variables and Scopes');mapping={('java','x'):dict(resource_id=r['resource_id'],article_version='1')}
  self.assertIsNone(mapped_article('Java',topic,[r],'both',mapping))
  r['status']='active';self.assertEqual(mapped_article('Java',topic,[r],'both',mapping),r)
  r['status']='inactive';self.assertIsNone(mapped_article('Java',topic,[r],'both',mapping))
 def test_registry_intersection(self):
  from learning_data import skill_registry as reg
  from unittest.mock import patch
  with tempfile.TemporaryDirectory() as d:
   root=Path(d)/'learning_data';(root/'curriculum').mkdir(parents=True);(root.parent/'preprocessing_data/output').mkdir(parents=True);(root/'curriculum/skills.csv').write_text('skill_id\njava\n',encoding='utf-8');(root.parent/'preprocessing_data/output/jobs_clean.csv').write_text('status,skills_std\nactive,Java;Teamwork;Python\n',encoding='utf-8')
   with patch.object(reg,'ROOT',root),patch.object(reg,'REGISTRY',root/'skill_registry.csv'),patch.object(reg,'write'):
    self.assertEqual([r['skill'] for r in reg.build_registry()],['Java'])
