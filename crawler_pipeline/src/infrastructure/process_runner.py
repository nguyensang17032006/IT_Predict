import os
import signal
import sys
import subprocess
import threading
from pathlib import Path
from typing import Callable, Optional


class ProcessRunner:
    """Quản lý việc thực thi các script Python trong subprocess."""

    def __init__(self):
        self._lock = threading.Lock()
        self._current_proc: Optional[subprocess.Popen] = None

    def execute_script(self, script_path: Path, cwd: Path, on_line_output: Callable[[str], None], is_stop_requested: Callable[[], bool]) -> int:
        python_exec = sys.executable or 'python'
        env = os.environ.copy()
        env['PYTHONUNBUFFERED'] = '1'
        env['PYTHONDONTWRITEBYTECODE'] = '1'
        env['PYTHONIOENCODING'] = 'utf-8'

        popen_kwargs = dict(
            cwd=str(cwd),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            encoding='utf-8',
            errors='replace',
            env=env,
        )
        if sys.platform == 'win32':
            popen_kwargs['creationflags'] = getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0)
        else:
            popen_kwargs['start_new_session'] = True

        proc = subprocess.Popen([python_exec, str(script_path)], **popen_kwargs)
        with self._lock:
            self._current_proc = proc

        try:
            if proc.stdout is not None:
                for line in proc.stdout:
                    clean_line = line.rstrip('\r\n')
                    if clean_line:
                        on_line_output(clean_line)

                    if is_stop_requested():
                        self.kill_current_process()
                        break

            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.kill_current_process()
                try:
                    proc.wait(timeout=3)
                except Exception:
                    pass
            return proc.returncode if proc.returncode is not None else -1
        except Exception:
            self.kill_current_process()
            return -1
        finally:
            if proc.stdout is not None:
                try:
                    proc.stdout.close()
                except Exception:
                    pass
            with self._lock:
                if self._current_proc is proc:
                    self._current_proc = None

    def kill_current_process(self):
        with self._lock:
            proc = self._current_proc

        if proc is None or proc.poll() is not None:
            return

        try:
            if sys.platform == 'win32':
                try:
                    subprocess.call(
                        ['taskkill', '/F', '/T', '/PID', str(proc.pid)],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=5,
                    )
                except Exception:
                    proc.kill()
            else:
                try:
                    pgid = os.getpgid(proc.pid)
                    os.killpg(pgid, signal.SIGTERM)
                    try:
                        proc.wait(timeout=1)
                    except subprocess.TimeoutExpired:
                        os.killpg(pgid, signal.SIGKILL)
                except Exception:
                    try:
                        proc.terminate()
                        proc.kill()
                    except Exception:
                        pass
        except Exception:
            pass
        finally:
            if proc.stdout is not None:
                try:
                    proc.stdout.close()
                except Exception:
                    pass
