import os
import sys
import time
import json
import argparse
import subprocess
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUNTIME_DIR = ROOT / 'crawler_runtime'
RUNTIME_DIR.mkdir(parents=True, exist_ok=True)

STATE_FILE = RUNTIME_DIR / 'crawler_state.json'
LOG_FILE = RUNTIME_DIR / 'crawler_worker.log'
STOP_FLAG = RUNTIME_DIR / 'crawler_stop.flag'

PIPELINES = {
    'itviet': {
        'title': 'ITviec Crawler',
        'steps': [
            {'name': 'Bước 1: Thu thập link tuyển dụng ITviec', 'script': 'Itviet/01_itviec_link.py'},
            {'name': 'Bước 2: Tải HTML chi tiết ITviec', 'script': 'Itviet/02_itviec_download_details.py'},
            {'name': 'Bước 3: Parse dữ liệu HTML thành itviet_raw.csv', 'script': 'Itviet/03_itviec_parse_raw.py'},
        ]
    },
    'topcv': {
        'title': 'TopCV Crawler',
        'steps': [
            {'name': 'Bước 1: Quét danh sách link mới TopCV', 'script': 'topcv/01_topcv_link.py'},
            {'name': 'Bước 2: Kiểm tra và đồng bộ lịch sử link TopCV', 'script': 'topcv/01_topcv_check_links.py'},
            {'name': 'Bước 3: Tải HTML chi tiết TopCV', 'script': 'topcv/02_topcv_details.py'},
            {'name': 'Bước 4: Parse dữ liệu HTML thành topcv_raw.csv', 'script': 'topcv/03_topcv_parse_raw.py'},
        ]
    },
    'vnwork': {
        'title': 'VietnamWorks Crawler',
        'steps': [
            {'name': 'Bước 1: Đồng bộ link tuyển dụng VietnamWorks', 'script': 'Vnwork/01_sync_links.py'},
            {'name': 'Bước 2: Tải HTML chi tiết VietnamWorks', 'script': 'Vnwork/02_vnwork_details.py'},
            {'name': 'Bước 3: Parse dữ liệu HTML thành vnwork_raw.csv', 'script': 'Vnwork/03_vnwork_parse_raw.py'},
        ]
    },
    'preprocessing': {
        'title': 'Tiền xử lý & Hợp nhất Dữ liệu (Preprocessing)',
        'steps': [
            {'name': 'Gộp 3 nguồn raw và chuẩn hóa dữ liệu (jobs_clean.csv)', 'script': 'preprocessing_data/preprocessing_data.py'},
        ]
    }
}


def log_message(msg: str):
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    formatted = f'[{timestamp}] {msg}' if not msg.startswith('[') and not msg.startswith('=') and not msg.startswith('🚀') else msg
    print(formatted, flush=True)
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(formatted + '\n')


def update_state(data: dict):
    current = {}
    if STATE_FILE.exists():
        try:
            with open(STATE_FILE, 'r', encoding='utf-8') as f:
                current = json.load(f)
        except Exception:
            pass

    current.update(data)
    with open(STATE_FILE, 'w', encoding='utf-8') as f:
        json.dump(current, f, ensure_ascii=False, indent=2)


def main():
    parser = argparse.ArgumentParser(description='Independent Crawler Worker')
    parser.add_argument('--source', default='all', help='Source to crawl: itviet, topcv, vnwork, preprocessing, all')
    args = parser.parse_args()

    source = args.source
    steps_to_run = []
    if source == 'all':
        for s in ['itviet', 'topcv', 'vnwork', 'preprocessing']:
            for step in PIPELINES[s]['steps']:
                steps_to_run.append({**step, 'source_key': s})
    elif source in PIPELINES:
        for step in PIPELINES[source]['steps']:
            steps_to_run.append({**step, 'source_key': source})
    else:
        print(f'Nguồn {source} không hợp lệ.')
        sys.exit(1)

    # Xóa cờ stop nếu còn sót từ lần trước
    if STOP_FLAG.exists():
        try:
            STOP_FLAG.unlink()
        except Exception:
            pass

    # Xóa hoặc làm mới file log
    with open(LOG_FILE, 'w', encoding='utf-8') as f:
        f.write('')

    my_pid = os.getpid()
    start_time = datetime.now().strftime('%H:%M:%S %d/%m/%Y')

    update_state({
        'pid': my_pid,
        'is_running': True,
        'source': source,
        'status': 'running',
        'current_step_index': 0,
        'total_steps': len(steps_to_run),
        'current_step_name': steps_to_run[0]['name'] if steps_to_run else '',
        'started_at': start_time,
        'finished_at': None,
        'error_message': None,
    })

    python_exec = sys.executable or 'python'
    env = os.environ.copy()
    env['PYTHONUNBUFFERED'] = '1'
    env['PYTHONIOENCODING'] = 'utf-8'

    log_message('================================================================================')
    log_message(f'🚀 [WORKER ĐỘC LẬP - PID: {my_pid}] BẮT ĐẦU CHUỖI CRAWL DỮ LIỆU TUẦN TỰ ({len(steps_to_run)} BƯỚC)')
    log_message(f'Thời gian bắt đầu: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
    log_message(f'Python Interpreter: {python_exec}')
    log_message(f'Thư mục gốc: {ROOT}')
    log_message('================================================================================')

    for idx, step in enumerate(steps_to_run, start=1):
        if STOP_FLAG.exists():
            log_message('\n⚠️ Nhận tín hiệu dừng từ quản trị viên. Dừng worker.')
            update_state({
                'is_running': False,
                'status': 'stopped',
                'finished_at': datetime.now().strftime('%H:%M:%S %d/%m/%Y'),
            })
            if STOP_FLAG.exists():
                STOP_FLAG.unlink()
            return

        script_rel = step['script']
        script_full = ROOT / script_rel
        step_name = step['name']

        update_state({
            'current_step_index': idx,
            'current_step_name': step_name,
        })

        log_message(f'\n▶ [{idx}/{len(steps_to_run)}] ĐANG THỰC HIỆN: {step_name}')
        log_message(f'  Script: {script_rel}')

        if not script_full.exists():
            err = f'Không tìm thấy file script: {script_full}'
            log_message(f'❌ [LỖI]: {err}')
            update_state({
                'is_running': False,
                'status': 'error',
                'error_message': err,
                'finished_at': datetime.now().strftime('%H:%M:%S %d/%m/%Y'),
            })
            return

        working_dir = script_full.parent

        try:
            proc = subprocess.Popen(
                [python_exec, str(script_full)],
                cwd=str(working_dir),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                encoding='utf-8',
                errors='replace',
                env=env
            )

            # Đọc log realtime
            for line in proc.stdout:
                clean_line = line.rstrip('\r\n')
                if clean_line:
                    log_message(clean_line)

                if STOP_FLAG.exists():
                    log_message('\n⚠️ Nhận yêu cầu dừng. Đang chấm dứt tiến trình cào...')
                    try:
                        subprocess.call(['taskkill', '/F', '/T', '/PID', str(proc.pid)],
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    except Exception:
                        proc.terminate()
                    break

            proc.wait()
            exit_code = proc.returncode

            if STOP_FLAG.exists():
                log_message(f'⚠️ Bước [{idx}/{len(steps_to_run)}] đã bị hủy.')
                update_state({
                    'is_running': False,
                    'status': 'stopped',
                    'finished_at': datetime.now().strftime('%H:%M:%S %d/%m/%Y'),
                })
                if STOP_FLAG.exists():
                    STOP_FLAG.unlink()
                return

            if exit_code != 0:
                err = f'Script {script_rel} kết thúc với mã lỗi {exit_code}.'
                log_message(f'❌ {err}')
                update_state({
                    'is_running': False,
                    'status': 'error',
                    'error_message': err,
                    'finished_at': datetime.now().strftime('%H:%M:%S %d/%m/%Y'),
                })
                return

            log_message(f'✔ HOÀN THÀNH BƯỚC [{idx}/{len(steps_to_run)}]: {step_name}')

        except Exception as e:
            err = f'Lỗi khi thực thi {script_rel}: {str(e)}'
            log_message(f'❌ [EXCEPTION]: {err}')
            update_state({
                'is_running': False,
                'status': 'error',
                'error_message': err,
                'finished_at': datetime.now().strftime('%H:%M:%S %d/%m/%Y'),
            })
            return

    # Hoàn thành tất cả các bước
    log_message('\n🎉🎉🎉 TOÀN BỘ CÁC BƯỚC CRAWL ĐÃ HOÀN THÀNH THÀNH CÔNG!')
    log_message(f'Thời gian kết thúc: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')

    update_state({
        'is_running': False,
        'status': 'success',
        'finished_at': datetime.now().strftime('%H:%M:%S %d/%m/%Y'),
    })


if __name__ == '__main__':
    main()

