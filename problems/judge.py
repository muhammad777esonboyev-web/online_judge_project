import subprocess
import os
import uuid
import time

def run_code(language, code, input_data, time_limit):
    timeout_sec = (time_limit / 1000.0) if time_limit else 2.0
    exec_time_ms = 0
    memory_kb = 0

    if language.lower() == 'python':
        try:
            # -S bayrog'i (site-packages ni yuklamaydi, xavfsizroq)
            start_time = time.perf_counter()
            process = subprocess.Popen(
                ['python', '-S', '-c', code],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, text=True
            )
            stdout, stderr = process.communicate(input=input_data, timeout=timeout_sec)
            
            end_time = time.perf_counter()
            exec_time_ms = int((end_time - start_time) * 1000)
            memory_kb = 4096 # Python asosiy xotirasi
            
            if process.returncode != 0:
                return "Bajarilishda xatolik", stderr, exec_time_ms, memory_kb
            return "Success", stdout.strip(), exec_time_ms, memory_kb
        except subprocess.TimeoutExpired:
            process.kill()
            return "Vaqt cheklovi", "Time Limit Exceeded", int(timeout_sec * 1000), 0
        except Exception as e:
            return "Tizim xatosi", str(e), 0, 0

    elif language.lower() == 'cpp':
        file_id = uuid.uuid4().hex
        source_file = f"temp_{file_id}.cpp"
        exec_file = f"temp_{file_id}.exe" if os.name == 'nt' else f"temp_{file_id}.out"
        
        try:
            with open(source_file, "w", encoding="utf-8") as f:
                f.write(code)

            # -O2 bayrog'i tezlikni oshiradi
            compile_process = subprocess.run(['g++', '-O2', source_file, '-o', exec_file], capture_output=True, text=True)
            if compile_process.returncode != 0:
                return "Kompilyatsiya xatosi", compile_process.stderr, 0, 0

            run_cmd = [exec_file] if os.name == 'nt' else [f"./{exec_file}"]
            start_time = time.perf_counter()
            process = subprocess.Popen(run_cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            stdout, stderr = process.communicate(input=input_data, timeout=timeout_sec)
            
            exec_time_ms = int((time.perf_counter() - start_time) * 1000)
            
            if process.returncode != 0:
                return "Bajarilishda xatolik", stderr, exec_time_ms, 1024
            return "Success", stdout.strip(), exec_time_ms, 1024
        finally:
            if os.path.exists(source_file): os.remove(source_file)
            if os.path.exists(exec_file): os.remove(exec_file)
    
    return "Xatolik", "Til qo'llab-quvvatlanmaydi", 0, 0