from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path, include
from problems import views as problem_views
from problems.forms import GmailSetPasswordForm
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView, TemplateView

admin.site.site_header = "CyberLab Admin"

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', RedirectView.as_view(pattern_name='home_dashboard', permanent=False), name='root_redirect'),
    path('google5dad2b947fde446f.html', TemplateView.as_view(template_name='google5dad2b947fde446f.html')),
    path('login/', problem_views.login_view, name='login_view'),
    path('register/', problem_views.register, name='register'),
    path('logout/', problem_views.logout_view, name='logout'),
    path('activate/<str:uidb64>/<str:token>/', problem_views.activate, name='activate'),
    path('password-reset/', problem_views.password_reset_request, name='password_reset'),
    path('password-reset/confirm/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(template_name='password_reset_confirm.html', success_url='/password-reset/complete/', form_class=GmailSetPasswordForm), name='password_reset_confirm'),
    path('password-reset/done/', problem_views.password_reset_done_view, name='password_reset_done'),
    path('password-reset/complete/', auth_views.PasswordResetCompleteView.as_view(template_name='password_reset_complete.html'), name='password_reset_complete'),
    path('problems/', include('problems.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)