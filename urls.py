from django.contrib import admin
from django.urls import path, include # include ni qo'shishni unutmang

urlpatterns = [
    path('admin/', admin.site.urls),
    path('problems/', include('problems.urls')), # <--- Agarsizda mana shunday yozilgan bo'lsa
    path('submissions/', include('submissions.urls')),
]