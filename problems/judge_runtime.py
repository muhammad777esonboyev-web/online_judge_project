"""Temporary process controls shared by the judge implementations."""

import os
import signal
import subprocess
import tempfile
import threading
import time
from functools import wraps

MAX_OUTPUT_BYTES = 64 * 1024
MAX_PARALLEL_JUDGES = 2
ALLOWED_ENVIRONMENT_NAMES = {'PATH', 'LANG', 'LC_ALL', 'SYSTEMROOT', 'WINDIR', 'PATHEXT', 'COMSPEC'}


class FileSemaphore:
    """A small cross-process semaphore; file locks release on process exit."""

    def __init__(self, slots):
        self.paths = [os.path.join(tempfile_dir(), f'online-judge-slot-{index}.lock') for index in range(slots)]
        self.local = threading.local()
        self.local_semaphore = threading.BoundedSemaphore(slots)

    def acquire(self):
        self.local_semaphore.acquire()
        while True:
            for path in self.paths:
                handle = open(path, 'a+b')
                handle.seek(0)
                if os.name == 'nt':
                    import msvcrt
                    if os.path.getsize(path) == 0:
                        handle.write(b'0')
                        handle.flush()
                    handle.seek(0)
                    try:
                        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                    except OSError:
                        handle.close()
                        continue
                else:
                    import fcntl
                    try:
                        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    except OSError:
                        handle.close()
                        continue
                self.local.handle = handle
                return
            time.sleep(0.05)

    def release(self):
        handle = getattr(self.local, 'handle', None)
        if handle is None:
            return
        if os.name == 'nt':
            import msvcrt
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        handle.close()
        self.local.handle = None
        self.local_semaphore.release()

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.release()


def tempfile_dir():
    return tempfile.gettempdir()


JUDGE_SLOTS = FileSemaphore(MAX_PARALLEL_JUDGES)


def judge_slot(function):
    @wraps(function)
    def wrapped(*args, **kwargs):
        with JUDGE_SLOTS:
            return function(*args, **kwargs)
    return wrapped


def minimal_environment(source=None):
    """Return runtime variables only, excluding application secrets."""
    source = os.environ if source is None else source
    env = {name: source[name] for name in ALLOWED_ENVIRONMENT_NAMES if source.get(name)}
    temp_dir = source.get('TEMP') or source.get('TMP') or os.path.abspath(source.get('TMPDIR', '/tmp'))
    env.update({'TEMP': temp_dir, 'TMP': temp_dir, 'TMPDIR': temp_dir})
    env.update({
        'PYTHONPATH': '',
        'PYTHONNOUSERSITE': '1',
        'PYTHONDONTWRITEBYTECODE': '1',
    })
    return env


def _read_bounded(stream, chunks, max_bytes):
    remaining = max_bytes
    while True:
        data = stream.read(8192)
        if not data:
            break
        if remaining > 0:
            piece = data[:remaining]
            chunks.append(piece)
            remaining -= len(piece)


def _kill_process_tree(process):
    if os.name == 'nt':
        try:
            subprocess.run(
                ['taskkill', '/PID', str(process.pid), '/T', '/F'],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
                env=minimal_environment(),
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            if process.poll() is None:
                process.kill()
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    if process.poll() is None:
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def run_bounded_process(command, *, input_text='', timeout, cwd, env=None):
    """Run a command with bounded captured output and process-tree timeout cleanup."""
    process_env = minimal_environment(env)
    popen_options = {}
    if os.name == 'nt':
        popen_options['creationflags'] = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
    else:
        popen_options['start_new_session'] = True

    process = subprocess.Popen(
        command,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=cwd,
        env=process_env,
        **popen_options,
    )
    stdout_chunks = []
    stderr_chunks = []
    stdout_reader = threading.Thread(target=_read_bounded, args=(process.stdout, stdout_chunks, MAX_OUTPUT_BYTES), daemon=True)
    stderr_reader = threading.Thread(target=_read_bounded, args=(process.stderr, stderr_chunks, MAX_OUTPUT_BYTES), daemon=True)
    stdout_reader.start()
    stderr_reader.start()

    def write_input():
        try:
            process.stdin.write((input_text or '').encode('utf-8'))
            process.stdin.flush()
        except (BrokenPipeError, OSError):
            pass
        finally:
            try:
                process.stdin.close()
            except OSError:
                pass

    stdin_writer = threading.Thread(target=write_input, daemon=True)
    stdin_writer.start()
    timed_out = False
    try:
        process.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        _kill_process_tree(process)

    stdin_writer.join(timeout=1)
    stdout_reader.join(timeout=timeout)
    stderr_reader.join(timeout=timeout)
    if stdout_reader.is_alive() or stderr_reader.is_alive():
        timed_out = True
        _kill_process_tree(process)
        stdout_reader.join(timeout=2)
        stderr_reader.join(timeout=2)
    stdout = b''.join(stdout_chunks).decode('utf-8', errors='ignore')
    stderr = b''.join(stderr_chunks).decode('utf-8', errors='ignore')
    return process.returncode, stdout, stderr, timed_out
