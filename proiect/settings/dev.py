"""
Setări pentru dezvoltare locală (implicite pentru manage.py).
SQLite (sau DATABASE_URL), email în consolă, DEBUG pornit (poate fi oprit cu DEBUG=False în .env).
"""
import dj_database_url

from .base import *  # noqa: F401,F403
from .base import BASE_DIR, LOGGING, config

DEBUG = config('DEBUG', default=True, cast=bool)

# SQLite implicit; DATABASE_URL (opțional) → altă bază, ex. PostgreSQL în CI, ca în producție.
DATABASES = {
    'default': dj_database_url.parse(config('DATABASE_URL', default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}"))
}

LOGGING['loggers']['core']['level'] = 'DEBUG' if DEBUG else 'INFO'
