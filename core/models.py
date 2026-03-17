from django.contrib.auth.models import User
from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Sum
from django.db.models.functions import Coalesce
from django.db.models import Q
from django.utils.text import slugify
import uuid

HHMM_HELP = "Format 24h HH:MM"


class Invitatie(models.Model):
    CURRENCY_RON = "RON"
    CURRENCY_EUR = "EUR"
    CURRENCY_USD = "USD"
    CURRENCY_CHOICES = [
        (CURRENCY_RON, "RON"),
        (CURRENCY_EUR, "EUR"),
        (CURRENCY_USD, "USD"),
    ]

    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="invitatii", blank=True, null=True)
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Cuplu / intro
    nume_mireasa = models.CharField(max_length=255, blank=True, default="")
    prenume_mireasa = models.CharField(max_length=255, blank=True, default="")
    nume_mire = models.CharField(max_length=255, blank=True, default="")
    prenume_mire = models.CharField(max_length=255, blank=True, default="")
    intro_miri = models.CharField(max_length=255, blank=True, default="")
    gand_miri = models.CharField(max_length=255, blank=True, default="")
    data_nunti = models.DateField(blank=True, null=True)
    oras = models.CharField(max_length=255, blank=True, default="")

    link_personalizat = models.SlugField(
        max_length=64,
        blank=True,
        default="",
        help_text="ex: ana-si-mihai (doar litere/cifre si - sau _)",
    )

    imagine_coperta = models.ImageField(upload_to="cover/", blank=True, null=True)
    mireasa_poza = models.ImageField(upload_to="miri/mireasa/", blank=True, null=True)
    mire_poza = models.ImageField(upload_to="miri/mire/", blank=True, null=True)

    # Nasi
    nume_nas = models.CharField(max_length=255, blank=True, default="")
    nume_nasa = models.CharField(max_length=255, blank=True, default="")
    gand_nasi = models.CharField(max_length=255, blank=True, default="")
    nas_poza = models.ImageField(upload_to="nasi/nas/", blank=True, null=True)
    nasa_poza = models.ImageField(upload_to="nasi/nasa/", blank=True, null=True)

    # Parinti mireasa
    nume_mama_mireasa = models.CharField(max_length=255, blank=True, default="")
    nume_tata_mireasa = models.CharField(max_length=255, blank=True, default="")
    gand_parinti_mireasa = models.CharField(max_length=255, blank=True, default="")
    parinti_mireasa_mama_poza = models.ImageField(upload_to="parinti/mireasa/mama/", blank=True, null=True)
    parinti_mireasa_tata_poza = models.ImageField(upload_to="parinti/mireasa/tata/", blank=True, null=True)

    # Parinti mire
    nume_mama_mire = models.CharField(max_length=255, blank=True, default="")
    nume_tata_mire = models.CharField(max_length=255, blank=True, default="")
    gand_parinti_mire = models.CharField(max_length=255, blank=True, default="")
    parinti_mire_mama_poza = models.ImageField(upload_to="parinti/mire/mama/", blank=True, null=True)
    parinti_mire_tata_poza = models.ImageField(upload_to="parinti/mire/tata/", blank=True, null=True)

    # Locatii & ore
    civila_nume_locatie = models.CharField(max_length=255, blank=True, default="")
    civila_ora = models.CharField(max_length=5, blank=True, default="", help_text=HHMM_HELP)
    civila_link_maps = models.URLField(blank=True, default="")
    civila_poza_locatie = models.ImageField(upload_to="locatii/civila/", blank=True, null=True)

    biserica_nume = models.CharField(max_length=255, blank=True, default="")
    ora_biserica = models.CharField(max_length=5, blank=True, default="", help_text=HHMM_HELP)
    religioasa_link_maps = models.URLField(blank=True, default="")
    religioasa_poza_locatie = models.ImageField(upload_to="locatii/religioasa/", blank=True, null=True)

    locatie_eveniment = models.CharField(max_length=255, blank=True, default="")
    ora_locatie = models.CharField(max_length=5, blank=True, default="", help_text=HHMM_HELP)
    petrecere_link_maps = models.URLField(blank=True, default="")
    petrecere_poza_locatie = models.ImageField(upload_to="locatii/petrecere/", blank=True, null=True)

    # RSVP
    rsvp_activ = models.BooleanField(default=True)
    rsvp_deadline = models.DateField(blank=True, null=True)

    gallery_guest_message = models.TextField(blank=True, default="")
    currency = models.CharField(
        max_length=3, choices=CURRENCY_CHOICES, default=CURRENCY_RON
    )

    created_at = models.DateTimeField(auto_now_add=True, blank=True, null=True)
    sablon = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "link_personalizat"],
                condition=~Q(link_personalizat=""),
                name="uniq_nonempty_link_per_owner",
            )
        ]
        ordering = ["-created_at"]

    def __str__(self):
        p1 = (self.prenume_mireasa or "").strip() or "Mireasa"
        p2 = (self.prenume_mire or "").strip() or "Mire"
        date_str = self.data_nunti.strftime("%d.%m.%Y") if self.data_nunti else "fara data"
        return f"{p1} & {p2} - {date_str}"

    @property
    def public_path(self) -> str:
        if self.link_personalizat:
            return f"/i/{self.link_personalizat}/"
        return f"/i/{self.id}/"

    def save(self, *args, **kwargs):
        if not self.link_personalizat:
            parts = []
            if (self.prenume_mireasa or "").strip():
                parts.append(self.prenume_mireasa.strip())
            if (self.prenume_mire or "").strip():
                parts.append(self.prenume_mire.strip())
            if self.data_nunti:
                parts.append(self.data_nunti.strftime("%Y%m%d"))

            if parts:
                base = slugify(" ".join(parts))[:60]
                candidate = base or None
                unique = candidate
                index = 1
                while unique and Invitatie.objects.filter(
                    owner=self.owner,
                    link_personalizat=unique,
                ).exclude(pk=self.pk).exists():
                    index += 1
                    unique = f"{candidate}-{index}"
                if unique:
                    self.link_personalizat = unique

        super().save(*args, **kwargs)


class Templates(models.Model):
    TITLURI_CATEGORII = [
        ("nunta", "Nunta"),
        ("botez", "Botez"),
        ("majorat", "Majorat"),
        ("aniversare", "Aniversare"),
        ("eveniment", "Eveniment"),
    ]

    STILURI = [
        ("minimal", "Minimal"),
        ("floral", "Floral"),
        ("modern", "Modern"),
        ("luxury", "Luxury"),
    ]

    titlu = models.CharField(max_length=255, blank=True)
    alias = models.CharField(max_length=255, blank=True)
    categorie = models.CharField(max_length=20, choices=TITLURI_CATEGORII, blank=True, null=True)
    stil = models.CharField(max_length=20, choices=STILURI, blank=True, null=True)
    descriere = models.TextField(blank=True, null=True)
    pret = models.DecimalField(max_digits=7, decimal_places=2, blank=True, null=True)
    imagine = models.ImageField(blank=True, null=True)
    template_url = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return self.titlu or "Template fara titlu"

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["alias"],
                condition=~Q(alias=""),
                name="unique_template_alias",
            )
        ]


class Favorite(models.Model):
    pass
    # user = models.ForeignKey(User, on_delete=models.CASCADE)
    # invitatie = models.ForeignKey(Invitatie, on_delete=models.CASCADE)

    # class Meta:
    #     unique_together = ("user", "invitatie")

    # def __str__(self):
    #     return f"{self.user.username} -> {self.invitatie.titlu}"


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
        ordering = ["-created_at"]

    def __str__(self):
        return f"GalleryMedia({self.invitation_id}, {self.media_type}, {self.original_name})"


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


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, blank=True, null=True)
    nume = models.CharField(max_length=255, blank=True)
    prenume = models.CharField(max_length=255, blank=True)
    email = models.EmailField(blank=True)

    def __str__(self):
        return f"Profile({self.user.username})"


class Raspunsuri(models.Model):
    invitatie = models.ForeignKey(Invitatie, on_delete=models.CASCADE, related_name="raspunsuri")
    gallery_access_token = models.ForeignKey(
        GalleryAccessToken,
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
        unique_together = ("owner", "invitatie")
        ordering = ["-updated_at"]

    def __str__(self):
        target = str(self.invitatie) if self.invitatie else "implicit"
        return f"SeatingPlan({self.owner.username} -> {target})"


class BudgetCategory(models.Model):
    event = models.ForeignKey(Invitatie, on_delete=models.CASCADE, related_name="budget_categories")
    name = models.CharField(max_length=255)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True, blank=True, null=True)
    updated_at = models.DateTimeField(auto_now=True, blank=True, null=True)

    class Meta:
        ordering = ["order", "name"]

    def __str__(self):
        return f"{self.event_id} - {self.name}"

    @property
    def estimated_total(self):
        return self.items.aggregate(
            total=Coalesce(Sum("estimated_amount"), Decimal("0.00"))
        )["total"]

    @property
    def actual_total(self):
        return self.items.aggregate(
            total=Coalesce(Sum("actual_amount"), Decimal("0.00"))
        )["total"]

    @property
    def over_under_total(self):
        return self.estimated_total - self.actual_total


class Vendor(models.Model):
    event = models.ForeignKey(Invitatie, on_delete=models.CASCADE, related_name="vendors")
    name = models.CharField(max_length=255)
    email = models.EmailField(blank=True, default="")
    phone = models.CharField(max_length=64, blank=True, default="")
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class BudgetItem(models.Model):
    STATUS_UNPAID = "UNPAID"
    STATUS_PAID = "PAID"
    STATUS_PARTIAL = "PARTIAL"
    STATUS_CHOICES = [
        (STATUS_UNPAID, "Unpaid"),
        (STATUS_PARTIAL, "Partial"),
        (STATUS_PAID, "Paid"),
    ]

    category = models.ForeignKey(
        BudgetCategory, on_delete=models.CASCADE, related_name="items"
    )
    title = models.CharField(max_length=255)
    estimated_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
    )
    actual_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
    )
    vendor = models.CharField(max_length=255, blank=True, default="")
    vendor_ref = models.ForeignKey(
        Vendor,
        on_delete=models.SET_NULL,
        related_name="budget_items",
        blank=True,
        null=True,
    )
    status = models.CharField(
        max_length=12, choices=STATUS_CHOICES, default=STATUS_UNPAID
    )
    due_date = models.DateField(blank=True, null=True)
    attachment = models.FileField(upload_to="budget/receipts/", blank=True, null=True)
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.category_id} - {self.title}"

    @property
    def over_under(self):
        return (self.estimated_amount or Decimal("0.00")) - (
            self.actual_amount or Decimal("0.00")
        )
