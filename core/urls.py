from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from problems import views as problem_views 
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView # Kerakli kutubxona

admin.site.site_header = "CyberLab Admin"

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # 🔍 GOOGLE VERIFICATION (Siz so'ragan qator)
    path('google5dad2b947fde446f.html', TemplateView.as_view(template_name='google5dad2b947fde446f.html')),
    
    # 🔐 AVTORIZATSIYA
    path('', problem_views.login_view, name='login_view'),
    path('login/', problem_views.login_view, name='login_view_2'),
    path('register/', problem_views.register, name='register'),
    path('logout/', problem_views.logout_view, name='logout'),
    
    # EMAIL TASDIQLASH
    path('activate/<str:uidb64>/<str:token>/', problem_views.activate, name='activate'),
    
    # 🛡️ PAROLNI TIKLASH
    path('password-reset/', problem_views.password_reset_request, name='password_reset'),
    path('password-reset/done/', problem_views.password_reset_done_view, name='password_reset_done'),
    
    path('problems/', include('problems.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)