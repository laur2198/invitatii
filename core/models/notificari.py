"""Modele: Notificări in-app."""
from django.contrib.auth.models import User
from django.db import models

from .invitatie import Invitatie


# ---------------------------------------------------------------------------
# Notificări in-app
# ---------------------------------------------------------------------------

class Notificare(models.Model):
    TIP_RSVP          = "rsvp_nou"
    TIP_FOTO          = "foto_noua"
    TIP_PRIMA_VIZITA  = "prima_vizualizare"
    TIP_RAPORT        = "raport"
    TIP_PLATA         = "plata"
    TIP_BUN_VENIT     = "bun_venit"
    TIP_COLABORATOR   = "colaborator"
    TIP_SISTEM        = "sistem"

    TIPURI = [
        (TIP_RSVP,         "RSVP nou"),
        (TIP_FOTO,         "Fotografie/video nouă"),
        (TIP_PRIMA_VIZITA, "Prima vizualizare"),
        (TIP_RAPORT,       "Raport eveniment"),
        (TIP_PLATA,        "Plată confirmată"),
        (TIP_BUN_VENIT,    "Bun venit"),
        (TIP_COLABORATOR,  "Colaborator acceptat"),
        (TIP_SISTEM,       "Sistem"),
    ]

    user       = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notificari")
    tip        = models.CharField(max_length=30, choices=TIPURI, default=TIP_SISTEM)
    titlu      = models.CharField(max_length=255)
    mesaj      = models.TextField(blank=True)
    link       = models.CharField(max_length=500, blank=True)
    citita     = models.BooleanField(default=False, db_index=True)
    invitation = models.ForeignKey(
        "Invitatie", on_delete=models.CASCADE,
        null=True, blank=True, related_name="notificari"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Notificare"
        verbose_name_plural = "Notificări"
        indexes = [
            # Badge count: filter(user=X, citita=False).count() — folosit la fiecare request
            models.Index(fields=["user", "citita"], name="notif_user_citita_idx"),
        ]

    def __str__(self):
        return f"[{self.tip}] {self.titlu} → {self.user_id}"
