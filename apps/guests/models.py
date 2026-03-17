from django.db import models
from django.contrib.auth.models import User
from apps.events.models import Invitatie
# Nota: Vom importa GalleryAccessToken doar ca string 'gallery.GalleryAccessToken' 
# pentru a evita circular imports in acest stadiu.

class Raspunsuri(models.Model):
    invitatie = models.ForeignKey(Invitatie, on_delete=models.CASCADE, related_name="raspunsuri")
    
    # Lazy reference catre aplicatia gallery
    gallery_access_token = models.ForeignKey(
        'gallery.GalleryAccessToken',
        on_delete=models.SET_NULL,
        related_name="responses",
        blank=True,
        null=True,
    )
    
    confirmare = models.BooleanField()
    nume = models.CharField(max_length=255, blank=True)
    prenume = models.CharField(max_length=255, blank=True)
    numar_persoane = models.IntegerField()
    mesaj = models.CharField(max_length=1255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'core_raspunsuri'

    def __str__(self):
        return f"{self.nume} {self.prenume} - {self.confirmare}"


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
        db_table = 'core_seatingplan'
        unique_together = ("owner", "invitatie")
        ordering = ["-updated_at"]