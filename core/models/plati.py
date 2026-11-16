"""Modele: Pachete și plăți."""
from django.contrib.auth.models import User
from django.db import models

from .invitatie import Invitatie

# ─── SaaS — Plans & Purchases ────────────────────────────────────────────────

class Plan(models.Model):
    """Pachet/plan disponibil pentru cumpărare."""
    SLUG_ESENTIAL  = 'esential'
    SLUG_COMPLET   = 'complet'
    SLUG_PREMIUM   = 'premium'
    SLUG_GALERIE   = 'galerie'   # add-on (inactiv până la logica de add-on din S7)

    name           = models.CharField(max_length=100)
    slug           = models.SlugField(unique=True)
    description    = models.TextField(blank=True)
    price          = models.DecimalField(max_digits=8, decimal_places=2)
    currency       = models.CharField(max_length=10, default='RON')
    max_events     = models.PositiveIntegerField(default=1, help_text="Număr maxim de evenimente permise")
    max_gallery_mb = models.PositiveIntegerField(default=500, help_text="Spațiu galerie în MB")
    features_json  = models.JSONField(default=list, blank=True,
                                      help_text="Listă de features afișate pe pagina de prețuri")
    stripe_price_id = models.CharField(max_length=200, blank=True, help_text="Stripe Price ID (price_xxx)")
    is_active      = models.BooleanField(default=True)
    order          = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'price']

    def __str__(self):
        return f"{self.name} ({self.price} {self.currency})"


class Purchase(models.Model):
    """Înregistrare plată one-time: user cumpără un plan pentru un eveniment."""
    STATUS_PENDING   = 'pending'
    STATUS_PAID      = 'paid'
    STATUS_FAILED    = 'failed'
    STATUS_REFUNDED  = 'refunded'
    STATUS_CHOICES   = [
        (STATUS_PENDING,  'În așteptare'),
        (STATUS_PAID,     'Plătit'),
        (STATUS_FAILED,   'Eșuat'),
        (STATUS_REFUNDED, 'Rambursat'),
    ]
    TIP_PACHET  = 'pachet'    # primul pachet al invitației, preț întreg
    TIP_UPGRADE = 'upgrade'   # pachet superior: prețul țintă minus tot ce s-a plătit pentru invitație
    TIP_ADDON   = 'addon'     # add-on-ul Galerie (doar pe Esențial)
    TIP_CHOICES = [(TIP_PACHET, 'Pachet'), (TIP_UPGRADE, 'Upgrade'), (TIP_ADDON, 'Add-on')]

    # SET_NULL: plata rămâne și după ștergerea contului (obligație fiscală, B11).
    user                      = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='purchases'
    )
    # Cine a plătit, păstrat pe plată (completat la creare și la ștergerea contului).
    client_nume               = models.CharField(max_length=255, blank=True, default='')
    client_email              = models.EmailField(blank=True, default='')
    plan                      = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name='purchases')
    invitation                = models.ForeignKey(
        Invitatie, on_delete=models.SET_NULL, null=True, blank=True, related_name='purchases'
    )
    status                    = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    tip                       = models.CharField(max_length=10, choices=TIP_CHOICES, default=TIP_PACHET)
    amount                    = models.DecimalField(max_digits=8, decimal_places=2)
    currency                  = models.CharField(max_length=10, default='RON')
    stripe_session_id         = models.CharField(max_length=300, blank=True)
    stripe_payment_intent_id  = models.CharField(max_length=300, blank=True)
    receipt_sent              = models.BooleanField(default=False)
    created_at                = models.DateTimeField(auto_now_add=True)
    paid_at                   = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Purchase #{self.id} — {self.user} — {self.plan} — {self.status}"

    def mark_paid(self, payment_intent_id: str = ''):
        from django.utils import timezone
        self.status = self.STATUS_PAID
        self.paid_at = timezone.now()
        if payment_intent_id:
            self.stripe_payment_intent_id = payment_intent_id
        self.save(update_fields=['status', 'paid_at', 'stripe_payment_intent_id'])


class EvenimentStripe(models.Model):
    """Evenimentele de webhook deja procesate: Stripe poate retrimite același eveniment (idempotență)."""
    id = models.CharField(primary_key=True, max_length=255)  # evt_...
    tip = models.CharField(max_length=100)
    primit_la = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-primit_la']

    def __str__(self):
        return f"{self.tip} {self.id}"
