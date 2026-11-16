"""
Setări de producție (implicite pentru wsgi/asgi).
Obligatorii în .env: SECRET_KEY, ALLOWED_HOSTS, DATABASE_URL (PostgreSQL), REDIS_URL.
"""
import copy
import os

import dj_database_url
from botocore.config import Config as BotoConfig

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

# ── Fișiere încărcate: Cloudflare R2 (S3), două bucket-uri (core/stocare.py) ──
# Obligatorii: R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_BUCKET_PUBLIC, R2_BUCKET_PRIVAT.
_R2 = {
    'endpoint_url': f"https://{config('R2_ACCOUNT_ID')}.r2.cloudflarestorage.com",
    'access_key': config('R2_ACCESS_KEY_ID'),
    'secret_key': config('R2_SECRET_ACCESS_KEY'),
    'region_name': 'auto',
    'signature_version': 's3v4',
    'default_acl': None,       # R2 nu are ACL-uri; accesul public e dat de domeniul legat de bucket
    'file_overwrite': False,   # nume unic la coliziune, ca pe disc
    # Timeout-uri scurte: o cerere care așteaptă R2 nu trebuie să blocheze un worker gunicorn (și /healthz/).
    'client_config': BotoConfig(connect_timeout=3, read_timeout=10, retries={'max_attempts': 2}),
}
R2_URL_EXPIRA = config('R2_URL_EXPIRA', default=3600, cast=int)
STORAGES = {
    **STORAGES,  # noqa: F405 — staticfiles rămâne (WhiteNoise)
    'public': {'BACKEND': 'storages.backends.s3.S3Storage', 'OPTIONS': {
        **_R2,
        'bucket_name': config('R2_BUCKET_PUBLIC'),
        'custom_domain': config('R2_DOMENIU_PUBLIC', default='media.fioriuniti.ro'),
        'querystring_auth': False,
        'object_parameters': {'CacheControl': 'public, max-age=31536000, immutable'},
    }},
    'privat': {'BACKEND': 'storages.backends.s3.S3Storage', 'OPTIONS': {
        **_R2,
        'bucket_name': config('R2_BUCKET_PRIVAT'),
        'querystring_auth': True,
        'querystring_expire': R2_URL_EXPIRA,
        'object_parameters': {'CacheControl': 'private, max-age=3600'},
    }},
}
STORAGES['default'] = STORAGES['privat']  # orice câmp fără zonă explicită ajunge în privat

# Upload direct în galerie (S8): browserul face PUT pe endpoint-ul R2 al bucket-ului privat (URL semnat).
# Ambele forme de adresare (path: cont.r2…/bucket, virtual-host: bucket.cont.r2…) — boto3 o alege singur.
_R2_ENDPOINT = _R2['endpoint_url']
_R2_GAZDA = _R2_ENDPOINT.removeprefix('https://')
CONTENT_SECURITY_POLICY_REPORT_ONLY = copy.deepcopy(CONTENT_SECURITY_POLICY_REPORT_ONLY)  # noqa: F405
CONTENT_SECURITY_POLICY_REPORT_ONLY['DIRECTIVES']['connect-src'] += [_R2_ENDPOINT, f"https://*.{_R2_GAZDA}"]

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
# /healthz/ e verificat și local de deploy.sh (curl http://127.0.0.1:8000, fără X-Forwarded-Proto).
SECURE_REDIRECT_EXEMPT = [r'^healthz/$']
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'

# ── Sentry (erori) ───────────────────────────────────────────────────────────
# SENTRY_ENVIRONMENT: implicit după modulul de setări (proiect.settings.staging → staging, altfel prod).
# Inițializarea se face aici, deci staging.py (care importă prod) nu o poate suprascrie după.
_MEDIU = 'staging' if os.environ.get('DJANGO_SETTINGS_MODULE', '').endswith('.staging') else 'prod'
SENTRY_ENVIRONMENT = config('SENTRY_ENVIRONMENT', default=_MEDIU)
init_sentry(
    config('SENTRY_DSN', default=''),
    environment=SENTRY_ENVIRONMENT,
    release=config('SENTRY_RELEASE', default=''),
    traces_sample_rate=config('SENTRY_TRACES_SAMPLE_RATE', default=0.0, cast=float),
)
