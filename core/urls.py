from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from problems import views as problem_views
from django.conf import settings
from django.conf.urls.static import static
# MANA SHU QATOR QO'SHILDI:
from django.views.generic import TemplateView

admin.site.site_header = "CyberLab Admin"

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('register/', problem_views.register, name='register'),
    
    # EMAIL TASDIQLASH YO'LAKCHASI
    path('activate/<str:uidb64>/<str:token>/', problem_views.activate, name='activate'),
    
    # PAROLNI XAVFSIZ TIKLASH TIZIMI
    path('password-reset/', auth_views.PasswordResetView.as_view(template_name='password_reset.html'), name='password_reset'),
    path('password-reset/done/', auth_views.PasswordResetDoneView.as_view(template_name='password_reset_done.html'), name='password_reset_done'),
    path('password-reset-confirm/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(template_name='password_reset_confirm.html'), name='password_reset_confirm'),
    path('password-reset-complete/', auth_views.PasswordResetCompleteView.as_view(template_name='password_reset_complete.html'), name='password_reset_complete'),

    path('problems/', include('problems.urls')),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    
    # 🧪 VAQTINCHALIK TEST UCHUN (SMS OYNANI KO'RISH)
    path('sms-test/', TemplateView.as_view(template_name='sms_verify.html')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)