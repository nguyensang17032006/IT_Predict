import os
from pathlib import Path
from flask import Flask
from .application.use_cases import CareerService
from .infrastructure.pkl_predictor import PklSalaryPredictor
from .infrastructure.csv_repository import CsvJobRepository
from .presentation.routes import create_routes

ROOT = Path(__file__).resolve().parents[2]

def create_app(model_path=None, jobs_path=None):
    model_path = Path(model_path or os.environ.get('CAREERPREDICT_MODEL', ROOT/'training/output/salary_pipeline.pkl'))
    jobs_path = Path(jobs_path or os.environ.get('CAREERPREDICT_JOBS', ROOT/'training/output/jobs_with_salary.csv'))
    service = CareerService(PklSalaryPredictor(model_path), CsvJobRepository(jobs_path))
    app = Flask(__name__)
    app.config['MAX_CONTENT_LENGTH'] = 16*1024
    app.register_blueprint(create_routes(service, lambda: dict(
        model_file_exists=model_path.is_file(), jobs_file_exists=jobs_path.is_file())))
    return app
