import json
import os
import requests
from flask import Blueprint, jsonify, request
from ..application.use_cases import DataUnavailable

PIPELINE_URL = os.environ.get('PIPELINE_URL', 'http://127.0.0.1:8000')

FIELDS = ['title','company','location_std','url','salary_min_million','salary_max_million',
          'salary_effective_million','salary_value_source','matched_skills','missing_skills',
          'skill_coverage','ranking_score','status_checked_at']


def _safe_parse_json_response(res):
    """Kiểm tra response không rỗng và đúng định dạng JSON trước khi parse."""
    raw_text = (res.text or '').strip()
    if not raw_text:
        if 200 <= res.status_code < 300:
            return {
                'success': False,
                'is_running': False,
                'error': f'Pipeline Service trả về phản hồi rỗng (HTTP {res.status_code}).',
            }, 502
        return {
            'success': False,
            'is_running': False,
            'error': f'Pipeline Service lỗi HTTP {res.status_code} với nội dung rỗng.',
        }, res.status_code

    try:
        payload = json.loads(raw_text)
    except (ValueError, TypeError):
        return {
            'success': False,
            'is_running': False,
            'error': f'Pipeline Service trả về dữ liệu không phải JSON hợp lệ (HTTP {res.status_code}).',
        }, (502 if res.status_code < 400 else res.status_code)

    if not isinstance(payload, dict):
        payload = {'success': 200 <= res.status_code < 300, 'data': payload}
    return payload, res.status_code


def proxy_pipeline(path, method='GET', json_data=None):
    """Chuyển tiếp request sang Pipeline Service độc lập (cổng 8000)."""
    target = f"{PIPELINE_URL.rstrip('/')}{path}"
    try:
        if method == 'GET':
            res = requests.get(target, timeout=4)
        else:
            res = requests.post(target, json=json_data, timeout=8)
        payload, status_code = _safe_parse_json_response(res)
        return jsonify(payload), status_code
    except requests.exceptions.ConnectionError:
        return jsonify({
            'success': False,
            'is_running': False,
            'status': 'offline',
            'error': 'Dịch vụ Crawler Pipeline (cổng 8000) hiện chưa được bật. Vui lòng chạy lệnh: python crawler_pipeline/service.py',
            'logs': ['[HỆ THỐNG] Dịch vụ Crawler Pipeline (cổng 8000) chưa được bật. Hãy khởi chạy service bằng lệnh: python crawler_pipeline/service.py']
        }), 503
    except requests.exceptions.Timeout:
        return jsonify({
            'success': False,
            'error': 'Yêu cầu tới Dịch vụ Crawler Pipeline (cổng 8000) bị quá thời gian chờ.'
        }), 504
    except requests.exceptions.RequestException as e:
        return jsonify({'success': False, 'error': f'Lỗi giao tiếp Pipeline Service: {str(e)}'}), 502
    except Exception as e:
        return jsonify({'success': False, 'error': f'Lỗi nội bộ khi gọi Pipeline: {str(e)}'}), 500


def create_routes(service, health_check):
    bp = Blueprint('career', __name__, url_prefix='/api')

    @bp.get('/health')
    def health():
        return jsonify(status='ok', **health_check())

    @bp.get('/options')
    def options():
        return jsonify(service.options())

    @bp.post('/cv/parse')
    def parse_cv():
        from ..domain.cv_parser import read_cv, extract_profile
        return jsonify(profile=extract_profile(read_cv(request.files.get('cv')), service.options()))

    @bp.post('/predict')
    def predict():
        result = service.predict(request.get_json(silent=True))
        result['jobs'] = [{key: row.get(key) for key in FIELDS} for row in result['jobs']]
        return jsonify(result)

    # =========================================================================
    # ADMIN GATEWAY: Chuyển tiếp sang Crawler Pipeline Service (Port 8000)
    # =========================================================================

    @bp.get('/admin/crawler/status')
    def admin_crawler_status():
        """Lấy trạng thái từ Pipeline Service độc lập."""
        return proxy_pipeline('/pipeline/status', method='GET')

    @bp.post('/admin/crawler/start')
    def admin_crawler_start():
        """Gửi lệnh bắt đầu pipeline sang Pipeline Service."""
        body = request.get_json(silent=True) or {}
        return proxy_pipeline('/pipeline/start', method='POST', json_data=body)

    @bp.post('/admin/crawler/stop')
    def admin_crawler_stop():
        """Gửi lệnh dừng pipeline sang Pipeline Service."""
        return proxy_pipeline('/pipeline/stop', method='POST')

    @bp.get('/admin/crawler/files')
    def admin_crawler_files():
        """Lấy danh sách file từ Pipeline Service."""
        return proxy_pipeline('/pipeline/files', method='GET')

    @bp.errorhandler(ValueError)
    def invalid(exc):
        return jsonify(error=str(exc)), 400

    @bp.errorhandler(DataUnavailable)
    def unavailable(exc):
        return jsonify(error=str(exc)), 503

    @bp.errorhandler(Exception)
    def handle_unexpected_error(exc):
        return jsonify(success=False, error=f'Lỗi máy chủ backend: {str(exc)}'), 500

    return bp
