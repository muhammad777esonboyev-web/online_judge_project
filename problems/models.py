from django.db import models
from django.contrib.auth.models import User
from django.utils.text import slugify
from django.utils import timezone

# 1. MASALALAR MODELI
class ProblemTag(models.Model):
    name = models.CharField(max_length=80, unique=True, verbose_name="Teg nomi")
    slug = models.SlugField(max_length=100, unique=True, verbose_name="Slug")

    class Meta:
        ordering = ('name',)
        verbose_name = "Masala tegi"
        verbose_name_plural = "Masala teglari"

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name) or 'tag'
            candidate = base_slug
            suffix = 2
            while ProblemTag.objects.exclude(pk=self.pk).filter(slug=candidate).exists():
                candidate = f'{base_slug}-{suffix}'
                suffix += 1
            self.slug = candidate
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Problem(models.Model):
    class Difficulty(models.TextChoices):
        EASY = 'easy', 'Oson'
        MEDIUM = 'medium', 'O‘rta'
        HARD = 'hard', 'Qiyin'

    title = models.CharField(max_length=255, verbose_name="Masala nomi")
    description = models.TextField(verbose_name="Masala sharti/Tavsifi")
    time_limit = models.IntegerField(default=1000, verbose_name="Vaqt cheklovi (ms)")
    memory_limit = models.IntegerField(default=64, verbose_name="Xotira cheklovi (MB)")
    difficulty = models.CharField(max_length=10, choices=Difficulty.choices, default=Difficulty.MEDIUM, verbose_name="Qiyinchilik darajasi")
    category_name = models.CharField(max_length=100, default="Oson", verbose_name="Mavzu toifasi")
    tags = models.ManyToManyField(ProblemTag, blank=True, related_name='problems', verbose_name="Teglar")

    def __str__(self):
        return self.title

# 2. TEST CASE MODELI
class TestCase(models.Model):
    problem = models.ForeignKey(Problem, on_delete=models.CASCADE, related_name='test_cases', verbose_name="Masala")
    input_data = models.TextField(blank=True, null=True, verbose_name="Kirish ma'lumoti (Input)")
    expected_output = models.TextField(verbose_name="Kutilayotgan chiqish (Output)")

    def __str__(self):
        return f"{self.problem.title} uchun Test"

# 3. MUSOBAQALAR MODELI
class Contest(models.Model):
    title = models.CharField(max_length=255, verbose_name="Musobaqa nomi")
    description = models.TextField(verbose_name="Musobaqa qoidalari")
    start_time = models.DateTimeField(verbose_name="Boshlanish vaqti")
    end_time = models.DateTimeField(verbose_name="Tugash vaqti")
    problems = models.ManyToManyField(Problem, related_name='contests', verbose_name="Masalalar")
    participants = models.ManyToManyField(User, related_name='registered_contests', blank=True, verbose_name="Qatnashuvchilar")
    is_active = models.BooleanField(default=True, verbose_name="Faollik holati")

    def __str__(self):
        return self.title

    @property
    def computed_status(self):
        now = timezone.now()
        if now < self.start_time:
            return 'upcoming'
        if now <= self.end_time:
            return 'active'
        return 'ended'

    @property
    def is_finished(self):
        return self.computed_status == 'ended'

    @property
    def is_pending(self):
        return self.computed_status == 'upcoming'

class ContestTeam(models.Model):
    contest = models.ForeignKey(Contest, on_delete=models.CASCADE, related_name='teams', verbose_name="Musobaqa")
    team_name = models.CharField(max_length=120, verbose_name="Jamoa nomi")
    members = models.ManyToManyField(User, related_name='contest_teams', blank=True, verbose_name="Jamoa a'zolari")
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_teams', verbose_name="Yaratuvchi")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Yaratilgan vaqt")

    class Meta:
        unique_together = ('contest', 'team_name')

    def __str__(self):
        return self.team_name


# 4. KOD URINISHLAR MODELI
class Submission(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Kutilmoqda'
        ACCEPTED = 'accepted', 'Qabul qilindi'
        WRONG_ANSWER = 'wrong_answer', 'Noto‘g‘ri javob'
        TIME_LIMIT = 'time_limit', 'Vaqt cheklovi'
        MEMORY_LIMIT = 'memory_limit', 'Xotira cheklovi'
        RUNTIME_ERROR = 'runtime_error', 'Ishga tushirishda xato'
        COMPILE_ERROR = 'compile_error', 'Kompilyatsiya xatosi'

    problem = models.ForeignKey(Problem, on_delete=models.CASCADE, related_name='p_submissions', verbose_name="Masala")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='u_submissions', verbose_name="Foydalanuvchi")
    code = models.TextField(verbose_name="Yuborilgan kod")
    language = models.CharField(max_length=50, verbose_name="Dasturlash tili")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, verbose_name="Holati")
    contest = models.ForeignKey(Contest, on_delete=models.SET_NULL, null=True, blank=True, related_name='c_submissions', verbose_name="Musobaqa")
    contest_team = models.ForeignKey(ContestTeam, on_delete=models.SET_NULL, null=True, blank=True, related_name='submissions', verbose_name="Jamoa")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Yuborilgan vaqt")
    
    execution_time = models.CharField(max_length=50, blank=True, null=True, verbose_name="Sarflangan vaqt")
    memory_used = models.CharField(max_length=50, blank=True, null=True, verbose_name="Sarflangan xotira")

    def __str__(self):
        return f"Submission #{self.id} - {self.user.username}"

# problems/models.py ichidagi Profile modeli
class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    image = models.FileField(upload_to='profile_pics/', blank=True, null=True, verbose_name="Profil rasmi")
    rating = models.PositiveIntegerField(default=1200, verbose_name="Elo reytingi")
    
    # 🔐 YANGI XAVFSIZLIK MAYDONLARI
    phone_number = models.CharField(max_length=15, blank=True, null=True, unique=True, verbose_name="Telefon raqami")
    is_email_verified = models.BooleanField(default=False, verbose_name="Email tasdiqlanganmi")
    is_phone_verified = models.BooleanField(default=False, verbose_name="Telefon tasdiqlanganmi")

    def __str__(self):
        return f"{self.user.username} Profili"


class RatingChange(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='rating_changes')
    contest = models.ForeignKey(Contest, on_delete=models.CASCADE, related_name='rating_changes')
    old_rating = models.PositiveIntegerField(verbose_name="Oldingi reyting")
    new_rating = models.PositiveIntegerField(verbose_name="Yangi reyting")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Hisoblangan vaqt")

    class Meta:
        ordering = ('created_at', 'pk')
        constraints = [
            models.UniqueConstraint(fields=('contest', 'user'), name='unique_contest_user_rating_change'),
        ]

    def __str__(self):
        return f"{self.user.username}: {self.old_rating} → {self.new_rating} ({self.contest})"

# 6. REKLAMA VA KURSLAR MODELI
class CyberCourse(models.Model):
    title = models.CharField(max_length=255, verbose_name="Kurs/Reklama Nomi")
    banner = models.FileField(upload_to='course_banners/', verbose_name="Muqova Rasmi (Banner)", blank=True, null=True)
    price = models.CharField(max_length=100, default="Bepul", verbose_name="Narxi (yoki Bepul)")
    description = models.TextField(blank=True, null=True, verbose_name="Qisqa Tavsifi")
    link = models.URLField(blank=True, null=True, verbose_name="Batafsil/Sotib olish havolasi")
    is_active = models.BooleanField(default=True, verbose_name="Saytda ko'rinishi (Faol)")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = "Kurs va Reklama"
        verbose_name_plural = "Kurslar va Reklamalar"

# 7. BLOG POST MODELI
class BlogPost(models.Model):
    class Category(models.TextChoices):
        NEWS = 'news', 'Yangilik'
        ARTICLE = 'article', 'Maqola'

    class Status(models.TextChoices):
        DRAFT = 'draft', 'Qoralama'
        PUBLISHED = 'published', 'Nashr qilingan'

    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    body = models.TextField()
    author = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='blog_posts')
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.ARTICLE)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-created_at',)

    def __str__(self):
        return self.title


class Algorithm(models.Model):
    class Level(models.TextChoices):
        EASY = 'easy', 'Oson'
        MEDIUM = 'medium', 'O‘rta'
        HARD = 'hard', 'Qiyin'

    class Status(models.TextChoices):
        DRAFT = 'draft', 'Qoralama'
        PUBLISHED = 'published', 'Nashr qilingan'

    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    summary = models.TextField(blank=True)
    body = models.TextField()
    level = models.CharField(max_length=10, choices=Level.choices, default=Level.MEDIUM)
    tags = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)

    class Meta:
        ordering = ('title',)

    def __str__(self):
        return self.title


class RoadmapStep(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'draft', 'Qoralama'
        PUBLISHED = 'published', 'Nashr qilingan'

    title = models.CharField(max_length=255)
    order = models.PositiveIntegerField(default=0)
    description = models.TextField()
    algorithm = models.ForeignKey(Algorithm, on_delete=models.SET_NULL, null=True, blank=True, related_name='roadmap_steps')
    problems = models.ManyToManyField(Problem, blank=True, related_name='roadmap_steps')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)

    class Meta:
        ordering = ('order', 'id')

    def __str__(self):
        return self.title