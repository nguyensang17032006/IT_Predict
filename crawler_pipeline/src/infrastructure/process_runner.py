import os
import sys
import subprocess
from pathlib import Path
from typing import Callable, Optional


class ProcessRunner:
    """Quản lý việc thực thi các script Python trong subprocess."""

    def __init__(self):
        self._current_proc: Optional[subprocess.Popen] = None

    def execute_script(self, script_path: Path, cwd: Path, on_line_output: Callable[[str], None], is_stop_requested: Callable[[], bool]) -> int:
        python_exec = sys.executable or 'python'
        env = os.environ.copy()
        env['PYTHONUNBUFFERED'] = '1'
        env['PYTHONIOENCODING'] = 'utf-8'

        proc = subprocess.Popen(
            [python_exec, str(script_path)],
            cwd=str(cwd),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            encoding='utf-8',
            errors='replace',
            env=env
        )
        self._current_proc = proc

        try:
            for line in proc.stdout:
                clean_line = line.rstrip('\r\n')
                if clean_line:
                    on_line_output(clean_line)

                if is_stop_requested():
                    self.kill_current_process()
                    break

            proc.wait()
            return proc.returncode
        finally:
            self._current_proc = None

    def kill_current_process(self):
        if self._current_proc and self._current_proc.poll() is None:
            try:
                subprocess.call(['taskkill', '/F', '/T', '/PID', str(self._current_proc.pid)],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                try:
                    self._current_proc.terminate()
                except Exception:
                    pass

