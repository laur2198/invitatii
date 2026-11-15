"""Modele: Sondaje (ascuns la lansare)."""
from django.db import models

from .invitatie import Invitatie

# ─── Faza 7.2 — Sondaje & Votare ─────────────────────────────────────────────

class Sondaj(models.Model):
    TIP_CHOICES = [
        ("simpla",   "Alegere simplă"),
        ("multipla", "Alegere multiplă"),
        ("rating",   "Rating 1–5"),
        ("text",     "Text liber"),
    ]
    invitation  = models.ForeignKey(Invitatie, on_delete=models.CASCADE, related_name="sondaje")
    intrebare   = models.CharField(max_length=500)
    tip         = models.CharField(max_length=20, choices=TIP_CHOICES, default="simpla")
    activ       = models.BooleanField(default=True)
    expira_la   = models.DateTimeField(null=True, blank=True)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.intrebare


class OptiuneSondaj(models.Model):
    sondaj = models.ForeignKey(Sondaj, on_delete=models.CASCADE, related_name="optiuni")
    text   = models.CharField(max_length=300)
    order  = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order"]


class RaspunsSondaj(models.Model):
    sondaj       = models.ForeignKey(Sondaj, on_delete=models.CASCADE, related_name="raspunsuri_sondaj")
    optiune      = models.ForeignKey(OptiuneSondaj, on_delete=models.CASCADE, null=True, blank=True,
                                     related_name="raspunsuri")
    raspuns_text = models.TextField(blank=True)
    rating       = models.PositiveSmallIntegerField(null=True, blank=True)
    session_key  = models.CharField(max_length=100)
    created_at   = models.DateTimeField(auto_now_add=True)
