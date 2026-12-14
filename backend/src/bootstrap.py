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
    from .roadmap.routes import create_roadmap_routes
    from flask import request
    app.register_blueprint(create_roadmap_routes(jobs_path))
    @app.before_request
    def roadmap_upload_limit():
        if request.path in ('/api/roadmap/cv', '/api/cv/parse'):
            request.max_content_length = 6 * 1024 * 1024
        elif request.path == '/api/roadmap/generate':
            request.max_content_length = 1024 * 1024
    @app.errorhandler(413)
    def payload_too_large(exc):
        from flask import jsonify
        message = 'CV tối đa 5 MB.' if request.path in ('/api/roadmap/cv', '/api/cv/parse') else 'Dữ liệu gửi lên vượt giới hạn cho phép.'
        return jsonify(error=message), 413
    return app
