"""
Setări de producție (implicite pentru wsgi/asgi).
Obligatorii în .env: SECRET_KEY, ALLOWED_HOSTS, DATABASE_URL (PostgreSQL).
"""
import dj_database_url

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
