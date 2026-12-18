from django.urls import path
from . import views

urlpatterns = [
    path('', views.home_dashboard, name='home_dashboard'),
    path('users/', views.user_list, name='user_list'),
    path('problems-list/', views.problem_list, name='problem_list'),
    path('submissions/', views.submissions_list, name='submissions_list'),
    path('leaderboard/', views.leaderboard, name='leaderboard'),
    path('profile/<int:user_id>/', views.user_profile, name='user_profile'),
    path('profile/', views.profile, name='profile'),
    path('contests/', views.contest_list, name='contest_list'),
    path('contests/<int:contest_id>/', views.contest_detail, name='contest_detail'),
    path('contests/<int:contest_id>/ariza/', views.register_contest, name='register_contest'),
    path('contests/<int:contest_id>/team/create/', views.create_team, name='create_team'),
    path('contests/<int:contest_id>/scoreboard/', views.contest_scoreboard, name='contest_scoreboard'),
    path('notifications/', views.notifications_view, name='notifications_list'),
    path('tests/', views.tests_view, name='tests_list'),
    path('courses/', views.courses_view, name='courses_list'),
    path('blogs/', views.blogs_view, name='blogs_list'),
    path('blogs/<slug:slug>/', views.blog_detail, name='blog_detail'),
    path('algorithms/', views.algorithms_view, name='algorithms_list'),
    path('algorithms/<slug:slug>/', views.algorithm_detail, name='algorithm_detail'),
    path('roadmap/', views.roadmap_view, name='roadmap_list'),
    path('roadmap/<int:step_id>/', views.roadmap_detail, name='roadmap_detail'),
    path('help/', views.how_to_use_view, name='how_to_use'),
    path('team/', views.team_view, name='cyber_team'),
    path('<int:problem_id>/', views.problem_detail, name='problem_detail'),
]