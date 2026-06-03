from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.db.models import Count, Q
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import PasswordResetForm
from .models import Problem, Submission, Profile, Contest, CyberCourse
from .judge import run_code

# 1. BOSH SAHIFA
def home_dashboard(request):
    return render(request, 'problems/home_dashboard.html', {
        'total_users': User.objects.count(),
        'total_problems': Problem.objects.count(),
        'total_submissions': Submission.objects.count(),
        'recent_contests': Contest.objects.all().order_by('-start_time')[:3],
    })

# 2. FOYDALANUVCHILAR
def user_list(request):
    users = User.objects.annotate(solved=Count('u_submissions', filter=Q(u_submissions__status='Qabul qilindi'), distinct=True))
    for u in users: u.robo_rating = u.solved * 10
    users = sorted(users, key=lambda x: x.robo_rating, reverse=True)
    for idx, u in enumerate(users): u.rank = idx + 1
    return render(request, 'problems/user_list.html', {'users': users})

# 3. MASALALAR
def problem_list(request):
    problems = Problem.objects.all().order_by('id')
    for p in problems:
        p.formatted_id = f"A{p.id:04d}"
        s = Submission.objects.filter(problem=p, status='Qabul qilindi').values('user').distinct().count()
        a = Submission.objects.filter(problem=p).values('user').distinct().count()
        p.dynamic_difficulty = f"{int((1 - (s/a))*100)}%" if a > 0 else "0%"
        p.user_status = None
        if request.user.is_authenticated:
            sub = Submission.objects.filter(user=request.user, problem=p)
            if sub.filter(status='Qabul qilindi').exists(): p.user_status = 'passed'
            elif sub.exists(): p.user_status = 'failed'
    return render(request, 'problems/problems_list.html', {'problems': problems})

# 4. MASALA DETALI (JUDGE MANTIQI)
def problem_detail(request, problem_id):
    problem = get_object_or_404(Problem, id=problem_id)
    if request.method == 'POST' and request.user.is_authenticated:
        code = request.POST.get('code')
        lang = request.POST.get('language')
        sub = Submission.objects.create(problem=problem, user=request.user, code=code, language=lang, status='Kutilmoqda')
        
        all_passed = True
        max_t, max_m = 0, 0
        for test in problem.test_cases.all():
            res, out, t, m = run_code(lang, code, test.input_data, problem.time_limit)
            max_t, max_m = max(max_t, t), max(max_m, m)
            if res != "Success" or str(out).strip() != str(test.expected_output).strip():
                sub.status = res if res != "Success" else "Xato javob"
                all_passed = False; break
        if all_passed: sub.status = "Qabul qilindi"
        sub.execution_time, sub.memory_used = f"{max_t} ms", f"{max_m} KB"
        sub.save()
        return redirect('submissions_list')
    return render(request, 'problems/problem_detail.html', {'problem': problem})

# 5. REYTING
def leaderboard(request):
    users = User.objects.annotate(s=Count('u_submissions', filter=Q(u_submissions__status='Qabul qilindi'), distinct=True)).order_by('-s')
    return render(request, 'problems/leaderboard.html', {'users': users})

# 6. MONITOR (TO'G'RILANGAN)
def submissions_list(request):
    subs = Submission.objects.all().order_by('-created_at')
    for s in subs:
        s.formatted_id = 11000000 + s.id
        stat = s.status.strip().lower()
        if 'qabul' in stat or 'accept' in stat or 'success' in stat:
            s.status_type, s.status_display = "accepted", "Qabul qilindi"
        elif 'kutil' in stat or 'pend' in stat:
            s.status_type, s.status_display = "pending", "Kutilmoqda"
        else:
            s.status_type, s.status_display = "error", s.status
    return render(request, 'problems/submissions_list.html', {'submissions': subs})

# 7-18. BOSHQA FUNKSIYALAR
def login_view(request):
    if request.method == 'POST':
        u = authenticate(request, username=request.POST.get('username'), password=request.POST.get('password'))
        if u: login(request, u); return redirect('home_dashboard')
        return render(request, 'login.html', {'error': 'Xato!'})
    return render(request, 'login.html')

def logout_view(request): logout(request); return redirect('login_view')

def register(request):
    if request.method == 'POST':
        u = request.POST.get('username_email') or request.POST.get('username_phone')
        p = request.POST.get('password1_email') or request.POST.get('password1_phone')
        user = User.objects.create_user(username=u, password=p)
        user.is_active = True; user.save()
        Profile.objects.create(user=user); login(request, user); return redirect('home_dashboard')
    return render(request, 'register.html')

def activate(request, uidb64, token): return redirect('login_view')

def password_reset_request(request):
    if request.method == "POST":
        if request.POST.get('reset_method') == 'email':
            form = PasswordResetForm(request.POST)
            if form.is_valid(): form.save(request=request); return redirect('password_reset_done')
        return render(request, 'password_reset_done.html', {'message': 'SMS yuborildi!'})
    return render(request, 'password_reset.html')

def password_reset_done_view(request): return render(request, 'password_reset_done.html', {'message': 'Havola yuborildi!'})

@login_required
def profile(request): return render(request, 'problems/profile.html', {'user_profile': Profile.objects.get_or_create(user=request.user)[0]})

def contest_list(request): return render(request, 'problems/contest_list.html', {'contests': Contest.objects.all()})
def contest_detail(request, contest_id): return render(request, 'problems/contest_detail.html', {'contest': get_object_or_404(Contest, id=contest_id)})
@login_required
def register_contest(request, contest_id):
    c = get_object_or_404(Contest, id=contest_id); c.participants.add(request.user); return redirect('contest_detail', contest_id=c.id)
def contest_scoreboard(request, contest_id): return render(request, 'problems/contest_scoreboard.html', {'contest': get_object_or_404(Contest, id=contest_id)})

def notifications_view(request): return render(request, 'problems/stub_page.html', {'title': 'Bildirishnomalar'})
def tests_view(request): return render(request, 'problems/tests_list.html', {'tests': Contest.objects.all()})
def courses_view(request): return render(request, 'problems/courses_list.html', {'courses': CyberCourse.objects.filter(is_active=True)})
def blogs_view(request): return render(request, 'problems/stub_page.html', {'title': 'Bloglar'})
def how_to_use_view(request): return render(request, 'problems/stub_page.html', {'title': 'Yo\'riqnoma'})
def team_view(request): return render(request, 'problems/stub_page.html', {'title': 'Jamoa'})