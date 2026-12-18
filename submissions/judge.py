import os
import sys
import tempfile
import time

from django.core.exceptions import ValidationError

from problems.security import validate_code_for_sandbox
from problems.judge_runtime import judge_slot, minimal_environment, run_bounded_process


@judge_slot
def run_code(language, code, input_data, time_limit_ms):
    """Safely execute submitted code inside a restricted runtime."""
    timeout_sec = (time_limit_ms / 1000.0) if time_limit_ms else 1.0

    try:
        validate_code_for_sandbox(language, code)
    except ValidationError as exc:
        return 'security_error', str(exc), 0, 0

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

            compile_returncode, _, compile_stderr, compile_timed_out = run_bounded_process(
                ['g++', '-O2', '-std=c++17', cpp_file, '-o', exe_file],
                timeout=min(timeout_sec + 2, 10),
                cwd=temp_dir,
            )
            if compile_timed_out:
                return 'time_limit', 'Kompilyatsiya vaqt chegarasidan oshdi.', 0, 0
            if compile_returncode != 0:
                return 'compile_error', compile_stderr.strip() or 'Kompilyatsiya xatosi yuz berdi.', 0, 0

            run_cmd = [exe_file]
            mem_used_kb = 1200
        else:
            return 'unsupported', '', 0, 0

        start_time = time.perf_counter()
        try:
            returncode, stdout, stderr, timed_out = run_bounded_process(
                run_cmd,
                input_text=input_data,
                timeout=timeout_sec,
                cwd=temp_dir,
                env=minimal_environment(),
            )
            end_time = time.perf_counter()
            exec_time_ms = int((end_time - start_time) * 1000)

            if timed_out:
                return 'time_limit', 'Vaqt cheklovi: kod belgilangan vaqt ichida tugamadi.', time_limit_ms, mem_used_kb
            if returncode != 0:
                return 'runtime_error', stderr.strip() or 'Dastur bajarishda xatolik yuz berdi.', exec_time_ms, mem_used_kb
            return 'accepted', stdout, exec_time_ms, mem_used_kb
        except Exception as exc:
            return 'system_error', f'Tizim xatosi: {exc}', 0, 0