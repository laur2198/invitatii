"""Modele: Transport și cazare (ascuns la lansare)."""
from django.db import models

from .invitatie import Invitatie


# ─── Faza 5.5 — Transport & Cazare ───────────────────────────────────────────

class TransportInfo(models.Model):
    """Informații logistice pentru un eveniment (shuttle, parcare, hoteluri)."""
    invitation       = models.OneToOneField(Invitatie, on_delete=models.CASCADE, related_name="transport_info")
    # Shuttle
    shuttle_activ    = models.BooleanField(default=False)
    shuttle_detalii  = models.TextField(blank=True, help_text="Ore plecare, punct plecare, capacitate etc.")
    # Parcare
    parcare_activ    = models.BooleanField(default=False)
    parcare_detalii  = models.TextField(blank=True)
    parcare_maps_url = models.URLField(blank=True)
    parcare_gratuita = models.BooleanField(default=True)
    parcare_locuri   = models.PositiveIntegerField(null=True, blank=True)
    # Info general
    info_general     = models.TextField(blank=True, help_text="Info suplimentar afișat în mini-site.")

    def __str__(self):
        return f"Transport — {self.invitation}"


class HotelRecomandat(models.Model):
    """Hotel recomandat invitaților pentru un eveniment."""
    transport_info    = models.ForeignKey(TransportInfo, on_delete=models.CASCADE, related_name="hoteluri")
    nume             = models.CharField(max_length=200)
    adresa           = models.CharField(max_length=300, blank=True)
    distanta_km      = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    link_rezervare   = models.URLField(blank=True)
    pret_estimativ   = models.CharField(max_length=100, blank=True, help_text="Ex: de la 250 lei/noapte")
    order            = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order"]

    def __str__(self):
        return self.nume
