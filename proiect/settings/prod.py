"""
Setări de producție (implicite pentru wsgi/asgi).
Obligatorii în .env: SECRET_KEY, ALLOWED_HOSTS, DATABASE_URL (PostgreSQL), REDIS_URL.
"""
import dj_database_url

from proiect.sentry import init_sentry

from .base import *  # noqa: F401,F403
from .base import Csv, config

DEBUG = False

# Fără valoare implicită: un server fără ALLOWED_HOSTS / DATABASE_URL nu pornește.
ALLOWED_HOSTS = config('ALLOWED_HOSTS', cast=Csv())

DATABASES = {
    'default': dj_database_url.parse(
        config('DATABASE_URL'),
        conn_max_age=600,
        conn_health_checks=True,
    )
}

# Redis obligatoriu: cache comun (rate limit — B25) și broker Celery. Fără REDIS_URL serverul nu pornește.
REDIS_URL = config('REDIS_URL')
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': REDIS_URL,
        'KEY_PREFIX': 'fiori',
        'TIMEOUT': 300,
    }
}
CELERY_BROKER_URL = config('CELERY_BROKER_URL', default=REDIS_URL.rsplit('/', 1)[0] + '/1')
CELERY_TASK_ALWAYS_EAGER = False

# IP-ul real al clientului (B25): nginx îl pune în X-Real-IP, din CF-Connecting-IP, doar pentru cererile
# venite de la IP-urile Cloudflare (deploy/nginx). REMOTE_ADDR e mereu 127.0.0.1 (nginx → gunicorn).
RATELIMIT_IP_META_KEY = 'HTTP_X_REAL_IP'

# Forțat pe SMTP: un EMAIL_BACKEND=console rămas în .env nu trebuie să „înghită” emailurile în prod.
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'

# ── Securitate HTTPS ─────────────────────────────────────────────────────────
# B24: Cloudflare → nginx (HTTPS) → gunicorn (HTTP local). Fără SECURE_PROXY_SSL_HEADER,
# Django vede fiecare cerere ca HTTP și SECURE_SSL_REDIRECT o redirecționează la infinit.
# nginx SUPRASCRIE mereu antetul (`proxy_set_header X-Forwarded-Proto $scheme`, deploy/nginx),
# deci clientul nu îl poate falsifica; gunicorn ascultă doar pe 127.0.0.1.
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
USE_X_FORWARDED_HOST = False  # Host vine de la nginx (proxy_set_header Host $host)
CSRF_TRUSTED_ORIGINS = config(
    'CSRF_TRUSTED_ORIGINS', cast=Csv(),
    default=','.join(f'https://{h}' for h in ALLOWED_HOSTS if h and not h.startswith('.')),
)
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'

# ── Sentry (erori) ───────────────────────────────────────────────────────────
# SENTRY_ENVIRONMENT: prod | staging (staging.py îl setează pe staging). Fără DSN, Sentry e oprit.
SENTRY_ENVIRONMENT = config('SENTRY_ENVIRONMENT', default='prod')
init_sentry(
    config('SENTRY_DSN', default=''),
    environment=SENTRY_ENVIRONMENT,
    release=config('SENTRY_RELEASE', default=''),
    traces_sample_rate=config('SENTRY_TRACES_SAMPLE_RATE', default=0.0, cast=float),
)
