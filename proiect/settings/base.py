"""
Fiori Uniti — setări comune tuturor mediilor.
Mediile: proiect/settings/dev.py (local, implicit pentru manage.py) și
proiect/settings/prod.py (implicit pentru wsgi/asgi). Valorile sensibile vin din .env.
"""

import os
from pathlib import Path

from decouple import AutoConfig, Csv

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # proiect/settings/base.py → rădăcina

# .env din rădăcina proiectului; ENV_DIR (opțional) indică alt director — folosit de teste,
# ca să nu depindă de .env-ul local al dezvoltatorului.
config = AutoConfig(search_path=os.environ.get("ENV_DIR", str(BASE_DIR)))

# ── Securitate ────────────────────────────────────────────────────────────────
SECRET_KEY = config('SECRET_KEY')
DEBUG = False  # dev.py îl pornește; prod.py îl ține oprit
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1', cast=Csv())

# ── Aplicații ─────────────────────────────────────────────────────────────────
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sites',
    'django.contrib.sitemaps',

    'core',

    'allauth',
    'allauth.account',
    'allauth.socialaccount',
    'allauth.socialaccount.providers.google',
    'allauth.socialaccount.providers.facebook',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'allauth.account.middleware.AccountMiddleware',
    'csp.middleware.CSPMiddleware',
]

ROOT_URLCONF = 'proiect.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.template.context_processors.tz',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'core.context_processors.sidebar_invitations',
                'core.context_processors.global_settings',
                'core.context_processors.features',
            ],
        },
    },
]

WSGI_APPLICATION = 'proiect.wsgi.application'

# ── Baza de date: definită per mediu (dev: SQLite, prod: DATABASE_URL) ──────────

# ── Parole ────────────────────────────────────────────────────────────────────
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# ── Internaționalizare ────────────────────────────────────────────────────────
LANGUAGE_CODE = 'ro-ro'
TIME_ZONE = 'Europe/Bucharest'
USE_I18N = True
USE_TZ = True

# ── Fișiere statice ───────────────────────────────────────────────────────────
STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'core' / 'static']
STORAGES = {
    # Fișierele încărcate — două zone (core/stocare.py), alese pe câmp. Dev: ambele pe disc local
    # (MEDIA_ROOT). Prod (prod.py): R2, zona publică pe media.fioriuniti.ro, cea privată cu URL semnat.
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "public": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "privat": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

# ── Cache și cozi (Redis) ─────────────────────────────────────────────────────
# Dev/teste: cache local în memorie. Prod: Redis obligatoriu (prod.py) — contoarele de rate limit
# trebuie să fie comune tuturor worker-ilor gunicorn (B25).
REDIS_URL = config('REDIS_URL', default='')
CACHES = {'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}}

# Celery (task-uri în fundal, beat): proiect/settings/cozi.py.
from .cozi import *  # noqa: E402,F401,F403

# ── Media ─────────────────────────────────────────────────────────────────────
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# ── Teste ─────────────────────────────────────────────────────────────────────
# Setări comune de test (fără redirect HTTPS, statice fără manifest): vezi runner-ul.
TEST_RUNNER = 'core.tests.runner.RunnerFioriUniti'

# ── Primary key ───────────────────────────────────────────────────────────────
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ── Auth ──────────────────────────────────────────────────────────────────────
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'dashboard'

AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
    'allauth.account.auth_backends.AuthenticationBackend',
]

# ── django.contrib.sites ──────────────────────────────────────────────────────
SITE_ID = config('SITE_ID', default=1, cast=int)

# ── django-allauth ────────────────────────────────────────────────────────────
ACCOUNT_LOGIN_METHODS = {'email', 'username'}
ACCOUNT_SIGNUP_FIELDS = ['email*', 'username*', 'password1*', 'password2*']
ACCOUNT_EMAIL_VERIFICATION = 'optional'   # nu blochează accesul; e cerută la plată (și la publicare, S7)
ACCOUNT_LOGIN_REDIRECT_URL = 'dashboard'
ACCOUNT_LOGOUT_REDIRECT_URL = 'home'
ACCOUNT_EMAIL_SUBJECT_PREFIX = 'Fiori Uniti — '  # implicit „[<Site.name>] ” (B69)
ACCOUNT_ADAPTER = 'core.adaptoare.AdaptorCont'   # link de confirmare din SITE_URL, trimitere prin Celery
ACCOUNT_CONFIRM_EMAIL_ON_GET = True
ACCOUNT_EMAIL_CONFIRMATION_AUTHENTICATED_REDIRECT_URL = 'dashboard'
# B20: unire automată la același email DOAR pentru Google (emailul e verificat de Google). Facebook nu
# garantează verificarea → fără unire automată (risc de preluare a contului); userul se loghează și
# conectează Facebook din „Conturi conectate”. EMAIL_AUTHENTICATION global rămâne False (altfel s-ar
# aplica tuturor providerilor).
SOCIALACCOUNT_EMAIL_AUTHENTICATION = False
SOCIALACCOUNT_EMAIL_AUTHENTICATION_AUTO_CONNECT = True

SOCIALACCOUNT_PROVIDERS = {
    'google': {
        'SCOPE': ['profile', 'email'],
        'AUTH_PARAMS': {'access_type': 'online'},
        'OAUTH_PKCE_ENABLED': True,
        'EMAIL_AUTHENTICATION': True,
        'APP': {
            'client_id': config('GOOGLE_CLIENT_ID', default=''),
            'secret': config('GOOGLE_CLIENT_SECRET', default=''),
        },
    },
    'facebook': {
        'METHOD': 'oauth2',
        'SCOPE': ['email', 'public_profile'],
        'FIELDS': ['id', 'email', 'name', 'first_name', 'last_name'],
        'EMAIL_AUTHENTICATION': False,
        'VERIFIED_EMAIL': False,
        'APP': {
            'client_id': config('FACEBOOK_APP_ID', default=''),
            'secret': config('FACEBOOK_APP_SECRET', default=''),
        },
    },
}

# ── Email ─────────────────────────────────────────────────────────────────────
EMAIL_BACKEND = config(
    'EMAIL_BACKEND',
    default='django.core.mail.backends.console.EmailBackend',
)
EMAIL_HOST = config('EMAIL_HOST', default='smtp.brevo.com')
EMAIL_PORT = config('EMAIL_PORT', default=587, cast=int)
EMAIL_USE_TLS = config('EMAIL_USE_TLS', default=True, cast=bool)
EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')
DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default='Fiori Uniti <noreply@fioriuniti.ro>')
SERVER_EMAIL = DEFAULT_FROM_EMAIL

# ── Stripe ────────────────────────────────────────────────────────────────────
STRIPE_PUBLIC_KEY = config('STRIPE_PUBLIC_KEY', default='')
STRIPE_SECRET_KEY = config('STRIPE_SECRET_KEY', default='')
STRIPE_WEBHOOK_SECRET = config('STRIPE_WEBHOOK_SECRET', default='')

# ── Cloudflare Turnstile (anti-robot) ─────────────────────────────────────────
# Fără chei (dev) verificarea e sărită; în prod `check --deploy` le cere (core/checks.py).
TURNSTILE_SITE_KEY = config('TURNSTILE_SITE_KEY', default='')
TURNSTILE_SECRET_KEY = config('TURNSTILE_SECRET_KEY', default='')

# ── Support ───────────────────────────────────────────────────────────────────
SUPPORT_WHATSAPP_NUMBER = config('SUPPORT_WHATSAPP_NUMBER', default='')
SITE_URL = config('SITE_URL', default='http://localhost:8000')

# ── Logging ───────────────────────────────────────────────────────────────────
LOGS_DIR = BASE_DIR / 'logs'
LOGS_DIR.mkdir(exist_ok=True)

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
        'simple': {
            'format': '{levelname} {asctime} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'simple',
            'stream': 'ext://sys.stdout',
        },
        'file_general': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': LOGS_DIR / 'general.log',
            'maxBytes': 5 * 1024 * 1024,  # 5 MB
            'backupCount': 5,
            'formatter': 'verbose',
        },
        'file_errors': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': LOGS_DIR / 'errors.log',
            'maxBytes': 5 * 1024 * 1024,
            'backupCount': 5,
            'level': 'ERROR',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console', 'file_general'],
        'level': 'INFO',
    },
    'loggers': {
        'django': {
            'handlers': ['console', 'file_general', 'file_errors'],
            'level': 'INFO',
            'propagate': False,
        },
        'core': {
            'handlers': ['console', 'file_general', 'file_errors'],
            'level': 'DEBUG' if DEBUG else 'INFO',
            'propagate': False,
        },
        'stripe': {
            'handlers': ['console', 'file_general'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}

# ── Content Security Policy (django-csp) ──────────────────────────────────────
CSP_INCLUDE_NONCE_IN = ['script-src', 'style-src']
CSP_DEFAULT_SRC = ("'self'",)
CSP_SCRIPT_SRC = (
    "'self'",
    "https://js.stripe.com",
    "https://cdn.jsdelivr.net",
)
CSP_STYLE_SRC = (
    "'self'",
    "'unsafe-inline'",   # inline styles în template-uri (style attr + <style> blocks)
    "https://fonts.googleapis.com",
)
CSP_FONT_SRC = (
    "'self'",
    "https://fonts.gstatic.com",
)
CSP_IMG_SRC = (
    "'self'",
    "data:",
    "https:",
)
CSP_FRAME_SRC = (
    "'self'",
    "https://js.stripe.com",
)
CSP_CONNECT_SRC = (
    "'self'",
    "https://api.stripe.com",
)
CSP_OBJECT_SRC = ("'none'",)
CSP_BASE_URI = ("'self'",)

# ── Constante aplicație (pot fi suprascrise prin .env) ───────────────────────
FREE_EVENTS_ALLOWED = config('FREE_EVENTS_ALLOWED', default=1, cast=int)
GALLERY_MAX_FILE_SIZE = config('GALLERY_MAX_FILE_SIZE', default=25 * 1024 * 1024, cast=int)  # 25 MB
GALLERY_MAX_FILES_PER_REQUEST = config('GALLERY_MAX_FILES_PER_REQUEST', default=10, cast=int)
GALLERY_MAX_MEDIA_PER_INVITATION = config('GALLERY_MAX_MEDIA_PER_INVITATION', default=500, cast=int)
GALLERY_MEDIA_PAGE_SIZE = config('GALLERY_MEDIA_PAGE_SIZE', default=16, cast=int)
