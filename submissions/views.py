from django.shortcuts import render, get_object_or_404, redirect
from django.conf import settings
from django.contrib.auth.decorators import login_required
from .models import Submission
from problems.models import Problem
from .judge import run_python_in_docker  # Tekshiruvchi funksiya

@login_required
def submit_solution(request, problem_id):
    problem = get_object_or_404(Problem, id=problem_id)

    if not settings.JUDGE_ENABLED:
        return render(request, 'submissions/submit.html', {
            'problem': problem,
            'judge_enabled': False,
        }, status=503)
    
    if request.method == 'POST':
        user_code = request.POST.get('code')
        
        # 1. Submission ob'ektini yaratamiz
        submission = Submission.objects.create(
            user=request.user,
            problem=problem,
            code=user_code,
            language='python',
            status='running'
        )
        
        # 2. MUHIM: Mana shu yerda Docker'ni ishga tushiramiz!
        # Judge funksiyasi kodni tekshirib, statusni 'accepted' yoki 'wrong'ga o'zgartiradi
        run_python_in_docker(submission.id) 
        
        # 3. Tekshirib bo'lingach, natija sahifasiga o'tamiz
        return redirect('submission_detail', submission_id=submission.id)
        
    return render(request, 'submissions/submit.html', {'problem': problem, 'judge_enabled': True})

def submission_detail(request, submission_id):
    submission = get_object_or_404(Submission, id=submission_id)
    return render(request, 'submissions/result.html', {'submission': submission})