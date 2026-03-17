from django.db import models
from django.contrib.auth.models import User
from apps.events.models import Invitatie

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
    file = models.FileField(upload_to=upload_to_gallery)
    original_name = models.CharField(max_length=255, blank=True, default="")
    media_type = models.CharField(max_length=16, choices=MEDIA_TYPES, default=TYPE_PHOTO)
    caption = models.CharField(max_length=255, blank=True, default="")
    size = models.PositiveIntegerField(default=0)
    width = models.PositiveIntegerField(blank=True, null=True)
    height = models.PositiveIntegerField(blank=True, null=True)
    duration_seconds = models.FloatField(blank=True, null=True)
    approved = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'core_gallerymedia'
        ordering = ["-created_at"]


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
        db_table = 'core_galleryaccesstoken'
        unique_together = ("invitation", "token")
        ordering = ["-updated_at"]