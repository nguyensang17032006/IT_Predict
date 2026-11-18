import os
import sys
import csv
import json
import subprocess
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUNTIME_DIR = ROOT / 'crawler_runtime'
RUNTIME_DIR.mkdir(parents=True, exist_ok=True)

STATE_FILE = RUNTIME_DIR / 'crawler_state.json'
LOG_FILE = RUNTIME_DIR / 'crawler_worker.log'
STOP_FLAG = RUNTIME_DIR / 'crawler_stop.flag'
WORKER_SCRIPT = ROOT / 'backend' / 'src' / 'infrastructure' / 'crawler_worker.py'


def is_pid_running(pid):
    """Kiểm tra xem tiến trình với PID có đang chạy trên Windows không."""
    if not pid or pid <= 0:
        return False
    try:
        out = subprocess.check_output(
            ['tasklist', '/FI', f'PID eq {pid}'],
            text=True,
            stderr=subprocess.DEVNULL
        )
        return str(pid) in out
    except Exception:
        return False


class CrawlerRunner:
    """Quản lý giao tiếp với Worker Crawler chạy độc lập ngoài luồng ứng dụng web."""

    def get_status(self):
        default_state = {
            'is_running': False,
            'source': None,
            'status': 'idle',
            'current_step_index': 0,
            'total_steps': 0,
            'current_step_name': '',
            'started_at': None,
            'finished_at': None,
            'error_message': None,
            'logs': [],
        }

        if STATE_FILE.exists():
            try:
                with open(STATE_FILE, 'r', encoding='utf-8') as f:
                    state = json.load(f)
                    default_state.update(state)
            except Exception:
                pass

        # Kiểm tra nếu state bảo is_running nhưng tiến trình PID đã chết thực tế
        pid = default_state.get('pid')
        if default_state.get('is_running') and pid:
            if not is_pid_running(pid):
                default_state['is_running'] = False
                if default_state.get('status') == 'running':
                    default_state['status'] = 'stopped'
                # Lưu lại state chuẩn
                try:
                    with open(STATE_FILE, 'w', encoding='utf-8') as f:
                        json.dump(default_state, f, ensure_ascii=False, indent=2)
                except Exception:
                    pass

        # Đọc 250 dòng log mới nhất từ file log
        logs = []
        if LOG_FILE.exists():
            try:
                with open(LOG_FILE, 'r', encoding='utf-8', errors='replace') as f:
                    lines = f.readlines()
                    logs = [line.rstrip('\r\n') for line in lines[-250:]]
            except Exception:
                pass

        default_state['logs'] = logs
        return default_state

    def start(self, source: str):
        status = self.get_status()
        if status.get('is_running'):
            return False, 'Tiến trình crawler đang chạy trong luồng riêng. Vui lòng đợi hoặc bấm dừng trước khi khởi chạy đợt mới.'

        # Xóa file stop flag nếu có
        if STOP_FLAG.exists():
            try:
                STOP_FLAG.unlink()
            except Exception:
                pass

        python_exec = sys.executable or 'python'
        cmd = [python_exec, str(WORKER_SCRIPT), '--source', source]

        try:
            # Khởi chạy Worker tách biệt hoàn toàn (Detached Background Process trên Windows)
            # CREATE_NEW_PROCESS_GROUP = 0x00000200
            # DETACHED_PROCESS = 0x00000008
            flags = 0
            if sys.platform == 'win32':
                flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS

            subprocess.Popen(
                cmd,
                cwd=str(ROOT),
                creationflags=flags,
                close_fds=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )

            return True, 'Đã tách luồng và khởi động worker crawl độc lập thành công.'
        except Exception as e:
            return False, f'Lỗi khi khởi chạy worker crawler: {str(e)}'

    def stop(self):
        status = self.get_status()
        if not status.get('is_running'):
            return False, 'Hiện tại không có crawler nào đang chạy.'

        # 1. Tạo file cờ stop để worker tự dọn dẹp
        try:
            STOP_FLAG.write_text('stop', encoding='utf-8')
        except Exception:
            pass

        # 2. Đồng thời taskkill cây tiến trình nếu có PID
        pid = status.get('pid')
        if pid and is_pid_running(pid):
            try:
                subprocess.call(
                    ['taskkill', '/F', '/T', '/PID', str(pid)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
            except Exception:
                pass

        # 3. Cập nhật trạng thái
        status['is_running'] = False
        status['status'] = 'stopped'
        status['finished_at'] = datetime.now().strftime('%H:%M:%S %d/%m/%Y')
        try:
            with open(STATE_FILE, 'w', encoding='utf-8') as f:
                json.dump(status, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

        return True, 'Đã gửi tín hiệu dừng tới worker crawler.'


def count_csv_records(file_path: Path) -> int:
    """Đếm số bản ghi tin tuyển dụng thực tế theo cột ID (job_id / job_uid)."""
    try:
        with open(file_path, mode='r', encoding='utf-8-sig', errors='ignore') as f:
            reader = csv.reader(f)
            header = next(reader, None)
            if not header:
                return 0

            id_idx = 0
            for idx, col in enumerate(header):
                if col.strip().lower() in ('job_id', 'job_uid', 'id'):
                    id_idx = idx
                    break

            count = 0
            for row in reader:
                if row and len(row) > id_idx and row[id_idx].strip():
                    count += 1
            return count
    except Exception:
        return 0


def get_files_summary():
    """Lấy thông tin số lượng tin tuyển dụng, dung lượng và thời gian cập nhật của các file raw và clean."""
    files_to_check = [
        {'source': 'ITviec', 'label': 'Dữ liệu thô ITviec (itviet_raw.csv)', 'path': ROOT / 'Itviet' / 'itviet_raw.csv'},
        {'source': 'ITviec', 'label': 'Danh sách Link ITviec', 'path': ROOT / 'Itviet' / 'itviet_job_links.csv'},
        {'source': 'TopCV', 'label': 'Dữ liệu thô TopCV (topcv_raw.csv)', 'path': ROOT / 'topcv' / 'topcv_raw.csv'},
        {'source': 'TopCV', 'label': 'Danh sách Link TopCV', 'path': ROOT / 'topcv' / 'topcv_job_links.csv'},
        {'source': 'VietnamWorks', 'label': 'Dữ liệu thô VietnamWorks (vnwork_raw.csv)', 'path': ROOT / 'Vnwork' / 'vnwork_raw.csv'},
        {'source': 'VietnamWorks', 'label': 'Danh sách Link VietnamWorks', 'path': ROOT / 'Vnwork' / 'vnwork_job_links.csv'},
        {'source': 'Clean Data', 'label': 'Dữ liệu đã làm sạch (jobs_clean.csv)', 'path': ROOT / 'preprocessing_data' / 'output' / 'jobs_clean.csv'},
        {'source': 'Model Data', 'label': 'Dữ liệu huấn luyện (salary_train.csv)', 'path': ROOT / 'preprocessing_data' / 'output' / 'salary_train.csv'},
    ]

    result = []
    for item in files_to_check:
        p: Path = item['path']
        exists = p.is_file()
        size_str = '0 KB'
        records_count = 0
        last_modified = 'Chưa có'

        if exists:
            try:
                stat = p.stat()
                size_bytes = stat.st_size
                if size_bytes >= 1024 * 1024:
                    size_str = f"{size_bytes / (1024 * 1024):.2f} MB"
                else:
                    size_str = f"{size_bytes / 1024:.1f} KB"

                last_modified = datetime.fromtimestamp(stat.st_mtime).strftime('%d/%m/%Y %H:%M:%S')
                records_count = count_csv_records(p)
            except Exception:
                pass

        result.append({
            'source': item['source'],
            'label': item['label'],
            'file_name': p.name,
            'exists': exists,
            'size': size_str,
            'rows': records_count,
            'last_modified': last_modified
        })

    return result

# Singleton instance
crawler_manager = CrawlerRunner()
