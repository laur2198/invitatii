"""
Setări pentru dezvoltare locală (implicite pentru manage.py).
SQLite, email în consolă, DEBUG pornit (poate fi oprit cu DEBUG=False în .env).
"""
from .base import *  # noqa: F401,F403
from .base import BASE_DIR, LOGGING, config

DEBUG = config('DEBUG', default=True, cast=bool)

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

LOGGING['loggers']['core']['level'] = 'DEBUG' if DEBUG else 'INFO'
