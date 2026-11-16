"""Modele: Invitați: grupuri și răspunsuri RSVP."""
from django.db import models

from .galerie import GalleryAccessToken
from .invitatie import Invitatie


class GrupInvitati(models.Model):
    invitatie = models.ForeignKey(Invitatie, on_delete=models.CASCADE, related_name="grupuri")
    nume = models.CharField(max_length=100)
    culoare = models.CharField(max_length=7, default="#172a1e", help_text="Culoare hex (#rrggbb)")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("invitatie", "nume")
        ordering = ["nume"]

    def __str__(self):
        return self.nume


class Raspunsuri(models.Model):
    RASPUNS_DA    = "da"
    RASPUNS_NU    = "nu"
    RASPUNS_POATE = "poate"
    RASPUNS_CHOICES = [
        (RASPUNS_DA,    "Da, vin!"),
        (RASPUNS_NU,    "Nu pot veni"),
        (RASPUNS_POATE, "Poate vin"),
    ]
    MENIU_STANDARD   = "standard"
    MENIU_VEGETARIAN = "vegetarian"
    MENIU_VEGAN      = "vegan"
    MENIU_FARA_GLUTEN = "fara_gluten"
    MENIU_CHOICES = [
        (MENIU_STANDARD,    "Standard"),
        (MENIU_VEGETARIAN,  "Vegetarian"),
        (MENIU_VEGAN,       "Vegan"),
        (MENIU_FARA_GLUTEN, "Fără gluten"),
    ]

    invitatie = models.ForeignKey(Invitatie, on_delete=models.CASCADE, related_name="raspunsuri")
    gallery_access_token = models.ForeignKey(
        GalleryAccessToken,
        on_delete=models.SET_NULL,
        related_name="responses",
        blank=True,
        null=True,
    )
    # Legacy boolean kept for aggregation queries; set from `raspuns`
    confirmare = models.BooleanField()
    raspuns = models.CharField(
        max_length=10, choices=RASPUNS_CHOICES, default=RASPUNS_DA,
        help_text="Da / Nu / Poate"
    )
    nume = models.CharField(max_length=255, blank=True)
    prenume = models.CharField(max_length=255, blank=True)
    email = models.EmailField(blank=True, default="")
    numar_persoane = models.IntegerField()
    meniu = models.CharField(max_length=20, choices=MENIU_CHOICES, blank=True, default="")
    alergii = models.CharField(max_length=500, blank=True, default="")
    mesaj = models.CharField(max_length=1255, blank=True)
    is_present = models.BooleanField(default=False, help_text="Marcat prezent fizic în ziua evenimentului")
    grupuri = models.ManyToManyField(GrupInvitati, blank=True, related_name="membri")
    created_at = models.DateTimeField(auto_now_add=True)
