"""Modele: Blog."""
from django.db import models

from core.stocare import ZONA_PUBLICA


class ArticolBlog(models.Model):
    CAT_NUNTA = "nunta"
    CAT_BOTEZ = "botez"
    CAT_INVITATII = "invitatii"
    CAT_ORGANIZARE = "organizare"
    CAT_TENDINTE = "tendinte"
    CATEGORII = [
        (CAT_NUNTA, "Nuntă"),
        (CAT_BOTEZ, "Botez"),
        (CAT_INVITATII, "Invitații digitale"),
        (CAT_ORGANIZARE, "Organizare"),
        (CAT_TENDINTE, "Tendințe"),
    ]

    titlu = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    excerpt = models.TextField(max_length=400, blank=True)
    continut_html = models.TextField(blank=True)
    imagine = models.ImageField(storage=ZONA_PUBLICA, upload_to="blog/", blank=True, null=True)
    categorie = models.CharField(max_length=30, choices=CATEGORII, default=CAT_INVITATII)
    publicat = models.BooleanField(default=False)
    featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Articol blog"
        verbose_name_plural = "Articole blog"

    def __str__(self):
        return self.titlu

    def get_categorie_display_ro(self):
        return dict(self.CATEGORII).get(self.categorie, self.categorie)
