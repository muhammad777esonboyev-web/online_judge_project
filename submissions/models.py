from django.db import models
from django.contrib.auth.models import User
from problems.models import Problem

class Submission(models.Model):
    LANGUAGE_CHOICES = [
        ('cpp', 'C++'),
        ('python', 'Python'),
        ('java', 'Java'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Kutilmoqda'),
        ('compiling', 'Kompilyatsiya'),
        ('running', 'Tekshirilmoqda'),
        ('accepted', 'Qabul qilindi'),
        ('wrong_answer', 'Noto‘g‘ri javob'),
        ('time_limit', 'Vaqt cheklovi'),
        ('memory_limit', 'Xotira cheklovi'),
        ('runtime_error', 'Ishga tushirishda xato'),
        ('compile_error', 'Kompilyatsiya xatosi'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    problem = models.ForeignKey(Problem, on_delete=models.CASCADE)
    language = models.CharField(max_length=10, choices=LANGUAGE_CHOICES)
    code = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    result_details = models.TextField(blank=True, null=True) 
    execution_time = models.FloatField(null=True, blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.problem.title} ({self.status})"