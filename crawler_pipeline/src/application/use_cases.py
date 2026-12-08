import threading
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Tuple, List

from ..domain.entities import PipelineStep
from ..domain.repositories import IFileStorage
from ..infrastructure.process_runner import ProcessRunner


class PipelineApplicationService:
    """Use Cases điều phối toàn bộ vòng đời của Pipeline cào dữ liệu và lưu trữ file CSV."""

    def __init__(
        self,
        root_dir: Path,
        file_storage: IFileStorage,
        process_runner: ProcessRunner,
        pipelines_config: Dict[str, Any]
    ):
        self.root_dir = root_dir
        self.file_storage = file_storage
        self.process_runner = process_runner
        self.pipelines_config = pipelines_config

        self._lock = threading.Lock()
        self._thread: threading.Thread = None
        self._stop_requested = False
        self._run_id = 0
        self._logs: List[str] = []
        self._max_logs = 3000
        self._state = {
            'is_running': False,
            'source': None,
            'status': 'idle',
            'current_step_index': 0,
            'total_steps': 0,
            'current_step_name': '',
            'started_at': None,
            'finished_at': None,
            'error_message': None,
        }

    def append_log(self, msg: str):
        with self._lock:
            self._logs.append(msg)
            if len(self._logs) > self._max_logs:
                self._logs = self._logs[-self._max_logs:]

    def get_status(self) -> Dict[str, Any]:
        with self._lock:
            return {
                **self._state,
                'logs': list(self._logs[-300:]),
                'total_log_count': len(self._logs)
            }

    def start_pipeline(self, source: str) -> Tuple[bool, str]:
        with self._lock:
            if self._state['is_running']:
                return False, 'Pipeline đang hoạt động, vui lòng đợi đợt cào kết thúc.'

            steps: List[PipelineStep] = []
            if source == 'all':
                for s in ['itviet', 'topcv', 'vnwork', 'preprocessing']:
                    for step_dict in self.pipelines_config[s]['steps']:
                        steps.append(PipelineStep(
                            name=step_dict['name'],
                            script=step_dict['script'],
                            source_key=s
                        ))
            elif source in self.pipelines_config:
                for step_dict in self.pipelines_config[source]['steps']:
                    steps.append(PipelineStep(
                        name=step_dict['name'],
                        script=step_dict['script'],
                        source_key=source
                    ))
            else:
                return False, f'Nguồn {source} không hợp lệ.'

            self._stop_requested = False
            self._run_id += 1
            run_id = self._run_id
            self._logs.clear()
            self._state = {
                'is_running': True,
                'source': source,
                'status': 'running',
                'current_step_index': 0,
                'total_steps': len(steps),
                'current_step_name': steps[0].name if steps else '',
                'started_at': datetime.now().strftime('%H:%M:%S %d/%m/%Y'),
                'finished_at': None,
                'error_message': None,
            }

            self._thread = threading.Thread(
                target=self._run_worker,
                args=(steps, run_id),
                daemon=True
            )
            self._thread.start()
            return True, f'Đã kích hoạt pipeline {source} thành công.'

    def stop_pipeline(self) -> Tuple[bool, str]:
        with self._lock:
            if not self._state['is_running']:
                return False, 'Không có tiến trình nào đang chạy.'

            self._stop_requested = True
            self._state['status'] = 'stopped'
            self._state['is_running'] = False
            self._state['finished_at'] = datetime.now().strftime('%H:%M:%S %d/%m/%Y')

        try:
            self.process_runner.kill_current_process()
        except Exception as exc:
            self.append_log(f'[WARNING] Lỗi khi ngắt tiến trình con: {exc}')

        self.append_log('[STOPPED] Quản trị viên đã yêu cầu dừng Pipeline.')
        return True, 'Đã gửi lệnh dừng tiến trình.'

    def _run_worker(self, steps: List[PipelineStep], run_id: int):
        self.append_log('================================================================================')
        self.append_log(f'🚀 [CLEAN ARCHITECTURE PIPELINE] BẮT ĐẦU CRAWL & XỬ LÝ CSV ({len(steps)} BƯỚC)')
        self.append_log(f'Bắt đầu: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
        self.append_log('================================================================================')

        try:
            for idx, step in enumerate(steps, start=1):
                with self._lock:
                    if self._stop_requested or self._run_id != run_id:
                        break
                    self._state['current_step_index'] = idx
                    self._state['current_step_name'] = step.name

                script_full = self.root_dir / step.script
                self.append_log(f'\n▶ [{idx}/{len(steps)}] ĐANG THỰC HIỆN: {step.name}')

                if not script_full.exists():
                    err = f'Không tìm thấy file: {script_full}'
                    self.append_log(f'❌ [LỖI]: {err}')
                    self._terminate_error(err, run_id)
                    return

                return_code = self.process_runner.execute_script(
                    script_path=script_full,
                    cwd=script_full.parent,
                    on_line_output=self.append_log,
                    is_stop_requested=lambda: self._stop_requested or self._run_id != run_id
                )

                with self._lock:
                    stopped = self._stop_requested or self._run_id != run_id

                if stopped:
                    self.append_log(f'⚠️ Bước [{idx}/{len(steps)}] đã bị hủy bỏ.')
                    break

                if return_code != 0:
                    err = f'Script {step.script} thất bại với mã lỗi {return_code}.'
                    self.append_log(f'❌ {err}')
                    self._terminate_error(err, run_id)
                    return

                self.append_log(f'✔ HOÀN THÀNH BƯỚC [{idx}/{len(steps)}]: {step.name}')

            with self._lock:
                if not self._stop_requested and self._run_id == run_id:
                    self._state['status'] = 'success'
                    self._state['is_running'] = False
                    self._state['finished_at'] = datetime.now().strftime('%H:%M:%S %d/%m/%Y')
                    self.append_log('\n🎉🎉🎉 TOÀN BỘ CÁC BƯỚC ĐÃ HOÀN TẤT VÀ LƯU VÀO FILE CSV THÀNH CÔNG!')
        except Exception as exc:
            err = f'Lỗi không mong muốn trong pipeline worker: {exc}'
            self.append_log(f'❌ [EXCEPTION]: {err}')
            self._terminate_error(err, run_id)

    def _terminate_error(self, err_msg: str, run_id: int = None):
        with self._lock:
            if run_id is not None and (self._run_id != run_id or self._stop_requested):
                return
            self._state['status'] = 'error'
            self._state['is_running'] = False
            self._state['error_message'] = err_msg
            self._state['finished_at'] = datetime.now().strftime('%H:%M:%S %d/%m/%Y')

    def get_files_metadata(self, file_definitions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        result = []
        for item in file_definitions:
            p: Path = item['path']
            exists, size_str, rows, last_mod = self.file_storage.get_file_metadata(p)
            result.append({
                'source': item['source'],
                'label': item['label'],
                'file_name': p.name,
                'exists': exists,
                'size': size_str,
                'rows': rows,
                'last_modified': last_mod
            })
        return result
