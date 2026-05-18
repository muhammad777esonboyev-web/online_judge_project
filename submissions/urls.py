from django.urls import path
from . import views  # Mana shu nuqta (.) juda muhim!

urlpatterns = [
    path('submit/<int:problem_id>/', views.submit_solution, name='submit_solution'),
    path('result/<int:submission_id>/', views.submission_detail, name='submission_detail'),
]