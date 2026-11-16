"""Modele: Planul de mese — unul per invitație (B86), comun mirilor și colaboratorilor."""
from django.contrib.auth.models import User
from django.db import models

from .invitatie import Invitatie


class SeatingPlan(models.Model):
    invitatie = models.OneToOneField(Invitatie, on_delete=models.CASCADE, related_name="plan_mese")
    data = models.JSONField(default=dict, blank=True)
    # Cine a salvat ultima dată (informativ); planul rămâne și după ștergerea contului lui.
    actualizat_de = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="planuri_mese_actualizate",
    )
    # Se mărește la fiecare salvare; o salvare făcută peste o versiune mai veche e refuzată (409), ca doi oameni
    # care editează în același timp să nu-și suprascrie munca fără să știe.
    versiune = models.PositiveIntegerField(default=1)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"SeatingPlan({self.invitatie_id})"
