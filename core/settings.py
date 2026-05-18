import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = 'django-insecure-judge-key'
DEBUG = True
ALLOWED_HOSTS = []

INSTALLED_APPS = [
    'jazzmin',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'problems', 
    'accounts',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware', 
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'core.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'], 
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# O'ZBEKCHA SOZLAMALAR
LANGUAGE_CODE = 'uz' 
TIME_ZONE = 'Asia/Tashkent'
USE_I18N = True
USE_L10N = True
USE_TZ = True

STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

LOGIN_REDIRECT_URL = '/problems/'
LOGOUT_REDIRECT_URL = 'login'
# settings.py oxiriga qo'shing
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
JAZZMIN_SETTINGS = {
    "site_title": "CyberLab Admin",
    "site_header": "CyberLab",
    "site_brand": "CyberLab Judge",
    "welcome_sign": "CyberLab boshqaruv paneliga xush kelibsiz",
    "copyright": "CyberLab Ltd",
    "search_model": ["auth.User", "problems.Problem"],
    "topmenu_links": [
        {"name": "Bosh sahifa",  "url": "admin:index", "permissions": ["auth.view_user"]},
        {"name": "Saytga o'tish", "url": "/problems/", "new_window": True},
    ],
    "show_sidebar": True,
    "navigation_expanded": True,
    "icons": {
        "auth": "fas fa-users-cog",
        "auth.user": "fas fa-user",
        "problems.Problem": "fas fa-code",
        "problems.TestCase": "fas fa-vial",
        "problems.Submission": "fas fa-terminal",
        "problems.Profile": "fas fa-id-card",
    },
    "site_logo": None, # Agar logotip bo'lsa yo'lini yozish mumkin
    "appearance_icons": True,
}

JAZZMIN_UI_TUNER = {
    "navbar_small_text": False,
    "footer_small_text": False,
    "body_small_text": False,
    "brand_small_text": False,
    "brand_colour": "navbar-dark",
    "accent": "accent-info",
    "navbar": "navbar-dark navbar-black", # To'q rangli tepa qism
    "no_navbar_border": False,
    "navbar_fixed": True,
    "layout_boxed": False,
    "footer_fixed": False,
    "sidebar_fixed": True,
    "sidebar": "sidebar-dark-info", # Yon panel ko'k/neon
    "sidebar_nav_small_text": False,
    "sidebar_disable_expand": False,
    "sidebar_nav_child_indent": False,
    "sidebar_nav_compact_style": False,
    "sidebar_nav_legacy_style": False,
    "sidebar_nav_flat_style": False,
    "theme": "darkly", # ASOSIY DARK MODEMIZ SHU!
    "dark_mode_theme": "darkly",
    "button_classes": {
        "primary": "btn-outline-info",
        "secondary": "btn-outline-secondary",
        "info": "btn-info",
        "warning": "btn-warning",
        "danger": "btn-danger",
        "success": "btn-success"
    }
}
# ================= EMAIL VA XAVFSIZLIK SOZLAMALARI =================

# Haqiqiy email yuborish sozlamalari (Google SMTP)
# Jonli tizimda (Production) ishlashi uchun bularni yoqasiz:
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'your_cyberlab_email@gmail.com'  # O'zingizning gmail pochtangiz
EMAIL_HOST_PASSWORD = 'your_app_password'          # Google hisobingizdan olingan App Password
DEFAULT_FROM_EMAIL = f"CyberLab Judge <{EMAIL_HOST_USER}>"

# 🛠️ LOCALDA TEST QILISH UCHUN (Ixtiyoriy):
# Agar google parolni hali sozlamagan bo'lsangiz, xatoni oldini olish uchun 
# tepadagi SMTP qatorlarini o'chirib, pastdagi qatorni yoqib qo'ysangiz,
# xatlar terminalda (console) chiroyli matn bo'lib ko'rinadi:
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'