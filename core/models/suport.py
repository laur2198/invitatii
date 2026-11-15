"""Modele: Suport: formular de contact și baza de cunoștințe."""
from django.db import models


class ContactRequest(models.Model):
    EVENT_TYPES = [
        ("nunta", "Nuntă"),
        ("botez", "Botez"),
        ("aniversare", "Aniversare"),
        ("corporate", "Corporate"),
        ("altul", "Altul"),
    ]

    name = models.CharField(max_length=255)
    email = models.EmailField()
    phone = models.CharField(max_length=32, blank=True, default="")
    event_type = models.CharField(max_length=32, choices=EVENT_TYPES, blank=True, default="")
    event_date = models.DateField(blank=True, null=True)
    guests_estimate = models.PositiveIntegerField(blank=True, null=True)
    message = models.TextField()
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"ContactRequest({self.name}, {self.email}, {self.created_at:%Y-%m-%d})"


# ─── Support / Knowledge Base ────────────────────────────────────────────────

class SupportCategory(models.Model):
    name  = models.CharField(max_length=100)
    slug  = models.SlugField(unique=True)
    order = models.PositiveIntegerField(default=0)
    icon  = models.CharField(max_length=50, blank=True, help_text="Emoji sau SVG name")

    class Meta:
        ordering = ['order', 'name']
        verbose_name = 'Categorie suport'
        verbose_name_plural = 'Categorii suport'

    def __str__(self):
        return self.name


class SupportArticle(models.Model):
    category   = models.ForeignKey(SupportCategory, on_delete=models.CASCADE, related_name='articles')
    title      = models.CharField(max_length=200)
    slug       = models.SlugField(unique=True)
    content    = models.TextField(help_text="Conținut HTML sau Markdown")
    is_published = models.BooleanField(default=True)
    order      = models.PositiveIntegerField(default=0)
    created_at   = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)
    rating_util  = models.PositiveIntegerField(default=0, help_text="Voturi 👍 util")
    rating_inutil = models.PositiveIntegerField(default=0, help_text="Voturi 👎 inutil")

    class Meta:
        ordering = ['order', 'title']
        verbose_name = 'Articol suport'
        verbose_name_plural = 'Articole suport'

    def __str__(self):
        return self.title
