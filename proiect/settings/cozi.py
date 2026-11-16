"""Setări Celery (task-uri în fundal + programări pe beat). Importat de base.py; prod.py setează brokerul."""
import os
from pathlib import Path

from celery.schedules import crontab
from decouple import AutoConfig

config = AutoConfig(search_path=os.environ.get("ENV_DIR", str(Path(__file__).resolve().parent.parent.parent)))

# Fără broker (dev/teste) task-urile rulează sincron, în procesul care le cheamă.
CELERY_BROKER_URL = config('CELERY_BROKER_URL', default='')
CELERY_TASK_ALWAYS_EAGER = not CELERY_BROKER_URL
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_TASK_ACKS_LATE = True
CELERY_TASK_REJECT_ON_WORKER_LOST = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_TASK_TIME_LIMIT = 300
CELERY_TASK_SOFT_TIME_LIMIT = 240
CELERY_TIMEZONE = 'Europe/Bucharest'
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_BACKEND = None  # nu folosim rezultatele task-urilor

# Toate programările periodice (înlocuiesc cron-ul). Backup-ul bazei NU e aici: rulează din systemd
# (deploy/systemd/fiori-backup.timer), ca să meargă și când aplicația e căzută.
CELERY_BEAT_SCHEDULE = {
    'raport-post-eveniment': {
        'task': 'core.tasks.rapoarte_post_eveniment',
        'schedule': crontab(hour=10, minute=0),
    },
    'curata-uploaduri-abandonate': {
        'task': 'core.tasks.curata_uploaduri_abandonate',
        'schedule': crontab(hour=4, minute=10),
    },
    # S8: singura ștergere automată de date ale clienților — limită pe rulare + alertă Sentry (services/…)
    'pastrare-galerie': {
        'task': 'core.tasks.pastrare_galerie',
        'schedule': crontab(hour=5, minute=40),
    },
    'curata-sesiuni-expirate': {
        'task': 'core.tasks.curata_sesiuni',
        'schedule': crontab(hour=3, minute=30),
    },
}
