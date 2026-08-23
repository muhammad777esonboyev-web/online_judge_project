import os
import subprocess
import sys
import tempfile
import time

from django.core.exceptions import ValidationError

from problems.security import validate_code_for_sandbox


def run_code(language, code, input_data, time_limit_ms):
    """Safely execute submitted code inside a restricted runtime."""
    timeout_sec = (time_limit_ms / 1000.0) if time_limit_ms else 1.0

    try:
        validate_code_for_sandbox(language, code)
    except ValidationError as exc:
        return 'Xavfsizlik xatosi', str(exc), 0, 0

    with tempfile.TemporaryDirectory() as temp_dir:
        if str(language or '').strip().lower() == 'python':
            file_path = os.path.join(temp_dir, 'solution.py')
            with open(file_path, 'w', encoding='utf-8') as file_handle:
                file_handle.write(code)

            run_cmd = [sys.executable, '-I', '-S', '-B', file_path]
            mem_used_kb = 3300
        elif str(language or '').strip().lower() in {'cpp', 'c++', 'c'}:
            cpp_file = os.path.join(temp_dir, 'solution.cpp')
            exe_file = os.path.join(temp_dir, 'solution.exe')

            with open(cpp_file, 'w', encoding='utf-8') as file_handle:
                file_handle.write(code)

            compile_process = subprocess.run(
                ['g++', '-O2', '-std=c++17', cpp_file, '-o', exe_file],
                capture_output=True,
                text=True,
                timeout=min(timeout_sec + 2, 10),
                cwd=temp_dir,
            )
            if compile_process.returncode != 0:
                return 'Kompilyatsiya xatosi', compile_process.stderr.strip() or 'Kompilyatsiya xatosi yuz berdi.', 0, 0

            run_cmd = [exe_file]
            mem_used_kb = 1200
        else:
            return "Noma'lum til", '', 0, 0

        start_time = time.perf_counter()
        try:
            process = subprocess.run(
                run_cmd,
                input=input_data,
                capture_output=True,
                text=True,
                timeout=timeout_sec,
                cwd=temp_dir,
                env={**os.environ, 'PYTHONPATH': '', 'PYTHONNOUSERSITE': '1', 'PYTHONDONTWRITEBYTECODE': '1'}
            )
            end_time = time.perf_counter()
            exec_time_ms = int((end_time - start_time) * 1000)

            if process.returncode != 0:
                return 'Bajarilishda xatolik', process.stderr.strip() or 'Dastur bajarishda xatolik yuz berdi.', exec_time_ms, mem_used_kb
            return 'Success', process.stdout, exec_time_ms, mem_used_kb
        except subprocess.TimeoutExpired:
            return 'Vaqt cheklovi', 'Vaqt cheklovi: kod belgilangan vaqt ichida tugamadi.', time_limit_ms, mem_used_kb