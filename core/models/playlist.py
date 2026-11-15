"""Modele: Playlist DJ (ascuns la lansare)."""
from django.db import models

from .invitatie import Invitatie


# ─── Faza 7.1 — DJ Playlist colaborativ ──────────────────────────────────────

class MelodieSugerate(models.Model):
    """Melodie sugerată de un invitat pentru DJ."""
    invitation  = models.ForeignKey(Invitatie, on_delete=models.CASCADE, related_name="melodii_sugerate")
    titlu       = models.CharField(max_length=300)
    artist      = models.CharField(max_length=300)
    mesaj_dj    = models.TextField(blank=True, max_length=500)
    sugerat_de  = models.CharField(max_length=255)
    votes       = models.PositiveIntegerField(default=0)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-votes", "created_at"]

    def __str__(self):
        return f"{self.artist} — {self.titlu}"


class VotMelodie(models.Model):
    """Un vot al unui invitat pe o melodie. Unicat per sesiune."""
    melodie     = models.ForeignKey(MelodieSugerate, on_delete=models.CASCADE, related_name="voturi")
    session_key = models.CharField(max_length=100)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("melodie", "session_key")
