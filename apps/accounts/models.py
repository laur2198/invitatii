from django.db import models
from django.contrib.auth.models import User

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, blank=True, null=True)
    nume = models.CharField(max_length=255, blank=True)
    prenume = models.CharField(max_length=255, blank=True)
    email = models.EmailField(blank=True)
    # Adaugam campul currency pentru fallback
    currency = models.CharField(max_length=3, default="RON")

    class Meta:
        db_table = 'core_profile'

    def __str__(self):
        return f"Profile({self.user.username})"