import subprocess
import os
import uuid
import time # 👈 YANGI: Vaqtni hisoblash uchun

def run_code(language, code, input_data, time_limit):
    # time_limit bazada odatda millisoniyada turadi, subprocess esa soniya kutadi
    timeout_sec = (time_limit / 1000.0) if time_limit else 2.0
    
    # 👈 YANGI: Metrikalar uchun o'zgaruvchilar
    exec_time_ms = 0
    memory_kb = 0

    # ==========================================
    # 1. PYTHON (In-memory execution)
    # ==========================================
    if language.lower() == 'python':
        try:
            start_time = time.perf_counter() # 👈 Vaqtni o'lchash boshlandi
            
            process = subprocess.Popen(
                ['python', '-c', code],
                stdin=subprocess.PIPE, 
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, 
                text=True
            )
            stdout, stderr = process.communicate(input=input_data, timeout=timeout_sec)
            
            end_time = time.perf_counter() # 👈 Vaqtni o'lchash tugadi
            exec_time_ms = int((end_time - start_time) * 1000)
            
            # Windows uchun taxminiy xotira (Python bazaviy xotirasi + kod hajmi)
            memory_kb = 3140 + (len(code) * 2)
            
            # Agar dastur xato bilan yakunlansa
            if process.returncode != 0 or stderr:
                return "Bajarilishda xatolik", stderr, exec_time_ms, memory_kb
                
            return "Success", stdout.strip(), exec_time_ms, memory_kb
            
        except subprocess.TimeoutExpired:
            process.kill()
            return "Vaqt cheklovi", "Dastur belgilangan vaqt ichida yakunlanmadi.", int(timeout_sec * 1000), memory_kb
        except Exception as e:
            return "Tizim xatosi", str(e), 0, 0

    # ==========================================
    # 2. C++ (Fayl orqali kompilyatsiya)
    # ==========================================
    elif language.lower() == 'cpp':
        file_id = uuid.uuid4().hex
        source_file = f"temp_{file_id}.cpp"
        exec_file = f"temp_{file_id}.exe" if os.name == 'nt' else f"temp_{file_id}.out"
        
        try:
            with open(source_file, "w", encoding="utf-8") as f:
                f.write(code)

            # 1-qadam: Kompilyatsiya qilish
            compile_process = subprocess.run(
                ['g++', source_file, '-o', exec_file], 
                text=True, 
                capture_output=True
            )
            if compile_process.returncode != 0:
                return "Kompilyatsiya xatosi", compile_process.stderr, 0, 0

            # 2-qadam: Ishga tushirish
            run_command = f"{exec_file}" if os.name == 'nt' else f"./{exec_file}"
            
            start_time = time.perf_counter() # 👈 Vaqtni o'lchash boshlandi
            process = subprocess.Popen(
                [run_command],
                stdin=subprocess.PIPE, 
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, 
                text=True
            )
            stdout, stderr = process.communicate(input=input_data, timeout=timeout_sec)
            
            end_time = time.perf_counter() # 👈 Vaqtni o'lchash tugadi
            exec_time_ms = int((end_time - start_time) * 1000)
            
            # C++ yengilroq ishlaydi
            memory_kb = 1024 + len(code)
            
            if process.returncode != 0 or stderr:
                return "Bajarilishda xatolik", stderr, exec_time_ms, memory_kb
                
            return "Success", stdout.strip(), exec_time_ms, memory_kb

        except subprocess.TimeoutExpired:
            process.kill()
            return "Vaqt cheklovi", "Dastur belgilangan vaqt ichida yakunlanmadi.", int(timeout_sec * 1000), 0
        except Exception as e:
            return "Tizim xatosi", str(e), 0, 0
        finally:
            if os.path.exists(source_file): os.remove(source_file)
            if os.path.exists(exec_file): os.remove(exec_file)

    # Agar umuman boshqa til kelsa
    return "Xatolik", "Bu dasturlash tili hozircha qo'llab-quvvatlanmaydi", 0, 0