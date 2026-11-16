"""Modele: Șabloanele de invitație (catalog)."""
from django.db import models
from django.db.models import Q

from core.stocare import ZONA_PUBLICA


class Templates(models.Model):
    TITLURI_CATEGORII = [
        ("nunta", "Nunta"),
        ("botez", "Botez"),
        ("majorat", "Majorat"),
        ("aniversare", "Aniversare"),
        ("eveniment", "Eveniment"),
    ]

    STILURI = [
        ("minimal", "Minimal"),
        ("floral", "Floral"),
        ("modern", "Modern"),
        ("luxury", "Luxury"),
    ]

    titlu = models.CharField(max_length=255, blank=True)
    alias = models.CharField(max_length=255, blank=True)
    categorie = models.CharField(max_length=20, choices=TITLURI_CATEGORII, blank=True, null=True)
    stil = models.CharField(max_length=20, choices=STILURI, blank=True, null=True)
    descriere = models.TextField(blank=True, null=True)
    pret = models.DecimalField(max_digits=7, decimal_places=2, blank=True, null=True)
    imagine = models.ImageField(storage=ZONA_PUBLICA, blank=True, null=True)
    template_url = models.CharField(max_length=255, blank=True, null=True)
    # B12: un șablon premium se poate alege și previzualiza de oricine, dar se publică doar cu Premium.
    # Niciun șablon nu e marcat acum — se decide în S5, la șabloanele noi (decizie 2026-11-16).
    premium = models.BooleanField(default=False)

    def __str__(self):
        return self.titlu or "Template fara titlu"

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["alias"],
                condition=~Q(alias=""),
                name="unique_template_alias",
            )
        ]
