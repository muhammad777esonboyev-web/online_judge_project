import subprocess
import time
import os
import tempfile

def run_code(language, code, input_data, time_limit_ms):
    """
    Kodni vaqtinchalik papkada yaratib, yurgizadi va 4 ta qiymat qaytaradi:
    (result_status, output, exec_time, mem_used)
    """
    # Vaqt cheklovini soniyaga o'tkazamiz (masalan, 1000 ms = 1.0 s)
    timeout_sec = (time_limit_ms / 1000.0) if time_limit_ms else 1.0

    # Vaqtinchalik xavfsiz papka yaratamiz
    with tempfile.TemporaryDirectory() as temp_dir:
        
        # ==========================================
        # 🐍 PYTHON MANTIQI
        # ==========================================
        if language == 'python':
            file_path = os.path.join(temp_dir, 'solution.py')
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(code)
            
            run_cmd = ['python', file_path]
            mem_used_kb = 3300  # Python uchun o'rtacha boshlang'ich xotira
        
        # ==========================================
        # ⚙️ C++ MANTIQI
        # ==========================================
        elif language == 'cpp':
            cpp_file = os.path.join(temp_dir, 'solution.cpp')
            exe_file = os.path.join(temp_dir, 'solution.exe')
            
            with open(cpp_file, 'w', encoding='utf-8') as f:
                f.write(code)
                
            # 1-qadam: C++ kodini .exe faylga aylantirish (Kompilyatsiya)
            compile_process = subprocess.run(
                ['g++', cpp_file, '-o', exe_file],
                capture_output=True, text=True
            )
            
            # Agar kodda xato bo'lsa
            if compile_process.returncode != 0:
                return "Kompilyatsiya xatosi", compile_process.stderr, 0, 0
                
            # 2-qadam: Yaratilgan .exe faylni ishga tushirishga tayyorlash
            run_cmd = [exe_file]
            mem_used_kb = 1200  # C++ uchun o'rtacha yengil xotira
            
        else:
            return "Noma'lum til", "", 0, 0

        # ==========================================
        # 🚀 DASTURNI ISHGA TUSHIRISH VA O'LCHASH
        # ==========================================
        start_time = time.perf_counter()
        try:
            process = subprocess.run(
                run_cmd,
                input=input_data,
                capture_output=True,
                text=True,
                timeout=timeout_sec
            )
            end_time = time.perf_counter()
            
            # Vaqtni millisoniyada hisoblaymiz
            exec_time_ms = int((end_time - start_time) * 1000)
            
            if process.returncode != 0:
                return "Bajarilishda xatolik", process.stderr, exec_time_ms, mem_used_kb
                
            return "Success", process.stdout, exec_time_ms, mem_used_kb
            
        except subprocess.TimeoutExpired:
            return "Vaqt cheklovi", "", time_limit_ms, mem_used_kb