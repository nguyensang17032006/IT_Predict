from flask import Blueprint, jsonify, request
from ..application.use_cases import PipelineApplicationService


def create_pipeline_routes(service: PipelineApplicationService, file_definitions):
    bp = Blueprint('pipeline', __name__)

    @bp.get('/pipeline/status')
    def get_status():
        try:
            return jsonify(service.get_status())
        except Exception as exc:
            return jsonify({'success': False, 'is_running': False, 'status': 'error', 'error': str(exc)}), 500

    @bp.post('/pipeline/start')
    def start_pipeline():
        try:
            body = request.get_json(silent=True) or {}
            source = body.get('source', 'all')
            success, message = service.start_pipeline(source)
            if not success:
                return jsonify({'success': False, 'error': message}), 400
            return jsonify({'success': True, 'message': message})
        except Exception as exc:
            return jsonify({'success': False, 'error': f'Lỗi khởi chạy pipeline: {str(exc)}'}), 500

    @bp.post('/pipeline/stop')
    def stop_pipeline():
        try:
            success, message = service.stop_pipeline()
            if not success:
                return jsonify({'success': False, 'is_running': False, 'error': message}), 400
            return jsonify({'success': True, 'is_running': False, 'status': 'stopped', 'message': message})
        except Exception as exc:
            return jsonify({'success': False, 'is_running': False, 'error': f'Lỗi khi dừng pipeline: {str(exc)}'}), 500

    @bp.get('/pipeline/files')
    def get_files():
        try:
            files = service.get_files_metadata(file_definitions)
            return jsonify({'files': files})
        except Exception as exc:
            return jsonify({'success': False, 'files': [], 'error': str(exc)}), 500

    @bp.errorhandler(Exception)
    def handle_unexpected_error(exc):
        return jsonify({'success': False, 'error': f'Lỗi nội bộ Pipeline Service: {str(exc)}'}), 500

    return bp
