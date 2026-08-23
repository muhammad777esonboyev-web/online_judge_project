import os
import subprocess
import sys
import tempfile
import time
import uuid

from django.core.exceptions import ValidationError

from .security import validate_code_for_sandbox


def run_code(language, code, input_data, time_limit):
    timeout_sec = (time_limit / 1000.0) if time_limit else 2.0
    exec_time_ms = 0
    memory_kb = 0

    try:
        validate_code_for_sandbox(language, code)
    except ValidationError as exc:
        return 'Xavfsizlik xatosi', str(exc), 0, 0

    if str(language or '').strip().lower() == 'python':
        try:
            start_time = time.perf_counter()
            env = os.environ.copy()
            env['PYTHONPATH'] = ''
            env['PYTHONNOUSERSITE'] = '1'
            env['PYTHONDONTWRITEBYTECODE'] = '1'
            env['HOME'] = tempfile.gettempdir()
            env['TMPDIR'] = tempfile.gettempdir()
            env['TEMP'] = tempfile.gettempdir()
            env['TMP'] = tempfile.gettempdir()

            process = subprocess.Popen(
                [sys.executable, '-I', '-S', '-B', '-c', code],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=env,
                cwd=tempfile.gettempdir(),
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
            )
            stdout, stderr = process.communicate(input=input_data, timeout=timeout_sec)

            end_time = time.perf_counter()
            exec_time_ms = int((end_time - start_time) * 1000)
            memory_kb = 4096

            if process.returncode != 0:
                return 'Bajarilishda xatolik', stderr.strip() or 'Python kodini ishlatishda xatolik yuz berdi.', exec_time_ms, memory_kb
            return 'Success', stdout.strip(), exec_time_ms, memory_kb
        except subprocess.TimeoutExpired:
            if 'process' in locals():
                process.kill()
            return 'Vaqt cheklovi', 'Vaqt cheklovi: kod cheklangan vaqtda tugamadi.', int(timeout_sec * 1000), 0
        except Exception as exc:
            return 'Tizim xatosi', f'Tizim xatosi: {exc}', 0, 0

    if str(language or '').strip().lower() in {'cpp', 'c++', 'c'}:
        file_id = uuid.uuid4().hex
        source_file = os.path.join(tempfile.gettempdir(), f'temp_{file_id}.cpp')
        exec_file = os.path.join(tempfile.gettempdir(), f'temp_{file_id}.exe' if os.name == 'nt' else f'temp_{file_id}.out')

        try:
            with open(source_file, 'w', encoding='utf-8') as handle:
                handle.write(code)

            compile_process = subprocess.run(
                ['g++', '-O2', '-std=c++17', source_file, '-o', exec_file],
                capture_output=True,
                text=True,
                timeout=min(timeout_sec + 2, 10),
                cwd=tempfile.gettempdir(),
            )
            if compile_process.returncode != 0:
                return 'Kompilyatsiya xatosi', compile_process.stderr.strip() or 'Kompilyatsiya xatosi yuz berdi.', 0, 0

            run_cmd = [exec_file] if os.name == 'nt' else [f'./{os.path.basename(exec_file)}']
            start_time = time.perf_counter()
            process = subprocess.Popen(
                run_cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                cwd=tempfile.gettempdir(),
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
            )
            stdout, stderr = process.communicate(input=input_data, timeout=timeout_sec)
            exec_time_ms = int((time.perf_counter() - start_time) * 1000)

            if process.returncode != 0:
                return 'Bajarilishda xatolik', stderr.strip() or 'C++ dasturni bajarishda xatolik yuz berdi.', exec_time_ms, 1024
            return 'Success', stdout.strip(), exec_time_ms, 1024
        except subprocess.TimeoutExpired:
            if 'process' in locals():
                process.kill()
            return 'Vaqt cheklovi', 'Vaqt cheklovi: C++ kodining bajarilishi cheklangan vaqtda tugamadi.', int(timeout_sec * 1000), 0
        except Exception as exc:
            return 'Tizim xatosi', f'Tizim xatosi: {exc}', 0, 0
        finally:
            for path in (source_file, exec_file):
                if os.path.exists(path):
                    os.remove(path)

    return 'Xatolik', 'Til qo\'llab-quvvatlanmaydi', 0, 0