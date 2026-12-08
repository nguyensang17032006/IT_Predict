import unittest
from src.roadmap.engine import article_match
from learning_data.skill_registry import topic_queries
class FuzzyTests(unittest.TestCase):
 def test_titles(self):
  for title,expected in [('Java Syntax',True),('Java Basic Syntax',True),('Basic Syntax in Java',True),('Java Syntax for Beginners',True),('Introduction to Java Syntax',True),('JavaScript Syntax',False),('Python Basic Syntax',False),('Java Multithreading',False)]:
   with self.subTest(title=title):
    r=dict(title=title,url='https://www.geeksforgeeks.org/java/test/',source='gfg',status='active',skills=['Java'],resource_id='1')
    self.assertEqual(bool(article_match('Java','Basic Syntax',[r],'both')),expected)
 def test_queries(self):
  self.assertIn('Java Syntax',topic_queries('Java','Basic Syntax'))
 def test_partial_and_order(self):
  for topic,title,expected in [('Variables and Scopes','Java Variables',True),('Variables and Scopes','Scope of Variable in Java',True),('Basics of OOP','Java Object Oriented Programming',True),('Basic Syntax','Java Multithreading',False),('Java Basic Syntax','Java Tutorial',False)]:
   r=dict(title=title,url='https://www.geeksforgeeks.org/java/test/',source='gfg',status='active',skills=['Java'],resource_id='1')
   self.assertEqual(bool(article_match('Java',topic,[r],'both')),expected,(topic,title))

 def test_unordered_without_skill_in_title(self):
  def row(title,category='artificial-intelligence'):
   return dict(title=title,url=f'https://www.geeksforgeeks.org/{category}/test/',source='gfg',status='active',skills=['ai agents'],resource_id=title)
  for title in ('Tree of Thought (ToT) prompting','Prompting with Thought Tree','ToT prompting'):
   self.assertIsNotNone(article_match('ai agents','Tree-of-Thought',[row(title)],'both'))
  weak=row('Binary Search Tree');strong=row('Tree of Thought (ToT) prompting')
  self.assertEqual(article_match('ai agents','Tree-of-Thought',[weak,strong],'both'),strong)
  self.assertIsNone(article_match('ai agents','Tree-of-Thought',[row('AI Agents Tutorial')],'both'))
