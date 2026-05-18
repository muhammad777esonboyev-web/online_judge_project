from celery import shared_task
from .models import Submission
from .judge import run_code_in_docker

@shared_task
def process_submission(submission_id):
    submission = Submission.objects.get(id=submission_id)
    submission.status = 'Judging'
    submission.save()
    
    # Bu yerda judge.py dagi funksiya chaqiriladi va testlar tekshiriladi
    # Natijaga qarab status o'zgartiriladi
    pass