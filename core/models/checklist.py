"""Modele: Checklist de organizare."""
from django.db import models

from .invitatie import Invitatie

# ─── Faza 5.3 — Checklist organizare ─────────────────────────────────────────

class ChecklistTask(models.Model):
    """Task din checklist-ul de organizare al unui eveniment."""
    invitation   = models.ForeignKey(Invitatie, on_delete=models.CASCADE, related_name="checklist_tasks")
    titlu        = models.CharField(max_length=300)
    deadline     = models.DateField(null=True, blank=True)
    completed    = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    order        = models.PositiveIntegerField(default=0)
    created_at   = models.DateTimeField(auto_now_add=True)
    assignee_name = models.CharField(max_length=200, blank=True, default="")
    # Sarcinile generate (onboarding / sugestii): termenul relativ la data nunții, ca să se recalculeze când
    # se schimbă data (estimată → exactă). Gol = sarcină adăugată manual, termenul nu se atinge.
    luni_inainte = models.SmallIntegerField(null=True, blank=True)
    zile_inainte = models.SmallIntegerField(default=0)  # negativ = după nuntă
    detalii = models.TextField(blank=True, default="")  # explicația sarcinii (ex. termenele de la Starea Civilă)

    class Meta:
        ordering = ["order", "created_at"]

    def __str__(self):
        return self.titlu
