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
        db_table = 'core_contactrequest'
        ordering = ["-created_at"]