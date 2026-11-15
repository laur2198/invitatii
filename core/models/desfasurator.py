"""Modele: Desfășurătorul evenimentului."""
from django.db import models

from .invitatie import Invitatie


# ─── Faza 5.4 — Timeline / Desfășurător ──────────────────────────────────────

class MomentEveniment(models.Model):
    """Un moment din desfășurătorul evenimentului."""
    invitation  = models.ForeignKey(Invitatie, on_delete=models.CASCADE, related_name="momente")
    titlu       = models.CharField(max_length=200)
    ora         = models.TimeField()
    descriere   = models.TextField(blank=True)
    responsabil = models.CharField(max_length=200, blank=True)
    order       = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["ora", "order"]

    def __str__(self):
        return f"{self.ora} — {self.titlu}"
