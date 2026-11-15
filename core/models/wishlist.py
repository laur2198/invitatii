"""Modele: Wishlist (ascuns la lansare)."""
from django.db import models

from .invitatie import Invitatie


# ─── Faza 7.5 — Wishlist / Listă cadouri ─────────────────────────────────────

class ProdusWishlist(models.Model):
    invitation       = models.ForeignKey(Invitatie, on_delete=models.CASCADE, related_name="wishlist")
    titlu            = models.CharField(max_length=300)
    link             = models.URLField(blank=True)
    pret_estimativ   = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    imagine_url      = models.URLField(blank=True)
    rezervat         = models.BooleanField(default=False)
    rezervat_de      = models.CharField(max_length=255, blank=True)  # hidden from guests
    order            = models.PositiveIntegerField(default=0)
    created_at       = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "created_at"]

    def __str__(self):
        return self.titlu
