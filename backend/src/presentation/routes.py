from flask import Blueprint, jsonify, request
from ..application.use_cases import DataUnavailable

FIELDS = ['title','company','location_std','url','salary_min_million','salary_max_million',
          'salary_effective_million','salary_value_source','matched_skills','missing_skills',
          'skill_coverage','ranking_score','status_checked_at']

def create_routes(service, health_check):
    bp = Blueprint('career', __name__, url_prefix='/api')

    @bp.get('/health')
    def health():
        return jsonify(status='ok', **health_check())

    @bp.get('/options')
    def options():
        return jsonify(service.options())

    @bp.post('/predict')
    def predict():
        result = service.predict(request.get_json(silent=True))
        result['jobs'] = [{key: row.get(key) for key in FIELDS} for row in result['jobs']]
        return jsonify(result)

    @bp.errorhandler(ValueError)
    def invalid(exc):
        return jsonify(error=str(exc)), 400

    @bp.errorhandler(DataUnavailable)
    def unavailable(exc):
        return jsonify(error=str(exc)), 503

    return bp
