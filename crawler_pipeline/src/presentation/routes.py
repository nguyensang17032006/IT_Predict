from flask import Blueprint, jsonify, request
from ..application.use_cases import PipelineApplicationService


def create_pipeline_routes(service: PipelineApplicationService, file_definitions):
    bp = Blueprint('pipeline', __name__)

    @bp.get('/pipeline/status')
    def get_status():
        return jsonify(service.get_status())

    @bp.post('/pipeline/start')
    def start_pipeline():
        body = request.get_json(silent=True) or {}
        source = body.get('source', 'all')
        success, message = service.start_pipeline(source)
        if not success:
            return jsonify({'success': False, 'error': message}), 400
        return jsonify({'success': True, 'message': message})

    @bp.post('/pipeline/stop')
    def stop_pipeline():
        success, message = service.stop_pipeline()
        if not success:
            return jsonify({'success': False, 'error': message}), 400
        return jsonify({'success': True, 'message': message})

    @bp.get('/pipeline/files')
    def get_files():
        files = service.get_files_metadata(file_definitions)
        return jsonify({'files': files})

    return bp
