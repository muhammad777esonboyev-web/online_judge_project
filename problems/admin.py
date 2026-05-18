from django.contrib import admin
from .models import Problem, TestCase, Submission, Profile, Contest, CyberCourse

# 1. TESTLARNI MASALA ICHIDA KO'RSATISH UCHUN KLASS
class TestCaseInline(admin.TabularInline):
    model = TestCase
    extra = 1  # Bo'sh holda nechta yangi test qatori chiqib turishi

# 2. MASALALARNI ADMIN PANELDA BOSHQARISH
@admin.register(Problem)
class ProblemAdmin(admin.ModelAdmin):
    list_display = ('title', 'time_limit', 'memory_limit') # Ro'yxatda nimalar ko'rinsin
    inlines = [TestCaseInline] # Masala ichida testlarni ko'rsatish
    search_fields = ('title',) # Qidiruv oynasi

# 3. KOD URINISHLARINI ADMIN PANELDA BOSHQARISH
@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ('user', 'problem', 'status', 'created_at')
    list_filter = ('status', 'language') # Filtrlash (o'ng tomonda)
    readonly_fields = ('created_at',) # O'zgartirib bo'lmaydigan maydonlar

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone_number', 'is_email_verified', 'is_phone_verified')
    list_filter = ('is_email_verified', 'is_phone_verified')
    search_fields = ('user__username', 'phone_number')

# 5. MUSOBAQALARNI ADMIN PANELDA BOSHQARISH
@admin.register(Contest)
class ContestAdmin(admin.ModelAdmin):
    list_display = ('title', 'start_time', 'end_time', 'is_active') # Ro'yxatda ko'rinadigan ustunlar
    search_fields = ('title', 'description') # Qidiruv oynasi
    list_filter = ('start_time', 'end_time') # O'ng tomondagi filtr
    filter_horizontal = ('problems',) # Masalalarni qulay gorizontal tanlash oynasi

# 6. REKLAMA VA KURSLARNI ADMIN PANELDA BOSHQARISH
@admin.register(CyberCourse)
class CyberCourseAdmin(admin.ModelAdmin):
    list_display = ('title', 'price', 'is_active', 'created_at') # Admin ro'yxatda ko'rinadigan ustunlar
    list_filter = ('is_active', 'created_at') # O'ng tomondagi tezkor filtrlar
    search_fields = ('title', 'description') # Nom va tavsif bo'yicha qidiruv oynasi
    list_editable = ('is_active', 'price') # Ro'yxatning o'zidan turib narx va faollikni o'zgartirish

# TESTCASE'NI ALOHIDA REGISTRATSIYASI (AGAR INLINE'DAN TASHQARI KERAK BO'LSA)
# Eslatma: Bu yerda boshqa hech qanday admin.site.register(Profile) bo'lmasligi kerak!
admin.site.register(TestCase)