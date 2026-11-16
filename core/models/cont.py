"""Modele: Profilul utilizatorului."""
from django.contrib.auth.models import User
from django.db import models

from core.stocare import ZONA_PRIVATA


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, blank=True, null=True)
    nume = models.CharField(max_length=255, blank=True)
    prenume = models.CharField(max_length=255, blank=True)
    email = models.EmailField(blank=True)
    avatar = models.ImageField(storage=ZONA_PRIVATA, upload_to='avatars/', blank=True, null=True)
    phone = models.CharField(max_length=30, blank=True)
    currency = models.CharField(max_length=10, blank=True, default='RON')
    onboarding_done = models.BooleanField(default=False)
    # B18: dovada acceptării termenilor (formular: la înregistrare; Google/Facebook: în onboarding).
    termeni_acceptati_la = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        # user_id e coloana locala — nu declanseaza query extra fara select_related
        return f"Profile(user_id={self.user_id})"

    def get_avatar_url(self):
        if self.avatar:
            return self.avatar.url
        return None
