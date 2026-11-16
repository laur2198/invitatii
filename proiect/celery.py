"""Aplicația Celery (worker + beat). Broker: Redis (CELERY_BROKER_URL). Pornire: deploy/systemd/."""
import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "proiect.settings.prod")

app = Celery("proiect")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
