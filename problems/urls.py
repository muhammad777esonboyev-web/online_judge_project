from django.urls import path
from . import views

urlpatterns = [
    # Asosiy sahifalar
    path('', views.home_dashboard, name='home_dashboard'),
    path('users/', views.user_list, name='user_list'),
    path('problems-list/', views.problem_list, name='problem_list'),
    path('<int:problem_id>/', views.problem_detail, name='problem_detail'),
    path('submissions/', views.submissions_list, name='submissions_list'),
    path('leaderboard/', views.leaderboard, name='leaderboard'),
    path('profile/', views.profile, name='profile'),
    
    # Musobaqalar yo'nalishlari
    path('contests/', views.contest_list, name='contest_list'),
    path('contests/<int:contest_id>/', views.contest_detail, name='contest_detail'),
    path('contests/<int:contest_id>/ariza/', views.register_contest, name='register_contest'),
    path('contests/<int:contest_id>/scoreboard/', views.contest_scoreboard, name='contest_scoreboard'),

    # YANGI ROBOCONTEST YO'NALISHLARI (Shablonlar bilan moslashtirildi)
    path('notifications/', views.notifications_view, name='notifications_list'), # Name to'g'rilandi
    path('tests/', views.tests_view, name='tests_list'),
    path('courses/', views.courses_view, name='courses_list'),
    path('blogs/', views.blogs_view, name='blogs_list'),
    path('help/', views.how_to_use_view, name='how_to_use'),
    path('team/', views.team_view, name='cyber_team'),
    # 🔐 Kiber-xavfsizlik va Avtorizatsiya yo'nalishlari
    path('login/', views.login_view, name='login_view'),
    path('logout/', views.logout_view, name='logout_view'),
    path('register/', views.register, name='register'),
]