import json

from django.shortcuts import render, redirect, get_object_or_404
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.models import User
from django.db.models import BooleanField, Case, Count, Exists, ExpressionWrapper, F, FloatField, OuterRef, Q, Value, When
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.contrib.auth import authenticate, login, logout
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.http import Http404, HttpResponseBadRequest, JsonResponse
from django.views.decorators.http import require_POST
from django.core.cache import cache
from .forms import ContestTeamForm, EmailPasswordResetForm, UserRegisterForm
from .models import (
    Problem, ProblemTag, Submission, Profile, Contest, ContestTeam, CyberCourse,
    BlogPost, Algorithm, RoadmapStep,
)
from .judge import run_code
from .security import validate_uploaded_file, validate_profile_image, sanitize_rich_text
from .ratings import rating_history_chart, rating_tier, rating_tier_class
import uuid
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo
from django.db.models.functions import TruncDate


AUTH_FAILURE_LIMIT = 5
AUTH_FAILURE_WINDOW_SECONDS = 5 * 60

# Judge qo'llab-quvvatlaydigan tillar (yangi til qo'shilganda shu yerga ham yoziladi)
SUPPORTED_LANGUAGES = {'python', 'cpp', 'c'}

# Mashq balli: har bir yechilgan masala uchun BIR MARTA, qiyinlikka qarab
POINTS_EASY = 10
POINTS_MEDIUM = 30
POINTS_HARD = 60


def _practice_annotations():
    """Foydalanuvchi querysetiga qiyinlik bo'yicha yechilgan masalalar sonini qo'shadi."""
    accepted = Q(u_submissions__status=Submission.Status.ACCEPTED)
    return {
        'easy_solved': Count(
            'u_submissions__problem',
            filter=accepted & Q(u_submissions__problem__difficulty=Problem.Difficulty.EASY),
            distinct=True,
        ),
        'medium_solved': Count(
            'u_submissions__problem',
            filter=accepted & Q(u_submissions__problem__difficulty=Problem.Difficulty.MEDIUM),
            distinct=True,
        ),
        'hard_solved': Count(
            'u_submissions__problem',
            filter=accepted & Q(u_submissions__problem__difficulty=Problem.Difficulty.HARD),
            distinct=True,
        ),
    }


def _with_practice_points(queryset):
    return queryset.annotate(**_practice_annotations()).annotate(
        practice_points=(
            F('easy_solved') * POINTS_EASY
            + F('medium_solved') * POINTS_MEDIUM
            + F('hard_solved') * POINTS_HARD
        ),
    )


def _auth_attempt_key(request, namespace):
    address = request.META.get('REMOTE_ADDR') or 'unknown'
    identifier = (request.POST.get('email') or request.POST.get('username') or '').strip().lower()
    return f'auth:{namespace}:{address}:{identifier}'


def _auth_is_blocked(request, namespace):
    return cache.get(_auth_attempt_key(request, namespace), 0) >= AUTH_FAILURE_LIMIT


def _record_auth_failure(request, namespace):
    key = _auth_attempt_key(request, namespace)
    cache.add(key, 0, AUTH_FAILURE_WINDOW_SECONDS)
    cache.incr(key)


def _reset_auth_failures(request, namespace):
    cache.delete(_auth_attempt_key(request, namespace))


def _profile_statistics(user, now=None):
    local_tz = ZoneInfo('Asia/Tashkent')
    now = now or timezone.now()
    local_now = timezone.localtime(now, local_tz)
    today = local_now.date()
    month_index = today.year * 12 + today.month - 1 - 11
    calendar_start = date(month_index // 12, month_index % 12 + 1, 1)
    calendar_end = today + timedelta(days=1)
    start_datetime = timezone.make_aware(datetime.combine(calendar_start, time.min), local_tz)
    end_datetime = timezone.make_aware(datetime.combine(calendar_end, time.min), local_tz)

    difficulty_rows = Problem.objects.filter(
        p_submissions__user=user,
        p_submissions__status=Submission.Status.ACCEPTED,
    ).values('difficulty').annotate(solved=Count('id', distinct=True))
    difficulty_counts = {row['difficulty']: row['solved'] for row in difficulty_rows}
    solved_total = sum(difficulty_counts.values())
    total_problems = Problem.objects.count()
    easy_count = difficulty_counts.get(Problem.Difficulty.EASY, 0)
    medium_count = difficulty_counts.get(Problem.Difficulty.MEDIUM, 0)
    hard_count = difficulty_counts.get(Problem.Difficulty.HARD, 0)
    easy_end = easy_count * 100 / solved_total if solved_total else 0
    medium_end = (easy_count + medium_count) * 100 / solved_total if solved_total else 0
    practice_points = easy_count * POINTS_EASY + medium_count * POINTS_MEDIUM + hard_count * POINTS_HARD

    user_submissions = Submission.objects.filter(user=user)
    language_rows = list(user_submissions.values('language').annotate(
        total=Count('id'),
        accepted=Count('id', filter=Q(status=Submission.Status.ACCEPTED)),
    ).order_by('-total', 'language'))
    language_stats = [{
        'name': row['language'] or 'NoName',
        'total': row['total'],
        'accepted': row['accepted'],
        'errors': row['total'] - row['accepted'],
    } for row in language_rows[:6]]

    daily_rows = user_submissions.filter(
        created_at__gte=start_datetime,
        created_at__lt=end_datetime,
    ).annotate(local_day=TruncDate('created_at', tzinfo=local_tz)).values('local_day').annotate(
        total=Count('id'),
    ).order_by('local_day')
    daily_counts = {row['local_day']: row['total'] for row in daily_rows}
    activity_days = []
    longest_streak = current_streak = 0
    day = calendar_start
    while day < calendar_end:
        count = daily_counts.get(day, 0)
        current_streak = current_streak + 1 if count else 0
        longest_streak = max(longest_streak, current_streak)
        activity_days.append({
            'date': day.isoformat(),
            'count': count,
            'level': 0 if count == 0 else min(4, 1 + (count - 1) // 3),
        })
        day += timedelta(days=1)

    return {
        'difficulty_stats': [
            {'key': 'easy', 'label': 'Oson', 'count': easy_count, 'color': 'var(--accent)'},
            {'key': 'medium', 'label': 'O‘rta', 'count': medium_count, 'color': 'var(--accent-2)'},
            {'key': 'hard', 'label': 'Qiyin', 'count': hard_count, 'color': 'var(--cyberlab-cyan)'},
        ],
        'solved_total': solved_total,
        'practice_points': practice_points,
        'total_problems': total_problems,
        'difficulty_chart': f'conic-gradient(var(--accent) 0% {easy_end:.2f}%, var(--accent-2) {easy_end:.2f}% {medium_end:.2f}%, var(--cyberlab-cyan) {medium_end:.2f}% 100%)' if solved_total else 'conic-gradient(var(--cyberlab-border) 0% 100%)',
        'language_stats': language_stats,
        'activity_days': activity_days,
        'activity_offset': calendar_start.weekday(),
        'activity_prefix': range(calendar_start.weekday()),
        'activity_total': sum(day['count'] for day in activity_days),
        'longest_streak': longest_streak,
        'recent_attempts': user_submissions.select_related('problem').order_by('-created_at')[:10],
        'calendar_start': calendar_start,
        'calendar_end': today,
    }


def _normalize_submission_status(status_value):
    if status_value is None:
        return 'pending'

    normalized = str(status_value).strip().lower()
    aliases = {
        'qabul qilindi': 'accepted',
        'accepted': 'accepted',
        'success': 'accepted',
        'xato javob': 'wrong_answer',
        'wrong answer': 'wrong_answer',
        'vaqt cheklovi': 'time_limit',
        'time limit exceeded': 'time_limit',
        'xotira cheklovi': 'memory_limit',
        'memory limit exceeded': 'memory_limit',
        'runtime error': 'runtime_error',
        'dastur xatosi': 'runtime_error',
        'kompilyatsiya xatosi': 'compile_error',
        'compilation error': 'compile_error',
        'kutilmoqda': 'pending',
        'pending': 'pending',
        'tekshirilmoqda': 'pending',
        'bajarilishda xatolik': 'runtime_error',
    }
    return aliases.get(normalized, normalized)


def _get_submission_status_label(status_value):
    status_key = _normalize_submission_status(status_value)
    labels = {
        'accepted': 'Qabul qilindi',
        'wrong_answer': 'Noto‘g‘ri javob',
        'time_limit': 'Vaqt cheklovi',
        'memory_limit': 'Xotira cheklovi',
        'runtime_error': 'Runtime xatosi',
        'compile_error': 'Kompilyatsiya xatosi',
        'pending': 'Kutilmoqda',
    }
    return labels.get(status_key, str(status_value or 'Kutilmoqda'))


def _format_activity_label(last_active):
    if last_active is None:
        return 'Faol emas'

    delta = timezone.now() - last_active
    if delta.days >= 30:
        months = max(1, delta.days // 30)
        return f'{months} oy avval'
    if delta.days >= 7:
        weeks = max(1, delta.days // 7)
        return f'{weeks} hafta avval'
    if delta.days >= 1:
        return f'{delta.days} kun avval'
    if delta.seconds >= 3600:
        hours = max(1, delta.seconds // 3600)
        return f'{hours} soat avval'
    if delta.seconds >= 60:
        minutes = max(1, delta.seconds // 60)
        return f'{minutes} daqiqa avval'
    return 'hozirda'


def _get_problem_results(contest, user_ids=None, team=None):
    submissions = Submission.objects.filter(
        contest=contest,
        created_at__gte=contest.start_time,
        created_at__lte=contest.end_time,
    )
    if team is not None:
        submissions = submissions.filter(contest_team=team)
    else:
        submissions = submissions.filter(user_id__in=user_ids, contest_team__isnull=True)
    submissions = submissions.order_by('created_at', 'id')
    results = []
    total_solved = 0
    total_penalty = 0

    for problem in contest.problems.all().order_by('id'):
        problem_submissions = submissions.filter(problem=problem)
        wrong_attempts = 0
        accepted_submission = None
        accepted_penalty = 0
        solve_time = None

        for sub in problem_submissions:
            status_key = _normalize_submission_status(sub.status)
            if status_key == 'accepted':
                accepted_submission = sub
                break
            if status_key in {'wrong_answer', 'time_limit', 'memory_limit', 'runtime_error'}:
                wrong_attempts += 1

        if accepted_submission is not None:
            total_solved += 1
            contest_start = contest.start_time
            solve_time = max(0, int((accepted_submission.created_at - contest_start).total_seconds() // 60))
            accepted_penalty = solve_time + (wrong_attempts * 20)
            total_penalty += accepted_penalty
            solved = True
        else:
            solved = False

        results.append({
            'problem': problem,
            'solved': solved,
            'failed_attempts': wrong_attempts,
            'penalty': accepted_penalty,
            'solve_time': solve_time,
        })

    return {
        'results': results,
        'total_solved': total_solved,
        'total_penalty': total_penalty,
    }


def _get_contest_problem_results(contest, user):
    return _get_problem_results(contest, user_ids=[user.id])


def _get_team_contest_problem_results(contest, team):
    return _get_problem_results(contest, team=team)


def _get_contest_standings(contest):
    teams = ContestTeam.objects.filter(contest=contest).prefetch_related('members').order_by('team_name')
    team_rows = []
    team_member_ids = set()
    for team in teams:
        members = list(team.members.all())
        team_member_ids.update(member.id for member in members)
        summary = _get_team_contest_problem_results(contest, team)
        team_rows.append({
            'team': team,
            'is_team': True,
            'display_name': team.team_name,
            'members': members,
            'problem_list': summary['results'],
            'total_solved': summary['total_solved'],
            'total_penalty': summary['total_penalty'],
        })

    individual_rows = []
    participants = contest.participants.exclude(pk__in=team_member_ids).order_by('username')
    for user in participants:
        summary = _get_contest_problem_results(contest, user)
        individual_rows.append({
            'team': None,
            'is_team': False,
            'display_name': user.username,
            'members': [user],
            'problem_list': summary['results'],
            'total_solved': summary['total_solved'],
            'total_penalty': summary['total_penalty'],
        })

    contest_data = team_rows + individual_rows
    contest_data.sort(key=lambda item: (-item['total_solved'], item['total_penalty'], item['display_name'].casefold()))
    for index, item in enumerate(contest_data, start=1):
        item['rank'] = index
    return contest_data


# 1. BOSH SAHIFA
def home_dashboard(request):
    now = timezone.now()
    top_users = list(_with_practice_points(User.objects.annotate(
        solved_count=Count(
            'u_submissions__problem',
            filter=Q(u_submissions__status=Submission.Status.ACCEPTED),
            distinct=True,
        ),
    )))
    for user in top_users:
        user.solved_count = user.solved_count or 0
        user.practice_points = user.practice_points or 0
        user.robo_rating = user.practice_points
        user.display_name = user.get_full_name() or user.username
    top_users.sort(key=lambda user: (-user.practice_points, -user.solved_count, user.username.lower()))

    return render(request, 'problems/home_dashboard.html', {
        'total_users': User.objects.count(),
        'total_problems': Problem.objects.count(),
        'total_submissions': Submission.objects.count(),
        'accepted_submissions': Submission.objects.filter(status=Submission.Status.ACCEPTED).count(),
        'upcoming_contests': Contest.objects.filter(start_time__gt=now).order_by('start_time')[:5],
        'active_contest': Contest.objects.filter(start_time__lte=now, end_time__gte=now).order_by('end_time').first(),
        'top_users': top_users[:5],
        'latest_news': BlogPost.objects.filter(status=BlogPost.Status.PUBLISHED, category=BlogPost.Category.NEWS).order_by('-created_at')[:3],
    })

# 2. FOYDALANUVCHILAR
def user_list(request):
    search_query = (request.GET.get('q') or '').strip()
    users = _with_practice_points(User.objects.select_related('profile').annotate(
        solved=Count('u_submissions__problem', filter=Q(u_submissions__status=Submission.Status.ACCEPTED), distinct=True),
        total_attempts=Count('u_submissions', distinct=True),
    ))
    if search_query:
        users = users.filter(
            Q(username__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query)
        )
    users = users.order_by('-practice_points', '-solved', 'username')
    for u in users:
        u.robo_rating = u.practice_points or 0
        u.rank = 0
    for idx, u in enumerate(users, start=1):
        u.rank = idx
    active_users = list(User.objects.exclude(last_login__isnull=True).order_by('-last_login')[:8])
    return render(request, 'problems/user_list.html', {
        'users': users,
        'active_users': active_users,
        'search_query': search_query,
    })

# 3. MASALALAR
def problem_list(request):
    search_query = (request.GET.get('q') or '').strip()
    difficulty_filter = (request.GET.get('difficulty') or '').strip().lower()
    tag_filter = (request.GET.get('tag') or '').strip().lower()
    unsolved_only = request.GET.get('unsolved') == 'on'

    queryset = Problem.objects.annotate(
        solver_count=Count('p_submissions__user', filter=Q(p_submissions__status=Submission.Status.ACCEPTED), distinct=True),
        total_unique_attempts=Count('p_submissions', distinct=True),
        accepted_submission_count=Count('p_submissions', filter=Q(p_submissions__status=Submission.Status.ACCEPTED), distinct=True),
        acceptance_rate=Case(
            When(total_unique_attempts__gt=0, then=ExpressionWrapper(
                100.0 * F('accepted_submission_count') / F('total_unique_attempts'),
                output_field=FloatField(),
            )),
            default=Value(0.0),
            output_field=FloatField(),
        ),
    ).order_by('id')
    if search_query:
        queryset = queryset.filter(
            Q(title__icontains=search_query) |
            Q(category_name__icontains=search_query) |
            Q(tags__name__icontains=search_query)
        ).distinct()
    if difficulty_filter in Problem.Difficulty.values:
        queryset = queryset.filter(difficulty=difficulty_filter)
    else:
        difficulty_filter = ''
    if tag_filter:
        queryset = queryset.filter(tags__slug=tag_filter)

    if request.user.is_authenticated:
        queryset = queryset.annotate(
            solved_by_user=Exists(Submission.objects.filter(
                problem_id=OuterRef('pk'), user=request.user, status=Submission.Status.ACCEPTED,
            )),
            attempted_by_user=Exists(Submission.objects.filter(
                problem_id=OuterRef('pk'), user=request.user,
            )),
        )
    else:
        queryset = queryset.annotate(
            solved_by_user=Value(False, output_field=BooleanField()),
            attempted_by_user=Value(False, output_field=BooleanField()),
        )
    if unsolved_only and request.user.is_authenticated:
        queryset = queryset.filter(solved_by_user=False)

    problems = list(queryset.prefetch_related('tags'))
    for p in problems:
        p.formatted_id = f"A{p.id:04d}"
        p.acceptance_rate_display = round(p.acceptance_rate or 0)
        p.user_status = 'passed' if p.solved_by_user else ('failed' if p.attempted_by_user else None)

    available_tags = ProblemTag.objects.filter(problems__isnull=False).distinct().order_by('name')

    paginator = Paginator(problems, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'problems/problems_list.html', {
        'problems': page_obj,
        'search_query': search_query,
        'difficulty_filter': difficulty_filter,
        'tag_filter': tag_filter,
        'available_tags': available_tags,
        'difficulty_choices': Problem.Difficulty.choices,
        'unsolved_only': 'on' if unsolved_only else '',
        'page_obj': page_obj,
        'paginator': paginator,
    })

# 4. MASALA DETALI (JUDGE MANTIQI)
def problem_detail(request, problem_id):
    problem = get_object_or_404(Problem, id=problem_id)
    contest_id = request.GET.get('contest') or request.POST.get('contest')
    contest = get_object_or_404(Contest, id=contest_id) if contest_id else None

    if request.method == 'POST' and request.user.is_authenticated and not settings.JUDGE_ENABLED:
        return render(request, 'problems/problem_detail.html', {
            'problem': problem,
            'contest': contest,
            'user_submissions': [],
            'judge_enabled': False,
        }, status=503)

    if request.method == 'POST' and request.user.is_authenticated:
        code = request.POST.get('code') or ''
        lang = (request.POST.get('language') or 'python').strip().lower()
        if lang not in SUPPORTED_LANGUAGES:
            return HttpResponseBadRequest('Til qo‘llab-quvvatlanmaydi.')
        contest_team = None
        if contest is not None:
            contest_team = contest.teams.filter(members=request.user).first()
        sub = Submission.objects.create(
            problem=problem,
            user=request.user,
            code=code,
            language=lang,
            status='pending',
            contest=contest,
            contest_team=contest_team,
        )

        all_passed = True
        max_t, max_m = 0, 0
        final_status = 'accepted'

        for test in problem.test_cases.all():
            res, out, t, m = run_code(lang, code, test.input_data, problem.time_limit)
            max_t, max_m = max(max_t, t), max(max_m, m)
            if res == 'accepted' and str(out).strip() == str(test.expected_output).strip():
                continue

            final_status = 'wrong_answer'
            if res == 'time_limit':
                final_status = Submission.Status.TIME_LIMIT
            elif res == 'memory_limit':
                final_status = Submission.Status.MEMORY_LIMIT
            elif res == 'runtime_error':
                final_status = Submission.Status.RUNTIME_ERROR
            elif res == 'compile_error':
                final_status = Submission.Status.COMPILE_ERROR
            elif res in {'security_error', 'system_error', 'unsupported'}:
                final_status = Submission.Status.RUNTIME_ERROR
            all_passed = False
            break

        if all_passed:
            final_status = 'accepted'

        sub.status = final_status
        sub.execution_time = max_t
        sub.memory_used = max_m
        sub.save()

        if contest and contest.participants.filter(id=request.user.id).exists():
            redirect_target = 'contest_detail'
            return redirect(redirect_target, contest_id=contest.id)
        return redirect('submissions_list')

    user_submissions = []
    if request.user.is_authenticated:
        user_submissions = Submission.objects.filter(problem=problem, user=request.user).order_by('-created_at')
        for submission in user_submissions:
            submission.status_label = _get_submission_status_label(submission.status)

    return render(request, 'problems/problem_detail.html', {
        'problem': problem,
        'contest': contest,
        'user_submissions': user_submissions,
        'judge_enabled': settings.JUDGE_ENABLED,
    })


# 4b. RUN: faqat namunalar bo'yicha sinash (bazaga hech narsa yozilmaydi)
RUN_MAX_CODE_BYTES = 64 * 1024
RUN_MAX_PER_MINUTE = 10
RUN_MAX_SAMPLES = 3
RUN_LANGUAGES = SUPPORTED_LANGUAGES
RUN_STATUS_LABELS = {
    'time_limit': 'Vaqt tugadi',
    'runtime_error': 'Ishlash xatosi',
    'compile_error': 'Kompilyatsiya xatosi',
    'security_error': 'Ruxsat etilmagan kod',
    'system_error': 'Tizim xatosi',
    'unsupported': 'Til qo‘llab-quvvatlanmaydi',
}


def _run_field(obj, name):
    if isinstance(obj, dict):
        return obj.get(name)
    return getattr(obj, name, None)


def _run_normalize_output(text):
    lines = [line.rstrip() for line in (text or '').replace('\r\n', '\n').split('\n')]
    while lines and lines[-1] == '':
        lines.pop()
    return '\n'.join(lines)


def _run_sample_cases(problem):
    """Masala shartidagi namunalar; topilmasa birinchi test."""
    samples = []
    try:
        from .templatetags.problem_sections import register
        parse = register.filters['problem_sections']
        content = parse(problem.description)
        if _run_field(content, 'structured'):
            for item in _run_field(content, 'samples') or []:
                samples.append({
                    'number': _run_field(item, 'number') or len(samples) + 1,
                    'input': _run_field(item, 'input') or '',
                    'output': _run_field(item, 'output') or '',
                })
    except Exception:
        samples = []
    if not samples:
        first = problem.test_cases.first()
        if first:
            samples.append({
                'number': 1,
                'input': first.input_data,
                'output': first.expected_output,
            })
    return samples[:RUN_MAX_SAMPLES]


@login_required
@require_POST
def run_samples(request, problem_id):
    if not getattr(settings, 'JUDGE_ENABLED', False):
        return JsonResponse({'error': 'Kod ishga tushirish vaqtincha o‘chirilgan.'}, status=503)

    key = f'run-samples:{request.user.id}'
    cache.add(key, 0, 60)
    try:
        count = cache.incr(key)
    except ValueError:
        cache.set(key, 1, 60)
        count = 1
    if count > RUN_MAX_PER_MINUTE:
        return JsonResponse(
            {'error': 'Juda tez-tez urinyapsiz. Bir daqiqadan keyin qayta urinib ko‘ring.'},
            status=429,
        )

    try:
        payload = json.loads(request.body.decode('utf-8'))
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({'error': 'So‘rov noto‘g‘ri.'}, status=400)

    language = str(payload.get('language', '')).strip().lower()
    code = payload.get('code', '')
    if language not in RUN_LANGUAGES:
        return JsonResponse({'error': 'Bu til qo‘llab-quvvatlanmaydi.'}, status=400)
    if not isinstance(code, str) or not code.strip():
        return JsonResponse({'error': 'Kod bo‘sh.'}, status=400)
    if len(code.encode('utf-8')) > RUN_MAX_CODE_BYTES:
        return JsonResponse({'error': 'Kod juda katta (64 KB gacha).'}, status=400)

    problem = get_object_or_404(Problem, pk=problem_id)
    samples = _run_sample_cases(problem)
    if not samples:
        return JsonResponse({'error': 'Bu masalada namuna yo‘q.'}, status=404)

    results = []
    for sample in samples:
        status, output, time_ms, memory_kb = run_code(
            language, code, sample['input'], problem.time_limit
        )
        if status == 'accepted':
            passed = _run_normalize_output(output) == _run_normalize_output(sample['output'])
            label = 'To‘g‘ri' if passed else 'Noto‘g‘ri javob'
        else:
            passed = False
            label = RUN_STATUS_LABELS.get(status, 'Xato')
        results.append({
            'number': sample['number'],
            'passed': passed,
            'label': label,
            'input': sample['input'],
            'expected': sample['output'],
            'output': (output or '')[:4000],
            'time_ms': time_ms,
        })
    return JsonResponse({'results': results})

# 5. REYTING
def leaderboard(request):
    search_query = (request.GET.get('q') or '').strip()
    queryset = User.objects.select_related('profile').annotate(
        solved_count=Count('u_submissions__problem', filter=Q(u_submissions__status=Submission.Status.ACCEPTED), distinct=True)
    )

    if search_query:
        queryset = queryset.filter(
            Q(username__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query)
        )

    users = list(queryset)
    for user in users:
        user.solved_count = user.solved_count or 0
        profile = getattr(user, 'profile', None)
        user.robo_rating = profile.rating if profile else 1200
        user.rating_tier, user.rating_color = rating_tier(user.robo_rating)
        user.rating_class = rating_tier_class(user.robo_rating)
        user.display_name = user.get_full_name() or user.username
        user.school_label = getattr(profile, 'school', None) or 'CyberLab jamoasi'
        user.activity_label = _format_activity_label(user.last_login or user.date_joined)

    users.sort(key=lambda u: (-u.robo_rating, -u.solved_count, u.username.lower()))
    for rank, user in enumerate(users, start=1):
        user.rank = rank

    active_users = list(
        User.objects.exclude(last_login__isnull=True)
        .annotate(last_seen=Count('u_submissions'))
        .order_by('-last_login')[:8]
    )
    for user in active_users:
        user.display_name = user.get_full_name() or user.username
        user.activity_label = _format_activity_label(user.last_login)

    return render(request, 'problems/leaderboard.html', {
        'users': users,
        'active_users': active_users,
        'search_query': search_query,
    })

# 6. URINISHLAR
def submissions_list(request):
    search_query = (request.GET.get('q') or '').strip()
    status_filter = (request.GET.get('status') or '').strip()
    language_filter = (request.GET.get('lang') or '').strip().lower()
    mine = request.GET.get('mine') == '1' and request.user.is_authenticated

    queryset = Submission.objects.select_related('user', 'problem').order_by('-created_at', '-id')
    if mine:
        queryset = queryset.filter(user=request.user)
    if search_query:
        queryset = queryset.filter(
            Q(user__username__icontains=search_query) |
            Q(problem__title__icontains=search_query)
        )
    if status_filter in Submission.Status.values:
        queryset = queryset.filter(status=status_filter)
    else:
        status_filter = ''
    if language_filter in SUPPORTED_LANGUAGES:
        queryset = queryset.filter(language=language_filter)
    else:
        language_filter = ''

    paginator = Paginator(queryset, 25)
    page_obj = paginator.get_page(request.GET.get('page'))

    for s in page_obj:
        s.formatted_id = 11000000 + s.id
        s.status_key = _normalize_submission_status(s.status)
        s.status_display = s.get_status_display()
        s.when_label = _format_activity_label(s.created_at)
        s.can_view_code = request.user.is_authenticated and (
            s.user_id == request.user.id or request.user.is_staff
        )

    query = request.GET.copy()
    query.pop('page', None)

    return render(request, 'problems/submissions_list.html', {
        'submissions': page_obj,
        'page_obj': page_obj,
        'paginator': paginator,
        'search_query': search_query,
        'status_filter': status_filter,
        'language_filter': language_filter,
        'mine': mine,
        'status_choices': Submission.Status.choices,
        'language_choices': [('python', 'Python 3'), ('cpp', 'C++'), ('c', 'C')],
        'query_string': query.urlencode(),
    })

# 7-18. BOSHQA FUNKSIYALAR
def login_view(request):
    if request.user.is_authenticated:
        return redirect('home_dashboard')

    if request.method == 'POST':
        if _auth_is_blocked(request, 'login'):
            return render(request, 'login.html', {'error': 'Juda ko‘p muvaffaqiyatsiz urinish. 5 daqiqadan keyin qayta urinib ko‘ring.'}, status=429)
        email = (request.POST.get('email') or '').strip()
        password = request.POST.get('password') or ''
        user = authenticate(request, email=email, password=password)
        if user is not None:
            _reset_auth_failures(request, 'login')
            login(request, user)
            return redirect('home_dashboard')
        _record_auth_failure(request, 'login')
        return render(request, 'login.html', {'error': 'Email yoki parol noto\'g\'ri. Iltimos, ma\'lumotlarni tekshirib qayta urinib ko\'ring.'})
    return render(request, 'login.html')


def logout_view(request):
    if request.method == 'POST':
        logout(request)
    return redirect('login_view')


def register(request):
    if request.method == 'POST':
        if _auth_is_blocked(request, 'register'):
            return render(request, 'register.html', {'errors': ['Juda ko‘p muvaffaqiyatsiz urinish. 5 daqiqadan keyin qayta urinib ko‘ring.']}, status=429)
        username = (request.POST.get('username') or '').strip()
        email = (request.POST.get('email') or '').strip()
        password = request.POST.get('password1') or ''
        confirm_password = request.POST.get('password2') or ''

        errors = []
        if not username:
            errors.append('Foydalanuvchi nomini kiriting.')
        if not email:
            errors.append('Gmail manzilini kiriting.')
        if not password:
            errors.append('Parolni kiriting.')
        if password and confirm_password and password != confirm_password:
            errors.append('Parollar bir-biriga mos kelmayapti.')

        if email and '@' in email:
            domain = email.rsplit('@', 1)[1].lower()
            if domain not in {'gmail.com', 'googlemail.com'}:
                errors.append('Faqat Gmail yoki Google Mail manzillariga ruxsat beriladi.')
            if User.objects.filter(email__iexact=email).exists():
                errors.append('Bu Gmail manzili allaqachon ro\'yxatdan o\'tgan.')

        if username and User.objects.filter(username__iexact=username).exists():
            errors.append('Bu foydalanuvchi nomi allaqachon mavjud.')

        if password and len(password) < 8:
            errors.append('Parol kamida 8 ta belgidan iborat bo\'lishi kerak.')

        if errors:
            _record_auth_failure(request, 'register')
            return render(request, 'register.html', {'errors': errors})

        safe_username = username
        if User.objects.filter(username__iexact=safe_username).exists():
            base = safe_username[:20].strip() or 'cyberlab'
            suffix = 1
            while User.objects.filter(username__iexact=f'{base}{suffix}').exists():
                suffix += 1
            safe_username = f'{base}{suffix}'

        user = User.objects.create_user(username=safe_username, email=email, password=password)
        user.is_active = True
        user.save()
        Profile.objects.get_or_create(user=user)
        _reset_auth_failures(request, 'register')
        return redirect('login_view')
    return render(request, 'register.html')


def activate(request, uidb64, token): return redirect('login_view')


def password_reset_request(request):
    if request.method == 'POST':
        form = EmailPasswordResetForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            user = User.objects.filter(email__iexact=email).first()
            if user is not None:
                from django.contrib.auth.tokens import default_token_generator
                from django.core.mail import BadHeaderError, send_mail
                from django.utils.encoding import force_bytes
                from django.utils.http import urlsafe_base64_encode
                from smtplib import SMTPException, SMTPSenderRefused

                uid = urlsafe_base64_encode(force_bytes(user.pk))
                token = default_token_generator.make_token(user)
                reset_link = request.build_absolute_uri(f'/password-reset/confirm/{uid}/{token}/')
                message = (
                    f"Salom {user.username},\n\n"
                    f"CyberLab parolingizni tiklash uchun quyidagi havoladan foydalaning:\n{reset_link}\n\n"
                    "Agar bu so'rovni siz yubormagan bo'lsangiz, bu xabarni e'tiborsiz qoldirishingiz mumkin."
                )
                try:
                    send_mail(
                        subject='CyberLab – parolni tiklash havolasi',
                        message=message,
                        from_email=None,
                        recipient_list=[email],
                        fail_silently=False,
                    )
                except (SMTPException, SMTPSenderRefused, BadHeaderError):
                    return render(
                        request,
                        'password_reset.html',
                        {'error': 'Pochta jo\'natish vaqtincha ishlamayapti. Iltimos, Gmail ma\'lumotlari sozlanmaguncha keyinroq urinib ko\'ring. Bu xatolik foydalanuvchiga ko\'rsatilmagan holda boshqariladi.'},
                    )
            return redirect('password_reset_done')
        return render(request, 'password_reset.html', {'errors': form.errors.get('email', [])})
    return render(request, 'password_reset.html')


def password_reset_done_view(request):
    return render(request, 'password_reset_done.html', {'message': 'Agar kiritilgan Gmail manzili tizimda mavjud bo\'lsa, parolni tiklash havolasi yuborildi.'})

def user_profile(request, user_id):
    user = get_object_or_404(User, pk=user_id)
    profile_obj, _ = Profile.objects.get_or_create(user=user)
    statistics = _profile_statistics(user)
    submissions = Submission.objects.filter(user=user).select_related('problem', 'contest').order_by('-created_at')
    accepted = submissions.filter(status=Submission.Status.ACCEPTED)
    solved_problem_ids = list(accepted.values_list('problem_id', flat=True).distinct())
    solved_problems = Problem.objects.filter(id__in=solved_problem_ids).order_by('title')
    solved_count = statistics['solved_total']
    # Eski alohida formula olib tashlandi: ball endi hamma joyda bir xil hisoblanadi
    contest_score = statistics['practice_points']
    total_submissions = submissions.count()

    leaderboard_users = User.objects.select_related('profile').annotate(
        solved_count=Count('u_submissions__problem', filter=Q(u_submissions__status=Submission.Status.ACCEPTED), distinct=True)
    )
    leaderboard_users = sorted(
        leaderboard_users,
        key=lambda ranking_user: (
            -(ranking_user.profile.rating if hasattr(ranking_user, 'profile') else 1200),
            -ranking_user.solved_count,
            ranking_user.username.casefold(),
        ),
    )
    rank = 1
    for idx, ranking_user in enumerate(leaderboard_users, start=1):
        if ranking_user.pk == user.pk:
            rank = idx
            break

    rating = profile_obj.rating
    rating_title, rating_color = rating_tier(rating)
    rating_class = rating_tier_class(rating)
    rating_history = list(user.rating_changes.select_related('contest').order_by('created_at', 'pk'))
    display_name = user.get_full_name() or user.username
    school_label = getattr(profile_obj, 'school', None) or 'CyberLab jamoasi'

    return render(request, 'problems/user_profile.html', {
        'profile_user': user,
        'profile_obj': profile_obj,
        'display_name': display_name,
        'school_label': school_label,
        'solved_count': solved_count,
        'contest_score': contest_score,
        'total_submissions': total_submissions,
        'rank': rank,
        'rating': rating,
        'rating_title': rating_title,
        'rating_color': rating_color,
        'rating_class': rating_class,
        'rating_chart': rating_history_chart(rating_history),
        'rating_history': rating_history,
        'solved_problems': solved_problems,
        'submission_history': submissions[:10],
        **statistics,
    })


@login_required
def profile(request):
    profile_obj, _ = Profile.objects.get_or_create(user=request.user)

    if request.method == 'POST' and request.FILES.get('image'):
        uploaded_image = request.FILES['image']
        try:
            validate_profile_image(uploaded_image)
        except ValidationError as exc:
            messages.error(request, f'Rasm yuklashda xatolik: {exc}')
            return redirect('profile')

        import os
        extension = os.path.splitext(uploaded_image.name)[1].lower()
        uploaded_image.name = f'{uuid.uuid4().hex}{extension}'
        profile_obj.image = uploaded_image
        profile_obj.save()
        messages.success(request, 'Profil rasmi muvaffaqiyatli yangilandi.')
        return redirect('profile')

    all_submissions = Submission.objects.filter(user=request.user)
    accepted_submissions = all_submissions.filter(status=Submission.Status.ACCEPTED)
    solved_problems = accepted_submissions.values('problem_id').distinct().count()
    total_system_problems = Problem.objects.count() or 1
    solved_percentage = round((solved_problems / total_system_problems) * 100) if total_system_problems else 0

    all_users = User.objects.select_related('profile').annotate(
        solved_count=Count('u_submissions__problem', filter=Q(u_submissions__status=Submission.Status.ACCEPTED), distinct=True)
    )
    sorted_users = sorted(
        all_users,
        key=lambda user: (
            -(user.profile.rating if hasattr(user, 'profile') else 1200),
            -user.solved_count,
            user.username.casefold(),
        ),
    )
    robo_rank = next((index for index, user in enumerate(sorted_users, start=1) if user.id == request.user.id), len(sorted_users))
    robo_rating = profile_obj.rating
    rating_title, rating_color = rating_tier(robo_rating)
    rating_class = rating_tier_class(robo_rating)
    rating_history = list(request.user.rating_changes.select_related('contest').order_by('created_at', 'pk'))

    statistics = _profile_statistics(request.user)

    total_accepted = accepted_submissions.count()
    total_errors = all_submissions.exclude(status=Submission.Status.ACCEPTED).count()
    total_all_attempts = all_submissions.count()

    return render(request, 'problems/profile.html', {
        'user_profile': profile_obj,
        'solved_problems': solved_problems,
        'total_system_problems': total_system_problems,
        'solved_percentage': solved_percentage,
        'robo_rank': robo_rank,
        'robo_rating': robo_rating,
        'rating_title': rating_title,
        'rating_color': rating_color,
        'rating_class': rating_class,
        'rating_chart': rating_history_chart(rating_history),
        'rating_history': rating_history,
        'lang_matrix': statistics['language_stats'],
        'total_accepted': total_accepted,
        'total_errors': total_errors,
        'total_all_attempts': total_all_attempts,
        **statistics,
    })

def contest_list(request):
    query = (request.GET.get('q') or '').strip()
    raw_status = (request.GET.get('status') or request.GET.get('tab') or 'all').strip().lower()
    now = timezone.now()

    mapped_status = {
        'all': 'all',
        'barchasi': 'all',
        'active': 'active',
        'davom-etayotgan': 'active',
        'ongoing': 'active',
        'upcoming': 'upcoming',
        'kutilayotgan': 'upcoming',
        'future': 'upcoming',
        'ended': 'ended',
        'tugagan': 'ended',
        'finished': 'ended',
    }.get(raw_status, 'all')

    contests = Contest.objects.annotate(
        participant_count=Count('participants', distinct=True),
    ).order_by('-start_time')
    if query:
        contests = contests.filter(title__icontains=query)

    filtered = []
    for contest in contests:
        status_key = contest.computed_status
        if mapped_status == 'all' or status_key == mapped_status:
            duration_seconds = max(0, int((contest.end_time - contest.start_time).total_seconds()))
            contest.duration_hours, remainder = divmod(duration_seconds // 60, 60)
            contest.duration_minutes = remainder
            filtered.append(contest)

    section_labels = {
        'upcoming': 'Upcoming · Kelgusi musobaqalar',
        'active': 'Running · Davom etayotgan musobaqalar',
        'ended': 'Past · Tugagan musobaqalar',
    }
    contest_sections = [
        {
            'status': status,
            'title': section_labels[status],
            'contests': [contest for contest in filtered if contest.computed_status == status],
        }
        for status in ('upcoming', 'active', 'ended')
        if mapped_status == 'all' or mapped_status == status
    ]

    return render(request, 'problems/contest_list.html', {
        'contests': filtered,
        'contest_sections': contest_sections,
        'search_query': query,
        'active_tab': mapped_status,
        'status_filter': mapped_status,
        'now': now,
    })


def contest_detail(request, contest_id):
    contest = get_object_or_404(Contest, id=contest_id)
    contest_status = contest.computed_status
    can_access = contest_status in {'active', 'ended'}
    problems = contest.problems.all().order_by('id')
    submissions = Submission.objects.filter(contest=contest).select_related('user', 'problem', 'contest_team').order_by('-created_at')
    participants = contest.participants.all().order_by('username')
    is_registered = request.user.is_authenticated and contest.participants.filter(id=request.user.id).exists()
    contest_data = _get_contest_standings(contest)

    team_form = ContestTeamForm()
    user_team = None
    if request.user.is_authenticated:
        user_team = contest.teams.filter(members=request.user).first()

    return render(request, 'problems/contest_detail.html', {
        'contest': contest,
        'contest_status': contest_status,
        'can_access': can_access,
        'problems': problems,
        'participants': participants,
        'submissions': submissions,
        'contestants': contest_data,
        'is_registered': is_registered,
        'team_form': team_form,
        'user_team': user_team,
        'time_to_start': max(0, int((contest.start_time - timezone.now()).total_seconds() * 1000)) if contest_status == 'upcoming' else 0,
    })


@login_required
def register_contest(request, contest_id):
    c = get_object_or_404(Contest, id=contest_id)
    c.participants.add(request.user)
    return redirect('contest_detail', contest_id=c.id)


@login_required
def create_team(request, contest_id):
    contest = get_object_or_404(Contest, id=contest_id)
    if timezone.now() >= contest.start_time:
        messages.error(request, 'Jamoa tuzish uchun musobaqa boshlanishidan oldin vaqt borligi kerak.')
        return redirect('contest_detail', contest_id=contest.id)

    if contest.teams.filter(members=request.user).exists():
        messages.info(request, 'Siz allaqachon bu musobaqada jamoaga a\'zo bo\'lgansiz.')
        return redirect('contest_detail', contest_id=contest.id)

    if request.method == 'POST':
        form = ContestTeamForm(request.POST)
        if form.is_valid():
            team_name = form.cleaned_data['team_name'].strip()
            invited = []
            seen = set()
            for token in form.cleaned_data['members']:
                user = User.objects.filter(username__iexact=token).first() or User.objects.filter(email__iexact=token).first()
                if user is None:
                    messages.error(request, f'"{token}" foydalanuvchi topilmadi.')
                    return redirect('contest_detail', contest_id=contest.id)
                if user.id == request.user.id:
                    continue
                if user.id not in seen:
                    seen.add(user.id)
                    invited.append(user)
            if len(invited) < 1:
                messages.error(request, 'Jamoaga kamida bitta boshqa ishtirokchini qo\'shing.')
                return redirect('contest_detail', contest_id=contest.id)
            team = ContestTeam.objects.create(contest=contest, team_name=team_name, created_by=request.user)
            team.members.add(request.user, *invited)
            contest.participants.add(request.user, *invited)
            messages.success(request, 'Jamoa muvaffaqiyatli yaratildi.')
            return redirect('contest_detail', contest_id=contest.id)
        messages.error(request, 'Jamoa ma\'lumotlari to\'liq kiritilmadi.')
        return redirect('contest_detail', contest_id=contest.id)

    return redirect('contest_detail', contest_id=contest.id)


def contest_scoreboard(request, contest_id):
    contest = get_object_or_404(Contest, id=contest_id)
    contest_status = contest.computed_status
    problems = contest.problems.all().order_by('id')
    contest_data = _get_contest_standings(contest)

    return render(request, 'problems/contest_scoreboard.html', {
        'contest': contest,
        'contest_status': contest_status,
        'problems': problems,
        'contestants': contest_data,
    })

def notifications_view(request):
    return render(request, 'problems/stub_page.html', {'title': 'Bildirishnomalar', 'icon': 'fa-bell'})

def tests_view(request):
    return render(request, 'problems/stub_page.html', {'title': 'Testlar', 'icon': 'fa-list-check'})

def courses_view(request):
    return render(request, 'problems/courses_list.html', {'courses': CyberCourse.objects.filter(is_active=True).order_by('-created_at')})

def blogs_view(request):
    if request.user.is_staff:
        queryset = BlogPost.objects.all()
    else:
        queryset = BlogPost.objects.filter(status=BlogPost.Status.PUBLISHED)
    return render(request, 'problems/blogs_list.html', {'posts': queryset})


def blog_detail(request, slug):
    post = get_object_or_404(BlogPost, slug=slug)
    if post.status != BlogPost.Status.PUBLISHED and not request.user.is_staff:
        raise Http404('Post topilmadi.')
    post.safe_body = sanitize_rich_text(post.body)
    return render(request, 'problems/blog_detail.html', {'post': post})


def algorithms_view(request):
    queryset = Algorithm.objects.filter(status=Algorithm.Status.PUBLISHED)
    if request.user.is_staff:
        queryset = Algorithm.objects.all()
    return render(request, 'problems/algorithms_list.html', {'algorithms': queryset})


def algorithm_detail(request, slug):
    algorithm = get_object_or_404(Algorithm, slug=slug)
    if algorithm.status != Algorithm.Status.PUBLISHED and not request.user.is_staff:
        raise Http404('Algoritm topilmadi.')
    algorithm.safe_body = sanitize_rich_text(algorithm.body)
    algorithm.safe_summary = sanitize_rich_text(algorithm.summary)
    return render(request, 'problems/algorithm_detail.html', {'algorithm': algorithm})


def roadmap_view(request):
    queryset = RoadmapStep.objects.filter(status=RoadmapStep.Status.PUBLISHED)
    if request.user.is_staff:
        queryset = RoadmapStep.objects.all()
    return render(request, 'problems/roadmap_list.html', {'steps': queryset})


def roadmap_detail(request, step_id):
    step = get_object_or_404(RoadmapStep, pk=step_id)
    if step.status != RoadmapStep.Status.PUBLISHED and not request.user.is_staff:
        raise Http404('Yo‘l xaritasi bosqichi topilmadi.')
    return render(request, 'problems/roadmap_detail.html', {'step': step})


def how_to_use_view(request):
    return render(request, 'problems/how_to_use.html')


def team_view(request):
    return render(request, 'problems/team.html')