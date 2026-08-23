from django.contrib import admin
from django.urls import path, include

from problems import views as problem_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('login/', problem_views.login_view, name='login_view'),
    path('logout/', problem_views.logout_view, name='logout'),
    path('register/', problem_views.register, name='register'),
    path('activate/<str:uidb64>/<str:token>/', problem_views.activate, name='activate'),
    path('password-reset/', problem_views.password_reset_request, name='password_reset'),
    path('', include('problems.urls')),
    path('submissions/', include('submissions.urls')),
]