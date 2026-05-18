from django.contrib import admin
from .models import Submission

@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ('user', 'problem', 'status', 'submitted_at')
    list_filter = ('status', 'language')
    readonly_fields = ('submitted_at',)