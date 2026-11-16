"""Jurnalizare (logging): consolă + fișiere rotative în logs/. Importat de base.py.
GDPR: nu se loghează emailuri sau date ale invitaților în clar (vezi CLAUDE.md)."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent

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
    # B92: codul QR al galeriei și tokenurile invitaților (`cod=`, `token=`) nu ajung în loguri.
    'filters': {
        'ascunde_secrete': {'()': 'proiect.ascundere.AscundeSecrete'},
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'filters': ['ascunde_secrete'],
            'formatter': 'simple',
            'stream': 'ext://sys.stdout',
        },
        'file_general': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': LOGS_DIR / 'general.log',
            'filters': ['ascunde_secrete'],
            'maxBytes': 5 * 1024 * 1024,  # 5 MB
            'backupCount': 5,
            'formatter': 'verbose',
        },
        'file_errors': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': LOGS_DIR / 'errors.log',
            'filters': ['ascunde_secrete'],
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
            'level': 'INFO',  # dev.py îl coboară la DEBUG
            'propagate': False,
        },
        'stripe': {
            'handlers': ['console', 'file_general'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}

