import os
import sys
from pathlib import Path
from flask import Flask

try:
    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.triggers.cron import CronTrigger
except ImportError:
    BackgroundScheduler = None
    CronTrigger = None

# Đảm bảo import được module nội bộ
CURRENT_DIR = Path(__file__).resolve().parent
ROOT = CURRENT_DIR.parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))


def _load_env_file(env_path: Path):
    if not env_path.is_file():
        return
    try:
        for raw_line in env_path.read_text(encoding='utf-8').splitlines():
            line = raw_line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            key, val = line.split('=', 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = val
    except Exception:
        pass


try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / '.env', override=False)
    load_dotenv(CURRENT_DIR / '.env', override=False)
except ImportError:
    _load_env_file(ROOT / '.env')
    _load_env_file(CURRENT_DIR / '.env')

from src.infrastructure.csv_adapter import CsvStorageAdapter
from src.infrastructure.process_runner import ProcessRunner
from src.application.use_cases import PipelineApplicationService
from src.presentation.routes import create_pipeline_routes

# 1. Cấu hình các Pipeline
PIPELINES_CONFIG = {
    'itviet': {
        'title': 'ITviec Crawler',
        'raw_file': ROOT / 'Itviet' / 'itviet_raw.csv',
        'source_name': 'ITviec',
        'steps': [
            {'name': 'Bước 1: Thu thập link tuyển dụng ITviec', 'script': 'Itviet/01_itviec_link.py'},
            {'name': 'Bước 2: Tải HTML chi tiết ITviec', 'script': 'Itviet/02_itviec_download_details.py'},
            {'name': 'Bước 3: Parse dữ liệu HTML thành itviet_raw.csv', 'script': 'Itviet/03_itviec_parse_raw.py'},
        ]
    },
    'topcv': {
        'title': 'TopCV Crawler',
        'raw_file': ROOT / 'topcv' / 'topcv_raw.csv',
        'source_name': 'TopCV',
        'steps': [
            {'name': 'Bước 1: Quét danh sách link mới TopCV', 'script': 'topcv/01_topcv_link.py'},
            {'name': 'Bước 2: Kiểm tra và đồng bộ lịch sử link TopCV', 'script': 'topcv/01_topcv_check_links.py'},
            {'name': 'Bước 3: Tải HTML chi tiết TopCV', 'script': 'topcv/02_topcv_details.py'},
            {'name': 'Bước 4: Parse dữ liệu HTML thành topcv_raw.csv', 'script': 'topcv/03_topcv_parse_raw.py'},
        ]
    },
    'vnwork': {
        'title': 'VietnamWorks Crawler',
        'raw_file': ROOT / 'Vnwork' / 'vnwork_raw.csv',
        'source_name': 'VietnamWorks',
        'steps': [
            {'name': 'Bước 1: Đồng bộ link tuyển dụng VietnamWorks', 'script': 'Vnwork/01_sync_links.py'},
            {'name': 'Bước 2: Tải HTML chi tiết VietnamWorks', 'script': 'Vnwork/02_vnwork_details.py'},
            {'name': 'Bước 3: Parse dữ liệu HTML thành vnwork_raw.csv', 'script': 'Vnwork/03_vnwork_parse_raw.py'},
        ]
    },
    'preprocessing': {
        'title': 'Tiền xử lý & Hợp nhất Dữ liệu',
        'steps': [
            {'name': 'Gộp 3 nguồn raw và chuẩn hóa dữ liệu (jobs_clean.csv)', 'script': 'preprocessing_data/preprocessing_data.py'},
            {'name': 'Đồng bộ Registry và Tutorial GfG', 'script': 'learning_data/sync_after_jobs.py'},
        ]
    }
}

FILE_DEFINITIONS = [
    {'source': 'ITviec', 'label': 'Dữ liệu thô ITviec (itviet_raw.csv)', 'path': ROOT / 'Itviet' / 'itviet_raw.csv'},
    {'source': 'ITviec', 'label': 'Danh sách Link ITviec', 'path': ROOT / 'Itviet' / 'itviet_job_links.csv'},
    {'source': 'TopCV', 'label': 'Dữ liệu thô TopCV (topcv_raw.csv)', 'path': ROOT / 'topcv' / 'topcv_raw.csv'},
    {'source': 'TopCV', 'label': 'Danh sách Link TopCV', 'path': ROOT / 'topcv' / 'topcv_job_links.csv'},
    {'source': 'VietnamWorks', 'label': 'Dữ liệu thô VietnamWorks (vnwork_raw.csv)', 'path': ROOT / 'Vnwork' / 'vnwork_raw.csv'},
    {'source': 'VietnamWorks', 'label': 'Danh sách Link VietnamWorks', 'path': ROOT / 'Vnwork' / 'vnwork_job_links.csv'},
    {'source': 'Clean Data', 'label': 'Dữ liệu đã làm sạch (jobs_clean.csv)', 'path': ROOT / 'preprocessing_data' / 'output' / 'jobs_clean.csv'},
    {'source': 'Model Data', 'label': 'Dữ liệu huấn luyện (salary_train.csv)', 'path': ROOT / 'preprocessing_data' / 'output' / 'salary_train.csv'},
]


def create_app():
    # Dependency Injection (Clean Architecture Composition)
    csv_adapter = CsvStorageAdapter()
    process_runner = ProcessRunner()

    service = PipelineApplicationService(
        root_dir=ROOT,
        file_storage=csv_adapter,
        process_runner=process_runner,
        pipelines_config=PIPELINES_CONFIG
    )

    schedule_enabled = os.environ.get('SCHEDULE_ENABLED', 'true').lower() in ('true', '1', 'yes')
    schedule_hour = int(os.environ.get('SCHEDULE_HOUR', 2))
    schedule_minute = int(os.environ.get('SCHEDULE_MINUTE', 0))
    schedule_source = os.environ.get('SCHEDULE_SOURCE', 'all')

    if schedule_enabled:
        if BackgroundScheduler is None or CronTrigger is None:
            print("⚠️ [SCHEDULER] Thiếu thư viện APScheduler trong container; tạm bỏ qua cron cho đến khi rebuild image.")
        else:
            scheduler = BackgroundScheduler(timezone='Asia/Ho_Chi_Minh')

            def scheduled_job():
                ok, msg = service.start_pipeline(schedule_source)
                if not ok:
                    service.append_log(f'[SCHEDULER] Bỏ qua lịch chạy ({schedule_source}): {msg}')

            scheduler.add_job(
                scheduled_job,
                trigger=CronTrigger(hour=schedule_hour, minute=schedule_minute),
                id='crawler_pipeline_cron',
                replace_existing=True,
            )
            scheduler.start()
            print(f"⏰ [SCHEDULER] Đã bật lịch chạy '{schedule_source}' lúc {schedule_hour:02d}:{schedule_minute:02d} (Asia/Ho_Chi_Minh).")

    flask_app = Flask(__name__)
    flask_app.register_blueprint(
        create_pipeline_routes(service, FILE_DEFINITIONS)
    )
    return flask_app


app = create_app()

if __name__ == '__main__':
    host = os.environ.get('PIPELINE_HOST', '0.0.0.0')
    port = int(os.environ.get('PIPELINE_PORT', 8000))
    print(f"🚀 [CLEAN ARCHITECTURE] Crawler Pipeline Service đang lắng nghe tại {host}:{port}...")
    app.run(host=host, port=port, debug=False)