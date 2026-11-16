"""Modele: Planul de mese."""
from django.contrib.auth.models import User
from django.db import models

from .invitatie import Invitatie


class SeatingPlan(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="seating_plans")
    invitatie = models.ForeignKey(
        Invitatie,
        on_delete=models.CASCADE,
        related_name="seating_plans",
        blank=True,
        null=True,
    )
    data = models.JSONField(default=dict, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("owner", "invitatie")
        ordering = ["-updated_at"]

    def __str__(self):
        target = str(self.invitatie) if self.invitatie else "implicit"
        return f"SeatingPlan({self.owner.username} -> {target})"
