import os
import sys
import tempfile
import time
import uuid

from django.core.exceptions import ValidationError

from .security import validate_code_for_sandbox
from .judge_runtime import judge_slot, minimal_environment, run_bounded_process


@judge_slot
def run_code(language, code, input_data, time_limit):
    timeout_sec = (time_limit / 1000.0) if time_limit else 2.0
    exec_time_ms = 0
    # Xotira hozircha o'lchanmaydi (0 = noma'lum). Haqiqiy o'lchov Judge0 bilan keladi.
    memory_kb = 0

    try:
        validate_code_for_sandbox(language, code)
    except ValidationError as exc:
        return 'security_error', str(exc), 0, 0

    lang = str(language or '').strip().lower()

    if lang == 'python':
        try:
            start_time = time.perf_counter()
            returncode, stdout, stderr, timed_out = run_bounded_process(
                [sys.executable, '-I', '-S', '-B', '-c', code],
                input_text=input_data,
                timeout=timeout_sec,
                env=minimal_environment(),
                cwd=tempfile.gettempdir(),
            )
            end_time = time.perf_counter()
            exec_time_ms = int((end_time - start_time) * 1000)

            if timed_out:
                return 'time_limit', 'Vaqt cheklovi: kod cheklangan vaqtda tugamadi.', int(timeout_sec * 1000), memory_kb
            if returncode != 0:
                return 'runtime_error', stderr.strip() or 'Python kodini ishlatishda xatolik yuz berdi.', exec_time_ms, memory_kb
            return 'accepted', stdout.strip(), exec_time_ms, memory_kb
        except Exception as exc:
            return 'system_error', f'Tizim xatosi: {exc}', 0, 0

    if lang in {'cpp', 'c++', 'c'}:
        is_c = lang == 'c'
        label = 'C' if is_c else 'C++'
        file_id = uuid.uuid4().hex
        suffix = 'c' if is_c else 'cpp'
        source_file = os.path.join(tempfile.gettempdir(), f'temp_{file_id}.{suffix}')
        exec_file = os.path.join(tempfile.gettempdir(), f'temp_{file_id}.exe' if os.name == 'nt' else f'temp_{file_id}.out')

        if is_c:
            compile_command = ['gcc', '-O2', '-std=c11', source_file, '-o', exec_file, '-lm']
        else:
            compile_command = ['g++', '-O2', '-std=c++17', source_file, '-o', exec_file]

        try:
            with open(source_file, 'w', encoding='utf-8') as handle:
                handle.write(code)

            compile_returncode, _, compile_stderr, compile_timed_out = run_bounded_process(
                compile_command,
                timeout=min(timeout_sec + 2, 10),
                cwd=tempfile.gettempdir(),
            )
            if compile_timed_out:
                return 'time_limit', 'Kompilyatsiya vaqt chegarasidan oshdi.', 0, 0
            if compile_returncode != 0:
                return 'compile_error', compile_stderr.strip() or 'Kompilyatsiya xatosi yuz berdi.', 0, 0

            run_cmd = [exec_file] if os.name == 'nt' else [f'./{os.path.basename(exec_file)}']
            start_time = time.perf_counter()
            returncode, stdout, stderr, timed_out = run_bounded_process(
                run_cmd,
                input_text=input_data,
                timeout=timeout_sec,
                cwd=tempfile.gettempdir(),
            )
            exec_time_ms = int((time.perf_counter() - start_time) * 1000)

            if timed_out:
                return 'time_limit', f'Vaqt cheklovi: {label} kodining bajarilishi cheklangan vaqtda tugamadi.', int(timeout_sec * 1000), memory_kb
            if returncode != 0:
                return 'runtime_error', stderr.strip() or f'{label} dasturni bajarishda xatolik yuz berdi.', exec_time_ms, memory_kb
            return 'accepted', stdout.strip(), exec_time_ms, memory_kb
        except Exception as exc:
            return 'system_error', f'Tizim xatosi: {exc}', 0, 0
        finally:
            for path in (source_file, exec_file):
                if os.path.exists(path):
                    os.remove(path)

    return 'unsupported', 'Til qo‘llab-quvvatlanmaydi', 0, 0