"""
Staging (staging.fioriuniti.ro): exact ca producția, plus noindex global și parolă (Basic Auth).
DJANGO_SETTINGS_MODULE=proiect.settings.staging. Folosește propria bază, propriul Redis (altă bază
numerică) și propriile bucket-uri R2 — vezi deploy/CE_FACE_LAURENTIU.md.
Obligatorii în plus față de prod: STAGING_UTILIZATOR, STAGING_PAROLA.
"""
from .prod import *  # noqa: F401,F403
from .prod import MIDDLEWARE, config

STAGING = True
STAGING_UTILIZATOR = config('STAGING_UTILIZATOR')
STAGING_PAROLA = config('STAGING_PAROLA')

# Imediat după SecurityMiddleware: niciun conținut nu iese fără parolă (și fără X-Robots-Tag).
MIDDLEWARE = [MIDDLEWARE[0], 'core.middleware_staging.ProtectieStaging', *MIDDLEWARE[1:]]
