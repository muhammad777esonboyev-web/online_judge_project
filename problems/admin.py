from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import path

from .models import (
    Problem, ProblemTag, TestCase, Submission, Profile, Contest, CyberCourse,
    BlogPost, Algorithm, RoadmapStep,
    RatingChange,
)
from .utils import handle_uploaded_test_zip
from .ratings import calculate_contest_ratings

# 1. TESTLARNI MASALA ICHIDA KO'RSATISH UCHUN KLASS
class TestCaseInline(admin.TabularInline):
    model = TestCase
    extra = 1  # Bo'sh holda nechta yangi test qatori chiqib turishi

# 2. MASALALARNI ADMIN PANELDA BOSHQARISH
@admin.register(Problem)
class ProblemAdmin(admin.ModelAdmin):
    list_display = ('title', 'difficulty', 'time_limit', 'memory_limit') # Ro'yxatda nimalar ko'rinsin
    inlines = [TestCaseInline] # Masala ichida testlarni ko'rsatish
    search_fields = ('title',) # Qidiruv oynasi
    list_filter = ('difficulty', 'tags')
    filter_horizontal = ('tags',)
    change_form_template = 'admin/problems/problem/change_form.html'

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                '<int:object_id>/upload-test-zip/',
                self.admin_site.admin_view(self.upload_zip_view),
                name='problem_upload_test_zip',
            ),
        ]
        return custom_urls + urls

    def upload_zip_view(self, request, object_id):
        problem = get_object_or_404(Problem, pk=object_id)

        if request.method == 'POST':
            uploaded_file = request.FILES.get('zip_file')
            if not uploaded_file:
                messages.error(request, 'ZIP fayl tanlanmadi.')
                return redirect('admin:problem_upload_test_zip', object_id=problem.pk)

            try:
                created_count = handle_uploaded_test_zip(problem, uploaded_file)
                messages.success(request, f'{created_count} ta test case muvaffaqiyatli import qilindi.')
            except (ValidationError, ValueError) as exc:
                messages.error(request, str(exc))
            except Exception as exc:  # pragma: no cover - safety net for unforeseen upload failures
                messages.error(request, f'ZIP faylini qayta ishlashda xatolik yuz berdi: {exc}')

            return redirect('admin:problems_problem_change', object_id=problem.pk)

        context = {
            'opts': self.model._meta,
            'problem': problem,
            'title': f'{problem.title} uchun ZIP testlarni yuklash',
        }
        return render(request, 'admin/problems/problem/upload_zip.html', context)


@admin.register(ProblemTag)
class ProblemTagAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    search_fields = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}

# 3. KOD URINISHLARINI ADMIN PANELDA BOSHQARISH
@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ('user', 'problem', 'status', 'created_at')
    list_filter = ('status', 'language') # Filtrlash (o'ng tomonda)
    readonly_fields = ('created_at',) # O'zgartirib bo'lmaydigan maydonlar

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'rating', 'phone_number', 'is_email_verified', 'is_phone_verified')
    list_filter = ('is_email_verified', 'is_phone_verified')
    search_fields = ('user__username', 'phone_number')

# 5. MUSOBAQALARNI ADMIN PANELDA BOSHQARISH
@admin.register(Contest)
class ContestAdmin(admin.ModelAdmin):
    list_display = ('title', 'start_time', 'end_time', 'is_active') # Ro'yxatda ko'rinadigan ustunlar
    search_fields = ('title', 'description') # Qidiruv oynasi
    list_filter = ('start_time', 'end_time') # O'ng tomondagi filtr
    filter_horizontal = ('problems',) # Masalalarni qulay gorizontal tanlash oynasi
    actions = ('calculate_contest_ratings_action',)

    @admin.action(description='Tugagan musobaqalar uchun Elo reytingini hisoblash')
    def calculate_contest_ratings_action(self, request, queryset):
        processed = skipped = 0
        for contest in queryset:
            result = calculate_contest_ratings(contest)
            if result.skipped:
                skipped += 1
            else:
                processed += 1
        self.message_user(
            request,
            f'{processed} ta musobaqa hisoblandi; {skipped} ta musobaqa o‘tkazib yuborildi '
            '(hali tugamagan, oldin hisoblangan yoki qatnashchi yetarli emas).',
            level=messages.SUCCESS,
        )


@admin.register(RatingChange)
class RatingChangeAdmin(admin.ModelAdmin):
    list_display = ('user', 'contest', 'old_rating', 'new_rating', 'created_at')
    list_filter = ('contest', 'created_at')
    search_fields = ('user__username', 'contest__title')
    readonly_fields = ('user', 'contest', 'old_rating', 'new_rating', 'created_at')

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

# 6. REKLAMA VA KURSLARNI ADMIN PANELDA BOSHQARISH
@admin.register(CyberCourse)
class CyberCourseAdmin(admin.ModelAdmin):
    list_display = ('title', 'price', 'is_active', 'created_at') # Admin ro'yxatda ko'rinadigan ustunlar
    list_filter = ('is_active', 'created_at') # O'ng tomondagi tezkor filtrlar
    search_fields = ('title', 'description') # Nom va tavsif bo'yicha qidiruv oynasi
    list_editable = ('is_active', 'price') # Ro'yxatning o'zidan turib narx va faollikni o'zgartirish

@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'status', 'author', 'created_at')
    list_filter = ('category', 'status', 'created_at')
    search_fields = ('title', 'body')
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields = ('created_at',)


@admin.register(Algorithm)
class AlgorithmAdmin(admin.ModelAdmin):
    list_display = ('title', 'level', 'status', 'tags')
    list_filter = ('level', 'status')
    search_fields = ('title', 'summary', 'body', 'tags')
    prepopulated_fields = {'slug': ('title',)}


@admin.register(RoadmapStep)
class RoadmapStepAdmin(admin.ModelAdmin):
    list_display = ('title', 'order', 'algorithm', 'status')
    list_filter = ('status',)
    search_fields = ('title', 'description')
    filter_horizontal = ('problems',)

# TESTCASE'NI ALOHIDA REGISTRATSIYASI (AGAR INLINE'DAN TASHQARI KERAK BO'LSA)
# Eslatma: Bu yerda boshqa hech qanday admin.site.register(Profile) bo'lmasligi kerak!
admin.site.register(TestCase)