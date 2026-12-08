import unittest
from learning_data.extraction.extractor import extract
class ExtractionTests(unittest.TestCase):
    def run_case(self,title,description):
        return extract(dict(title=title,description=description,course_id='test'))
    def test_recommended(self):
        r=self.run_case('Advanced jQuery Techniques','Learn advanced jQuery. This course recommends a basic understanding of HTML, CSS, and jQuery.')
        self.assertIn('jQuery',r['skills_taught']); self.assertIn('HTML',r['recommended_prerequisites']); self.assertNotIn('HTML',r['prerequisites'])
    def test_overlap(self):
        r=self.run_case('Advanced SQL','You will learn SQL. You should have basic knowledge of SQL.')
        self.assertIn('SQL',r['skills_taught']); self.assertIn('SQL',r['prerequisites'])
    def test_negation(self):
        r=self.run_case('Linux Basics','No prior Linux experience is required.')
        self.assertNotIn('Linux',r['prerequisites']); self.assertIn('Linux',r['not_required_skills'])
    def test_or(self):
        r=self.run_case('Docker Basics','You should know Java or Python.')
        self.assertEqual(r['requirement_groups'][0]['operator'],'OR'); self.assertFalse(r['prerequisites'])
    def test_objective(self):
        r=self.run_case('Ansible Automation','Integrate Ansible into CI/CD pipelines.')
        self.assertIn('CI/CD',r['skills_taught'])
    def test_future(self):
        r=self.run_case('Java Basics','Learn Java. This course will prepare you for learning Spring.')
        self.assertIn('Spring',r['future_learning']); self.assertNotIn('Spring',r['skills_taught'])
    def test_transformer(self):
        r=self.run_case('Transformer Models Course','Learn attention mechanisms and transformer models.')
        self.assertIn('Transformer Architecture',r['skills_taught']); self.assertIn('Attention Mechanism',r['skills_taught'])
if __name__=='__main__': unittest.main()
