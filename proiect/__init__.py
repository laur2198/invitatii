# Celery se încarcă odată cu Django, ca @shared_task să folosească aplicația proiectului.
from .celery import app as celery_app

__all__ = ("celery_app",)
