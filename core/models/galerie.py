"""Modele: Galeria foto/video, accesul invitaților, guestbook."""
from django.contrib.auth.models import User
from django.db import models

from core.stocare import ZONA_PRIVATA

from .invitatie import Invitatie


def upload_to_gallery(instance, filename):
    return f"gallery/{instance.invitation_id}/{filename}"


class GalleryMedia(models.Model):
    TYPE_PHOTO = "photo"
    TYPE_VIDEO = "video"
    MEDIA_TYPES = [(TYPE_PHOTO, "Foto"), (TYPE_VIDEO, "Video")]

    invitation = models.ForeignKey(
        Invitatie, on_delete=models.CASCADE, related_name="gallery_media"
    )
    owner = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="uploaded_gallery_media"
    )
    file = models.FileField(storage=ZONA_PRIVATA, upload_to=upload_to_gallery)
    original_name = models.CharField(max_length=255, blank=True, default="")
    media_type = models.CharField(max_length=16, choices=MEDIA_TYPES, default=TYPE_PHOTO)
    caption = models.CharField(max_length=255, blank=True, default="")
    size = models.PositiveIntegerField(default=0)
    width = models.PositiveIntegerField(blank=True, null=True)
    height = models.PositiveIntegerField(blank=True, null=True)
    duration_seconds = models.FloatField(blank=True, null=True)
    uploader_name = models.CharField(max_length=255, blank=True, default="")
    uploader_email = models.EmailField(blank=True, default="")
    # B61: invitatul care a încărcat fișierul (identitatea = tokenul, nu `uploader_name`, care e text liber).
    access_token = models.ForeignKey(
        "GalleryAccessToken", on_delete=models.SET_NULL, null=True, blank=True, related_name="media",
    )
    approved = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"GalleryMedia({self.invitation_id}, {self.media_type}, {self.original_name})"


class GalleryAccessToken(models.Model):
    STATUS_ALLOWED = "ALLOWED"
    STATUS_RSVP_NO = "RSVP_NO"
    STATUS_NOT_PRESENT = "NOT_PRESENT"
    STATUS_REVOKED = "REVOKED"
    STATUS_CHOICES = [
        (STATUS_ALLOWED, "Permis"),
        (STATUS_RSVP_NO, "RSVP nu"),
        (STATUS_NOT_PRESENT, "Neprezent"),
        (STATUS_REVOKED, "Revocat"),
    ]

    invitation = models.ForeignKey(
        Invitatie,
        on_delete=models.CASCADE,
        related_name="gallery_access_tokens",
    )
    token = models.CharField(max_length=128)
    status = models.CharField(
        max_length=16,
        choices=STATUS_CHOICES,
        default=STATUS_ALLOWED,
    )
    guest_name = models.CharField(max_length=255, blank=True, default="")
    allow_upload = models.BooleanField(default=False)
    last_used_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("invitation", "token")
        ordering = ["-updated_at"]

    def __str__(self):
        return f"GalleryAccessToken({self.invitation_id}, {self.token}, {self.status})"


class GuestbookMessage(models.Model):
    invitation = models.ForeignKey(
        Invitatie, on_delete=models.CASCADE, related_name="guestbook_messages"
    )
    autor_nume = models.CharField(max_length=255)
    autor_email = models.EmailField(blank=True, default="")
    mesaj = models.TextField(max_length=500)
    approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"GuestbookMessage({self.invitation_id}, {self.autor_nume})"


class CerereStergere(models.Model):
    MOTIV_POZA_URATA = "poza_urata"
    MOTIV_INADECVAT = "inadecvat"
    MOTIV_GRESIT = "gresit"
    MOTIV_ALTUL = "altul"
    MOTIV_CHOICES = [
        (MOTIV_POZA_URATA, "Poză urâtă de mine"),
        (MOTIV_INADECVAT, "Conținut inadecvat"),
        (MOTIV_GRESIT, "Greșit uploadat"),
        (MOTIV_ALTUL, "Altul"),
    ]
    STATUS_PENDING = "pending"
    STATUS_APPROVED = "approved"
    STATUS_REJECTED = "rejected"
    STATUS_CHOICES = [
        (STATUS_PENDING, "În așteptare"),
        (STATUS_APPROVED, "Aprobat"),
        (STATUS_REJECTED, "Respins"),
    ]

    item_galerie = models.ForeignKey(
        GalleryMedia, on_delete=models.CASCADE, related_name="cereri_stergere"
    )
    solicitat_de_nume = models.CharField(max_length=100)
    solicitat_de_email = models.EmailField(blank=True, default="")
    motiv_cod = models.CharField(max_length=50, choices=MOTIV_CHOICES, default=MOTIV_ALTUL)
    motiv_text = models.TextField(blank=True, default="")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    data_cerere = models.DateTimeField(auto_now_add=True)
    data_decizie = models.DateTimeField(null=True, blank=True)
    mesaj_organizator = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-data_cerere"]

    def __str__(self):
        return f"CerereStergere({self.item_galerie_id}, {self.solicitat_de_nume}, {self.status})"
