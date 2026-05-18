import subprocess
from .models import Submission
from problems.models import TestCase

def run_python_in_docker(submission_id):
    submission = Submission.objects.get(id=submission_id)
    problem = submission.problem
    test_cases = TestCase.objects.filter(problem=problem)
    
    status = 'accepted'
    details = ""

    for test in test_cases:
        try:
            # Kodni oddiy subprocess orqali ishga tushiramiz
            process = subprocess.run(
                ['python', '-c', submission.code],
                input=test.input_data,
                text=True,
                capture_output=True,
                timeout=2 # 2 soniya kutadi
            )
            
            if process.returncode != 0:
                status = 'runtime_error'
                details = process.stderr
                break
            
            if process.stdout.strip() != test.expected_output.strip():
                status = 'wrong_answer'
                details = f"Kutilgan: {test.expected_output}, Lekin chiqdi: {process.stdout}"
                break
                
        except subprocess.TimeoutExpired:
            status = 'time_limit_exceeded'
            break

    submission.status = status
    submission.result_details = details
    submission.save()