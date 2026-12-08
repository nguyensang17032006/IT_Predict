import io
import unittest
from src.domain.cv_parser import extract_profile, read_cv

OPTIONS = {'categories': {'job_role_std':['Backend Developer','Frontend Developer'], 'location_std':['Hồ Chí Minh','Hà Nội'], 'level_std':['Junior','Senior'], 'work_type_std':['Full-time','Part-time']}, 'skills':['Python','SQL','SQL Server','React','React Native'], 'location_types':['Onsite','Remote','Hybrid']}

class CVTests(unittest.TestCase):
    def test_extract(self):
        p=extract_profile('Junior Backend Developer\nAddress: HCMC\nJob type: Full-time\n2 years of experience\nExpected salary: 20 million VND/month\nWork preference: Remote\nPython, SQL Server, React Native', OPTIONS)
        self.assertEqual(p, {'job_role_std':'Backend Developer','location_std':'Hồ Chí Minh','level_std':'Junior','work_type_std':'Full-time','experience_years':2,'desired_salary_million':20,'job_location_types':['Remote'],'skills':['Python','React Native','SQL Server']})
    def test_missing(self):
        self.assertEqual(extract_profile('Python\nPreviously worked remotely',OPTIONS), {'skills':['Python']})
    def test_ambiguous(self):
        self.assertNotIn('job_role_std',extract_profile('Backend Developer / Frontend Developer',OPTIONS))
    def test_invalid(self):
        from types import SimpleNamespace
        with self.assertRaises(ValueError): read_cv(SimpleNamespace(read=io.BytesIO(b'x').read,filename='x.txt'))
    def test_docx_api(self):
        from flask import Flask
        from src.presentation.routes import create_routes
        from docx import Document
        d=Document();d.add_paragraph('Junior Backend Developer\nPython');b=io.BytesIO();d.save(b);b.seek(0)
        class Service:
            def options(self): return OPTIONS
        app=Flask(__name__);app.register_blueprint(create_routes(Service(),lambda:{}))
        r=app.test_client().post('/api/cv/parse',data={'cv':(b,'cv.docx')})
        self.assertEqual(r.status_code,200);self.assertEqual(r.json['profile']['skills'],['Python'])
    def test_pdf(self):
        from werkzeug.datastructures import FileStorage
        import fitz
        with fitz.open() as d:
            d.new_page().insert_text((50,50),'Python');raw=d.tobytes()
        self.assertIn('Python',read_cv(FileStorage(stream=io.BytesIO(raw),filename='cv.pdf')))
