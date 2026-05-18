from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django.db.models import Count, Q
from django.contrib.auth.decorators import login_required
from django.utils import timezone
# BARCHA MODELLAR, SHU JUMLADAN CYBERCOURSE HAM SHU YERDA TO'LIQ IMPORT QILINDI
from .models import Problem, Submission, Profile, Contest, CyberCourse
from .judge import run_code 

# 1. CYBERLAB BOSH SAHIFA (HOME DASHBOARD) MANTIQI
def home_dashboard(request):
    total_users = User.objects.count()
    total_problems = Problem.objects.count()
    total_submissions = Submission.objects.count()
    
    # Eng so'nggi 3 ta musobaqani e'lonlar paneli uchun olamiz
    recent_contests = Contest.objects.all().order_by('-start_time')[:3]
    
    context = {
        'total_users': total_users,
        'total_problems': total_problems,
        'total_submissions': total_submissions,
        'recent_contests': recent_contests,
    }
    return render(request, 'problems/home_dashboard.html', context)

# 2. CYBERLAB FOYDALANUVCHILAR RO'YXATI (GLOBAL REYTING)
def user_list(request):
    search_query = request.GET.get('q', '')
    
    # Foydalanuvchilarni yechgan masalalari soni bo'yicha bog'lab reyting hisoblaymiz
    users = User.objects.annotate(
        solved_count=Count(
            'u_submissions', 
            filter=Q(u_submissions__status='Qabul qilindi'),
            distinct=True
        )
    )
    
    # RoboRating formulasi: yechilgan har bir masala uchun 10 balldan hisoblaymiz
    for u in users:
        u.robo_rating = u.solved_count * 10
        u.total_attempts = u.u_submissions.count()

    # Qidiruv tizimi mantiqi
    if search_query:
        users = users.filter(
            Q(username__icontains=search_query) | Q(first_name__icontains=search_query)
        )                                                                                                                                                                      
    # Reyting bo'yicha saralash (eng yuqori ballilar tepaga)
    users = sorted(users, key=lambda x: x.robo_rating, reverse=True)
    
    # O'rinlarni (Rank) dinamik belgilash
    for idx, u in enumerate(users):
        u.rank = idx + 1

    # O'ng panel uchun so'nggi faol urinish qilgan foydalanuvchilar
    active_submissions = Submission.objects.all().order_by('-created_at')[:15]
    active_users = list(set([sub.user for sub in active_submissions]))[:12]

    context = {
        'users': users,
        'active_users': active_users,
        'search_query': search_query,
    }
    return render(request, 'problems/user_list.html', context)

# 3. ODDIY MASALALAR RO'YXATI (DINAMIK QIYINCHILIK FOIZI BILAN)
def problem_list(request):
    search_query = request.GET.get('q', '')
    category_filter = request.GET.get('category', '')
    unsolved_only = request.GET.get('unsolved', '')

    problems_query = Problem.objects.all()

    if search_query:
        problems_query = problems_query.filter(title__icontains=search_query)

    if category_filter and hasattr(Problem, 'category'):
        problems_query = problems_query.filter(category__icontains=category_filter)

    problems = list(problems_query.order_by('id'))

    for p in problems:
        p.formatted_id = f"A{p.id:04d}"
        if not hasattr(p, 'category_name'): p.category_name = "Oson"

        # --- DINAMIK QIYINCHILIK FOIZINI HISOBLASH ---
        solved_users = Submission.objects.filter(problem=p, status='Qabul qilindi').values('user').distinct().count()
        attempted_users = Submission.objects.filter(problem=p).values('user').distinct().count()

        if attempted_users > 0:
            difficulty_percentage = int((1 - (solved_users / attempted_users)) * 100)
            p.dynamic_difficulty = f"{difficulty_percentage}%"
        else:
            p.dynamic_difficulty = "0%"

        # --- SHAXSIY HOLATNI ANIQLASH ---                                                                                              
        p.user_status = None
        if request.user.is_authenticated:
            user_subs = Submission.objects.filter(user=request.user, problem=p)
            if user_subs.filter(status='Qabul qilindi').exists():
                p.user_status = 'passed'
            elif user_subs.exists():
                p.user_status = 'failed'

    if unsolved_only == 'on' and request.user.is_authenticated:
        problems = [p for p in problems if p.user_status != 'passed']

    context = {
        'problems': problems,
        'search_query': search_query,
        'category_filter': category_filter,
        'unsolved_only': unsolved_only,
    }
    return render(request, 'problems/problems_list.html', context)

# 4. MASALA DETALLARI VA TEKSHIRISH (Upsolve mantiqi bilan)
def problem_detail(request, problem_id):
    problem = get_object_or_404(Problem, id=problem_id)
    contest_id = request.GET.get('contest')
    contest = get_object_or_404(Contest, id=contest_id) if contest_id else None

    if contest and request.user.is_authenticated:
        if not contest.is_finished and request.user not in contest.participants.all():
            return redirect('contest_detail', contest_id=contest.id)

    if request.method == 'POST':
        user_code = request.POST.get('code')
        user_lang = request.POST.get('language')
        if user_code and request.user.is_authenticated:
            submission = Submission.objects.create(
                problem=problem, 
                user=request.user, 
                code=user_code,
                language=user_lang, 
                status='Kutilmoqda',
                contest=contest
            )
            
            test_cases = problem.test_cases.all()
            all_passed = True
            
            # 👈 YANGI: Maksimal vaqt va xotirani ushlab qolish uchun
            max_time = 0
            max_memory = 0

            for test in test_cases:
                # 👈 YANGI: Hakamdan endi 4 ta qiymat qaytadi
                result_status, output, exec_time, mem_used = run_code(user_lang, user_code, test.input_data, problem.time_limit)
                
                if exec_time > max_time: max_time = exec_time
                if mem_used > max_memory: max_memory = mem_used

                if result_status == "Success":
                    if str(output).strip() != str(test.expected_output).strip():
                        submission.status = "Xato javob"
                        all_passed = False                                                                                                                   
                        break
                else:
                    submission.status = result_status
                    all_passed = False
                    break
            
            if all_passed and test_cases.exists():
                submission.status = "Qabul qilindi"
                
            # 👈 YANGI: Ma'lumotlar bazasiga o'lchangan metrikalarni yozish
            submission.execution_time = f"{max_time} ms"
            submission.memory_used = f"{max_memory} KB"
            submission.save()
            
            if contest:
                return redirect(f'/problems/contests/{contest.id}/')
            return redirect('submissions_list')
            
    return render(request, 'problems/problem_detail.html', {'problem': problem, 'contest': contest})

# 5. GLOBAL REYTING JADVALI (Eski leaderboard sahifasi uchun)
def leaderboard(request):
    users = User.objects.annotate(
        solved_count=Count(
            'u_submissions', 
            filter=Q(u_submissions__status='Qabul qilindi'),
            distinct=True
        )
    ).filter(solved_count__gt=0).order_by('-solved_count')[:20]
    return render(request, 'problems/leaderboard.html', {'users': users})

# 6. BARCHA URINISHLAR RO'YXATI (TO'LIQ O'ZBEKCHA STATUSLAR BILAN)
def submissions_list(request):
    submissions = Submission.objects.all().order_by('-created_at')
    
    for sub in submissions:
        sub.formatted_id = 11000000 + sub.id
        
        # 👈 ESKI YOLG'ON RAQAMLAR (12ms, 96KB) OLIB TASHLANDI. 
        # Tizim endi bazadan haqiqiy raqamlarni oladi.

        status_lower = sub.status.lower()
        
        if "qabul" in status_lower or "accept" in status_lower:
            sub.status_type = "accepted"
            sub.status_display = "Qabul qilindi"
        elif "kutil" in status_lower or "pend" in status_lower:
            sub.status_type = "pending"
            sub.status_display = "Kutilmoqda"
        elif "xato" in status_lower or "wrong" in status_lower:
            sub.status_type = "error"
            sub.status_display = "Xato javob"
        elif "time" in status_lower or "vaqt" in status_lower:
            sub.status_type = "error"                                                                                                                           
            sub.status_display = "Vaqt cheklovi"
        elif "runtime" in status_lower:
            sub.status_type = "error"
            sub.status_display = "Bajarilishda xatolik"
        elif "compil" in status_lower:
            sub.status_type = "error"
            sub.status_display = "Kompilyatsiya xatosi"
        else:
            sub.status_type = "error"
            sub.status_display = sub.status

    return render(request, 'problems/submissions_list.html', {'submissions': submissions})

# ==================================================================================================
# 7. RO'YXATDAN O'TISH (TELEFON RAQAMI USHLAB QOLINDI + KIBER-TEKSHIRUV)
# ==================================================================================================
def register(request):
    if request.user.is_authenticated:
        return redirect('home_dashboard')

    errors = []
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        
        # 📌 TELEFON RAQAMINI FRONTENDDAN TUTIB OLAMIZ!
        phone_number = request.POST.get('phone_number', '').strip()
        
        password1 = request.POST.get('password1', '')
        password2 = request.POST.get('password2', '')

        # 🔐 BACKEND VALIDATSIYA (XAVFSIZLIK TEKSHIRUVLARI)
        if User.objects.filter(username__iexact=username).exists():
            errors.append("Ushbu username allaqachon band!")
        
        if User.objects.filter(email__iexact=email).exists():
            errors.append("Ushbu Email manzilidan allaqachon ro'yxatdan o'tilgan!")

        # 📌 RAQAM BAZADA BORLIGINI TEKSHIRAMIZ
        if Profile.objects.filter(phone_number=phone_number).exists():
            errors.append("Ushbu telefon raqami allaqachon tizimda mavjud!")

        if password1 != password2:
            errors.append("Kiritilgan parollar bir-biriga mos kelmadi!")

        if len(password1) < 6:
            errors.append("Parol kamida 6 ta belgidan iborat bo'lishi shart!")

        # 🚀 AGAR HECH QANDAY XATOLIK BO'LMASA, XAVFSIZ TIZIMNI ISHGA TUSHIRAMIZ
        if not errors:
            from django.conf import settings
            from django.core.mail import send_mail
            from django.utils.http import urlsafe_base64_encode
            from django.utils.encoding import force_bytes
            from django.contrib.auth.tokens import default_token_generator
            from django.contrib.sites.shortcuts import get_current_site                                                      
            
            # 1. Standart User modelini vaqtincha nofaol holda yaratamiz
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password1
            )
            user.is_active = False # Tasdiqlamaguncha kira olmaydi
            user.save()
            
            # 2. 📌 PROFIL MODELINI YARATAMIZ VA RAQAMNI BAZAGA MUHRLAYMIZ
            user_profile, created = Profile.objects.get_or_create(user=user)
            user_profile.phone_number = phone_number # 👈 MANA SHU YERDA SAQLANADI
            user_profile.is_email_verified = False  
            user_profile.is_phone_verified = False
            user_profile.save()

            # 3. EMAILGA BIR MARTALIK XAVFSIZ LINK JONATISH MANTIQLARI
            current_site = get_current_site(request)
            subject = "CyberLab Judge | Hisobingizni faollashtiring"
            
            # Shifrlangan UID va Xavfsiz Token generatsiya qilish
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            
            # Faollashtirish havolasini shakllantiramiz
            activation_link = f"http://{current_site.domain}/activate/{uid}/{token}/"
            
            message_body = (
                f"Salom {user.username}!\n\n"
                f"CyberLab platformasida muvaffaqiyatli ro'yxatdan o'tdingiz. "
                f"Profilingizni faollashtirish uchun quyidagi havolani bosing:\n{activation_link}\n\n"
                f"Agar bu amalni siz bajarmagan bo'lsangiz, ushbu xatga e'tibor bermang."
            )
            
            try:
                # Xatni foydalanuvchiga uchiramiz
                send_mail(subject, message_body, settings.DEFAULT_FROM_EMAIL, [email], fail_silently=False)
                # Muvaffaqiyat xabarini andozaga yuboramiz
                return render(request, 'register.html', {
                    'success_message': "Profilingiz yaratildi! Faollashtirish havolasi Emailingizga yuborildi."
                })
            except Exception as e:
                # Agar SMTP (Google server) ulanishda xato bersa
                user.delete()
                errors.append(f"Email yuborishda kiber-xatolik yuz berdi: {str(e)}")

    return render(request, 'register.html', {'errors': errors})
# ==================================================================================================

# 7.5 YANGI AKKAUNTNI FAOLLASHTIRISH MANTIQI (ACTIVATION VIEW)
def activate(request, uidb64, token):
    from django.utils.http import urlsafe_base64_decode
    from django.utils.encoding import force_str
    from django.contrib.auth.tokens import default_token_generator

    try:
        # Shifrlangan UID ni yechib, foydalanuvchini bazadan qidiramiz
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    # Agar user topilsa va token chindan ham aynan shu userga tegishli va muddati o'tmagan bo'lsa
    if user is not None and default_token_generator.check_token(user, token):
        user.is_active = True # Blokdan yechamiz
        user.save()
        
        # Profilni ham tasdiqlandi holatiga o'tkazamiz
        profile, created = Profile.objects.get_or_create(user=user)
        profile.is_email_verified = True
        profile.save()
        
        return render(request, 'login.html', {
            'success_message': "Tabriklaymiz! Emailingiz muvaffaqiyatli tasdiqlandi. Endi tizimga kirishingiz mumkin."
        })
    else:
        return render(request, 'register.html', {
            'errors': ["Faollashtirish havolasi yaroqsiz, eskirgan yoki kiber-token buzilgan!"]
        })


# 8. SHAXSIY PROFIL SAHIFASI (ROBOCONTEST FORMATIDAGI UNIKAL MATRIX BILAN)
@login_required
def profile(request):
    user_profile, created = Profile.objects.get_or_create(user=request.user)
    
    if request.method == 'POST' and request.FILES.get('image'):
        user_profile.image = request.FILES['image']
        user_profile.save()
        return redirect('profile')
    
    # Foydalanuvchining barcha urinishlari
    user_submissions = Submission.objects.filter(user=request.user)
    
    # 1. Umumiy masalalar hisobi
    total_system_problems = Problem.objects.count() or 1
    solved_problems = user_submissions.filter(status='Qabul qilindi').values('problem').distinct().count()
    solved_percentage = min(int((solved_problems / total_system_problems) * 100), 100)
    # 2. Reyting tizimi
    robo_rating = solved_problems * 10
    robo_rank = User.objects.count()

    # 3. TILLARNI UNIKAL GURUHLASH (ROBOCONTEST FORMATI)
    lang_matrix = user_submissions.values('language').annotate(
        total=Count('id'),
        accepted=Count('id', filter=Q(status='Qabul qilindi') | Q(status='ACCEPTED')),
    ).order_by('-total')

    processed_matrix = []
    total_accepted = 0
    total_all_attempts = 0
    total_errors = 0

    for item in lang_matrix:
        lang_name = item['language']
        if not lang_name: 
            continue
            
        accepted = item['accepted']
        total = item['total']
        errors = total - accepted
        
        total_accepted += accepted
        total_all_attempts += total
        total_errors += errors
        
        processed_matrix.append({
            'name': lang_name,
            'accepted': accepted,
            'total': total,
            'errors': errors
        })

    context = {
        'submissions': user_submissions.order_by('-created_at')[:10],
        'total_attempts': total_all_attempts,
        'solved_problems': solved_problems,
        'total_system_problems': total_system_problems,
        'solved_percentage': solved_percentage,
        'robo_rating': robo_rating,
        'robo_rank': robo_rank,
        
        # Jami va tillar matrixi
        'lang_matrix': processed_matrix,
        'total_accepted': total_accepted,
        'total_all_attempts': total_all_attempts,
        'total_errors': total_errors,
        'user_profile': user_profile,                                                                                                                         
    }
    return render(request, 'problems/profile.html', context)

# 9. MUSOBAQALAR RO'YXATI
def contest_list(request):
    search_query = request.GET.get('q', '')
    active_tab = request.GET.get('tab', 'barchasi')
    
    now = timezone.now()
    contests = Contest.objects.all()

    if search_query:
        contests = contests.filter(
            Q(title__icontains=search_query) | Q(description__icontains=search_query)
        )

    if active_tab == 'davom-etayotgan':
        contests = contests.filter(start_time__lte=now, end_time__gte=now)
    elif active_tab == 'kutilayotgan':
        contests = contests.filter(start_time__gt=now)
    elif active_tab == 'tugagan':
        contests = contests.filter(end_time__lt=now)

    contests = contests.order_by('-start_time')

    context = {
        'contests': contests,
        'search_query': search_query,
        'active_tab': active_tab,
    }
    return render(request, 'problems/contest_list.html', context)

# 10. MUSOBAQA TAFSILOTLARI (Yagona oyna tizimi)
def contest_detail(request, contest_id):
    contest = get_object_or_404(Contest, id=contest_id)
    problems = list(contest.problems.all())
    
    contest_submissions = Submission.objects.filter(contest=contest).order_by('-created_at')
    participants = contest.participants.all()
    
    is_registered = False
    if request.user.is_authenticated:
        is_registered = contest.participants.filter(id=request.user.id).exists()
    
    now = timezone.now()
    time_to_start = 0
    if contest.start_time > now:
        time_to_start = int((contest.start_time - now).total_seconds() * 1000)

    scoreboard_submissions = Submission.objects.filter(contest=contest, created_at__lte=contest.end_time).order_by('created_at')                                                                         
    contestants = {}
    for sub in scoreboard_submissions:
        user = sub.user
        if user not in contestants:
            contestants[user] = {
                'user': user,
                'problems': {p.id: {'solved': False, 'failed_attempts': 0, 'penalty': 0} for p in problems},
                'total_solved': 0,
                'total_penalty': 0
            }
        p_res = contestants[user]['problems'][sub.problem.id]
        if p_res['solved']:
            continue
        if sub.status == 'Qabul qilindi':
            p_res['solved'] = True
            time_taken = int((sub.created_at - contest.start_time).total_seconds() / 60)
            p_res['penalty'] = time_taken + (p_res['failed_attempts'] * 20)
            contestants[user]['total_solved'] += 1
            contestants[user]['total_penalty'] += p_res['penalty']
        else:
            p_res['failed_attempts'] += 1

    ranked_contestants = list(contestants.values())
    ranked_contestants.sort(key=lambda x: (-x['total_solved'], x['total_penalty']))
    for idx, c in enumerate(ranked_contestants):
        c['rank'] = idx + 1
        c['problem_list'] = [c['problems'][p.id] for p in problems]

    context = {
        'contest': contest,
        'problems': problems,
        'submissions': contest_submissions,
        'participants': participants,
        'contestants': ranked_contestants,
        'is_registered': is_registered,
        'time_to_start': time_to_start,
    }
    return render(request, 'problems/contest_detail.html', context)

# 11. QATNASHISH UCHUN ARIZA BERISH
@login_required
def register_contest(request, contest_id):
    contest = get_object_or_404(Contest, id=contest_id)
    if not contest.is_finished:
        contest.participants.add(request.user)
    return redirect('contest_detail', contest_id=contest.id)

# 12. MUSOBAQA MONITORI
def contest_scoreboard(request, contest_id):
    contest = get_object_or_404(Contest, id=contest_id)                                                                          
    problems = list(contest.problems.all())
    submissions = Submission.objects.filter(contest=contest, created_at__lte=contest.end_time).order_by('created_at')
    
    contestants = {}
    for sub in submissions:
        user = sub.user
        if user not in contestants:
            contestants[user] = {
                'user': user,
                'problems': {p.id: {'solved': False, 'failed_attempts': 0, 'penalty': 0} for p in problems},
                'total_solved': 0,
                'total_penalty': 0
            }
        p_res = contestants[user]['problems'][sub.problem.id]
        if p_res['solved']:
            continue
        if sub.status == 'Qabul qilindi':
            p_res['solved'] = True
            time_taken = int((sub.created_at - contest.start_time).total_seconds() / 60)
            p_res['penalty'] = time_taken + (p_res['failed_attempts'] * 20)
            contestants[user]['total_solved'] += 1
            contestants[user]['total_penalty'] += p_res['penalty']
        else:
            p_res['failed_attempts'] += 1

    ranked_contestants = list(contestants.values())
    ranked_contestants.sort(key=lambda x: (-x['total_solved'], x['total_penalty']))
    for idx, c in enumerate(ranked_contestants):
        c['rank'] = idx + 1
        c['problem_list'] = [c['problems'][p.id] for p in problems]

    context = {
        'contest': contest,
        'problems': problems,
        'contestants': ranked_contestants
    }
    return render(request, 'problems/contest_scoreboard.html', context)


# ================= QO'SHIMCHA BUNDLE SAHIFALARI =================

# 13. BILDIRISHNOMALAR SAHIFA
@login_required
def notifications_view(request):
    return render(request, 'problems/stub_page.html', {'title': 'Bildirishnomalar', 'icon': 'fa-bell'})

# 14. ONLINE TEST TIZIMI
def tests_view(request):
    contests = Contest.objects.all().order_by('-start_time')
    now = timezone.now()                                                                                                                                      
    test_list = []
    
    for c in contests:
        if c.start_time <= now <= c.end_time:
            status_type = "active"
            status_display = "Davom etmoqda"
        elif c.start_time > now:
            status_type = "pending"
            status_display = "Kutilmoqda"
        else:
            status_type = "finished"
            status_display = "Tugagan"
            
        questions_count = getattr(c, 'questions_count', 20)
        participants_count = c.participants.count() if hasattr(c, 'participants') else 15
        
        author = "Admin"
        if hasattr(c, 'creator') and c.creator:
            author = c.creator.username
            
        test_list.append({
            'id': c.id,
            'title': c.title,
            'author': author,
            'questions_count': questions_count,
            'participants_count': participants_count,
            'start_time': c.start_time,
            'status_type': status_type,
            'status_display': status_display,
        })

    return render(request, 'problems/tests_list.html', {'tests': test_list})

# 15. DINAMIK REKLAMA VA KURSLAR VITRINASI (CYBERCOURSE MUAMMOSI HAL ETILDI)
def courses_view(request):
    active_courses = CyberCourse.objects.filter(is_active=True).order_by('-created_at')
    return render(request, 'problems/courses_list.html', {'courses': active_courses})

# 16. BLOGLAR SAHIFA
def blogs_view(request):
    return render(request, 'problems/stub_page.html', {'title': 'Bloglar', 'icon': 'fa-pen-to-square'})

# 17. TIZIMDA ISHLASH YO'RIQNOMASI
def how_to_use_view(request):
    return render(request, 'problems/stub_page.html', {'title': 'Tizimda ishlash', 'icon': 'fa-circle-info'})

# 18. BIZNING JAMOA SAHIFA
def team_view(request):
    return render(request, 'problems/stub_page.html', {'title': 'Bizning jamoa', 'icon': 'fa-code-branch'})