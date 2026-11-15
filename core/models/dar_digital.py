"""Modele: Dar digital (ascuns la lansare)."""
from django.db import models

from .invitatie import Invitatie

# ─── Faza 7.4 — Dar digital ──────────────────────────────────────────────────

class DarDigital(models.Model):
    """Configurare modul Dar digital pentru un eveniment."""
    invitation      = models.OneToOneField(Invitatie, on_delete=models.CASCADE, related_name="dar_digital")
    activ           = models.BooleanField(default=False)
    mesaj_intro     = models.TextField(blank=True, max_length=500,
                                       default="Dacă doriți să ne oferiți un dar simbolic, vă mulțumim din suflet!")
    sume_sugerate   = models.CharField(max_length=200, blank=True, default="50,100,200,500",
                                       help_text="Sume separate prin virgulă (RON)")
    moneda          = models.CharField(max_length=10, default="RON")
    # Stripe Connect sau direct (opțional)
    stripe_account  = models.CharField(max_length=100, blank=True,
                                       help_text="Stripe Connected Account ID (opțional)")

    def __str__(self):
        return f"DarDigital — {self.invitation}"

    @property
    def sume_list(self):
        try:
            return [int(s.strip()) for s in self.sume_sugerate.split(",") if s.strip().isdigit()]
        except (AttributeError, ValueError):  # sume_sugerate gol / None
            return [100, 200, 500]


class DaruriPrimite(models.Model):
    """Un dar primit prin Stripe Payment Intent."""
    STATUS_PENDING   = "pending"
    STATUS_PAID      = "paid"
    STATUS_FAILED    = "failed"
    STATUS_CHOICES   = [
        (STATUS_PENDING, "În așteptare"),
        (STATUS_PAID,    "Plătit"),
        (STATUS_FAILED,  "Eșuat"),
    ]

    invitation           = models.ForeignKey(Invitatie, on_delete=models.CASCADE, related_name="daruri_primite")
    nume_donator         = models.CharField(max_length=255)
    email_donator        = models.CharField(max_length=255, blank=True)
    mesaj                = models.TextField(blank=True, max_length=500)
    suma                 = models.DecimalField(max_digits=10, decimal_places=2)
    moneda               = models.CharField(max_length=10, default="RON")
    status               = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    stripe_payment_intent = models.CharField(max_length=200, blank=True)
    stripe_client_secret  = models.CharField(max_length=500, blank=True)
    created_at           = models.DateTimeField(auto_now_add=True)
    paid_at              = models.DateTimeField(null=True, blank=True)
    # Sync buget
    budget_item_created  = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.nume_donator} — {self.suma} {self.moneda}"

    def mark_paid(self):
        from django.utils import timezone
        self.status = self.STATUS_PAID
        self.paid_at = timezone.now()
        self.save(update_fields=["status", "paid_at"])
