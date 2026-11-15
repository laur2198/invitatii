from django.contrib.auth.models import User
from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Sum
from django.db.models.functions import Coalesce
from django.db.models import Q
from django.utils import timezone
from django.utils.text import slugify
import uuid

HHMM_HELP = "Format 24h HH:MM"


class _ActiveInvitatieManager(models.Manager):
    """Default manager — excludes soft-deleted records."""
    def get_queryset(self):
        return super().get_queryset().filter(deleted_at__isnull=True)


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
        db_index=True,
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
    rsvp_activ = models.BooleanField(default=True, db_index=True)
    rsvp_deadline = models.DateField(blank=True, null=True)
    total_guests_expected = models.PositiveIntegerField(
        default=0,
        help_text="Numărul total de invitați așteptați (folosit pentru KPI-uri).",
    )

    gallery_guest_message = models.TextField(blank=True, default="")
    gallery_auto_approve = models.BooleanField(
        default=False,
        help_text="Dacă e True, uploadurile invitaților sunt aprobate automat.",
    )
    currency = models.CharField(
        max_length=3, choices=CURRENCY_CHOICES, default=CURRENCY_RON
    )

    # Access control
    access_password = models.CharField(
        max_length=255, blank=True, default="",
        help_text="Hashed. Lasă gol pentru acces liber.",
    )
    is_public = models.BooleanField(
        default=True,
        help_text="Dacă e False, pagina primește meta noindex și nu apare în rezultate de căutare.",
    )
    expiry_date = models.DateField(
        blank=True, null=True,
        help_text="Opțional. După această dată invitația afișează un mesaj de expirare.",
    )

    created_at = models.DateTimeField(auto_now_add=True, blank=True, null=True)
    sablon = models.CharField(max_length=255, blank=True, null=True)

    # Soft delete — GDPR: keeps FK relations intact until retention period
    deleted_at = models.DateTimeField(
        null=True, blank=True, db_index=True,
        help_text="Data stergerii logice. Null = activ.",
    )

    objects = _ActiveInvitatieManager()
    all_objects = models.Manager()  # bypass soft-delete (admin / migrations)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["link_personalizat"],
                condition=~Q(link_personalizat=""),
                name="uniq_nonempty_link_global",
            )
        ]
        ordering = ["-created_at"]

    def __str__(self):
        p1 = (self.prenume_mireasa or "").strip() or "Mireasa"
        p2 = (self.prenume_mire or "").strip() or "Mire"
        date_str = self.data_nunti.strftime("%d.%m.%Y") if self.data_nunti else "fara data"
        return f"{p1} & {p2} - {date_str}"

    @property
    def titlu_eveniment(self) -> str:
        """Titlul scurt al evenimentului, generat din prenumele cuplului."""
        return str(self)

    @property
    def public_path(self) -> str:
        if self.link_personalizat:
            return f"/inv/{self.link_personalizat}/"
        return f"/inv/{self.id}/"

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
                base = slugify(" ".join(parts))[:55]
                candidate = base or None
                unique = candidate
                index = 1
                # Unicitate globala — nu per owner
                while unique and Invitatie.objects.filter(
                    link_personalizat=unique,
                ).exclude(pk=self.pk).exists():
                    index += 1
                    unique = f"{candidate}-{index}"
                if unique:
                    self.link_personalizat = unique

        super().save(*args, **kwargs)

    def soft_delete(self):
        """Marchează invitatia ca stearsa fara a sterge fizic randurile din BD."""
        self.deleted_at = timezone.now()
        self.rsvp_activ = False  # scoate din public imediat
        self.save(update_fields=["deleted_at", "rsvp_activ"])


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
    uploader_name = models.CharField(max_length=255, blank=True, default="")
    uploader_email = models.EmailField(blank=True, default="")
    approved = models.BooleanField(default=True, db_index=True)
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


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, blank=True, null=True)
    nume = models.CharField(max_length=255, blank=True)
    prenume = models.CharField(max_length=255, blank=True)
    email = models.EmailField(blank=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    phone = models.CharField(max_length=30, blank=True)
    currency = models.CharField(max_length=10, blank=True, default='RON')
    onboarding_done = models.BooleanField(default=False)

    def __str__(self):
        # user_id e coloana locala — nu declanseaza query extra fara select_related
        return f"Profile(user_id={self.user_id})"

    def get_avatar_url(self):
        if self.avatar:
            return self.avatar.url
        return None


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


class EventCollaborator(models.Model):
    """
    Permite mai multor utilizatori să gestioneze același eveniment cu roluri diferite.
    Owner-ul este adăugat automat la crearea evenimentului.
    Ceilalți sunt invitați prin email și primesc un token de acceptare.
    """

    ROLE_OWNER        = 'owner'
    ROLE_ADMIN        = 'admin'          # alias Co-organizator
    ROLE_ORGANIZER    = 'organizer'
    ROLE_NAS          = 'nas'            # Naș/Nașă
    ROLE_EVENT_PLANNER = 'event_planner' # Event Planner
    ROLE_FOTOGRAF     = 'fotograf'       # Fotograf
    ROLE_VIEWER       = 'viewer'
    ROLE_CUSTOM       = 'custom'         # Permisiuni complet manuale

    ROLE_CHOICES = [
        (ROLE_OWNER,         'Proprietar'),
        (ROLE_ADMIN,         'Co-organizator'),
        (ROLE_ORGANIZER,     'Organizator'),
        (ROLE_NAS,           'Naș / Nașă'),
        (ROLE_EVENT_PLANNER, 'Event Planner'),
        (ROLE_FOTOGRAF,      'Fotograf'),
        (ROLE_VIEWER,        'Vizualizator'),
        (ROLE_CUSTOM,        'Personalizat'),
    ]

    # Ce poate face fiecare rol (perm granulare override când nu e None)
    ROLE_PERMISSIONS = {
        ROLE_OWNER: {
            'edit_event', 'delete_event', 'billing',
            'manage_collaborators',
            'view_budget', 'edit_budget',
            'manage_guests', 'gallery',
        },
        ROLE_ADMIN: {
            # Acces complet fără ștergere eveniment și plăți
            'edit_event',
            'manage_collaborators',
            'view_budget', 'edit_budget',
            'manage_guests', 'gallery',
        },
        ROLE_ORGANIZER: {
            'edit_event',
            'view_budget', 'edit_budget',
            'manage_guests', 'gallery',
        },
        ROLE_NAS: {
            # Invitați + plan mese + galerie; NU buget
            'manage_guests', 'gallery',
        },
        ROLE_EVENT_PLANNER: {
            # Totul editabil; NU plăți/pachete
            'edit_event',
            'view_budget', 'edit_budget',
            'manage_collaborators',
            'manage_guests', 'gallery',
        },
        ROLE_FOTOGRAF: {
            # Doar upload galerie + download
            'gallery',
        },
        ROLE_VIEWER: {
            'view_budget', 'gallery',
        },
        ROLE_CUSTOM: set(),  # Definit exclusiv prin perm_* granulare
    }

    # Descriere rol pentru UI
    ROLE_DESCRIPTIONS = {
        ROLE_OWNER:         'Acces complet + ștergere eveniment + plăți',
        ROLE_ADMIN:         'Acces complet, fără ștergere eveniment și plăți',
        ROLE_ORGANIZER:     'Editare eveniment + invitați + buget + galerie',
        ROLE_NAS:           'Invitați + plan mese + galerie — fără buget',
        ROLE_EVENT_PLANNER: 'Totul editabil — fără schimbare pachete/plăți',
        ROLE_FOTOGRAF:      'Upload galerie + download — nimic altceva',
        ROLE_VIEWER:        'Read-only complet: buget și galerie',
        ROLE_CUSTOM:        'Permisiuni setate manual prin toggle-uri',
    }

    invitation  = models.ForeignKey(
        Invitatie, on_delete=models.CASCADE, related_name='collaborators'
    )
    user        = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='collaborations',
        blank=True, null=True,
    )
    email       = models.EmailField(help_text="Email-ul persoanei invitate")
    role        = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_ORGANIZER)
    invited_by  = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='sent_collab_invitations',
    )
    token       = models.CharField(max_length=64, unique=True, blank=True)
    accepted    = models.BooleanField(default=False, db_index=True)
    accepted_at = models.DateTimeField(blank=True, null=True)
    created_at  = models.DateTimeField(auto_now_add=True)

    # 6.2 Permisiuni granulare — override per colaborator (None = urmează rolul)
    perm_invitati        = models.BooleanField(null=True, blank=True, help_text="Vede/editează invitați (None=rol)")
    perm_buget           = models.BooleanField(null=True, blank=True, help_text="Vede/editează buget")
    perm_galerie         = models.BooleanField(null=True, blank=True, help_text="Moderează galeria")
    perm_plan_mese       = models.BooleanField(null=True, blank=True, help_text="Editează plan mese")
    perm_statistici      = models.BooleanField(null=True, blank=True, help_text="Vede statistici")
    perm_checklist       = models.BooleanField(null=True, blank=True, help_text="Editează checklist")
    perm_minisite        = models.BooleanField(null=True, blank=True, help_text="Editează mini-site")

    class Meta:
        unique_together = ('invitation', 'email')
        ordering = ['-created_at']

    def __str__(self):
        status = "acceptat" if self.accepted else "în așteptare"
        return f"{self.email} — {self.get_role_display()} ({status}) pe {self.invitation}"

    def has_permission(self, perm: str) -> bool:
        return perm in self.ROLE_PERMISSIONS.get(self.role, set())

    def save(self, *args, **kwargs):
        if not self.token:
            import secrets
            self.token = secrets.token_urlsafe(32)
        super().save(*args, **kwargs)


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


# ─── SaaS — Plans & Purchases ────────────────────────────────────────────────

class Plan(models.Model):
    """Pachet/plan disponibil pentru cumpărare."""
    SLUG_ESENTIAL  = 'esential'
    SLUG_COMPLET   = 'complet'
    SLUG_PREMIUM   = 'premium'
    SLUG_GALERIE   = 'galerie'   # add-on (inactiv până la logica de add-on din S7)

    name           = models.CharField(max_length=100)
    slug           = models.SlugField(unique=True)
    description    = models.TextField(blank=True)
    price          = models.DecimalField(max_digits=8, decimal_places=2)
    currency       = models.CharField(max_length=10, default='RON')
    max_events     = models.PositiveIntegerField(default=1, help_text="Număr maxim de evenimente permise")
    max_guests     = models.PositiveIntegerField(default=100, help_text="Număr maxim de invitați per eveniment")
    max_gallery_mb = models.PositiveIntegerField(default=500, help_text="Spațiu galerie în MB")
    features_json  = models.JSONField(default=list, blank=True, help_text="Listă de features afișate pe pagina de prețuri")
    stripe_price_id = models.CharField(max_length=200, blank=True, help_text="Stripe Price ID (price_xxx)")
    is_active      = models.BooleanField(default=True)
    order          = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'price']

    def __str__(self):
        return f"{self.name} ({self.price} {self.currency})"


class Purchase(models.Model):
    """Înregistrare plată one-time: user cumpără un plan pentru un eveniment."""
    STATUS_PENDING   = 'pending'
    STATUS_PAID      = 'paid'
    STATUS_FAILED    = 'failed'
    STATUS_REFUNDED  = 'refunded'
    STATUS_CHOICES   = [
        (STATUS_PENDING,  'În așteptare'),
        (STATUS_PAID,     'Plătit'),
        (STATUS_FAILED,   'Eșuat'),
        (STATUS_REFUNDED, 'Rambursat'),
    ]

    # SET_NULL: plata rămâne și după ștergerea contului (obligație fiscală, B11).
    user                      = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='purchases'
    )
    # Cine a plătit, păstrat pe plată (completat la creare și la ștergerea contului).
    client_nume               = models.CharField(max_length=255, blank=True, default='')
    client_email              = models.EmailField(blank=True, default='')
    plan                      = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name='purchases')
    invitation                = models.ForeignKey(
        Invitatie, on_delete=models.SET_NULL, null=True, blank=True, related_name='purchases'
    )
    status                    = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    amount                    = models.DecimalField(max_digits=8, decimal_places=2)
    currency                  = models.CharField(max_length=10, default='RON')
    stripe_session_id         = models.CharField(max_length=300, blank=True)
    stripe_payment_intent_id  = models.CharField(max_length=300, blank=True)
    receipt_sent              = models.BooleanField(default=False)
    created_at                = models.DateTimeField(auto_now_add=True)
    paid_at                   = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Purchase #{self.id} — {self.user} — {self.plan} — {self.status}"

    def mark_paid(self, payment_intent_id: str = ''):
        from django.utils import timezone
        self.status = self.STATUS_PAID
        self.paid_at = timezone.now()
        if payment_intent_id:
            self.stripe_payment_intent_id = payment_intent_id
        self.save(update_fields=['status', 'paid_at', 'stripe_payment_intent_id'])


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


class InvitatieView(models.Model):
    """Anonymized page-view tracking for public invitation pages."""
    DEVICE_MOBILE  = "mobile"
    DEVICE_DESKTOP = "desktop"
    DEVICE_TABLET  = "tablet"
    DEVICE_CHOICES = [
        (DEVICE_MOBILE,  "Mobile"),
        (DEVICE_DESKTOP, "Desktop"),
        (DEVICE_TABLET,  "Tablet"),
    ]

    invitatie  = models.ForeignKey(
        Invitatie, on_delete=models.CASCADE, related_name="views"
    )
    ip_hash    = models.CharField(max_length=64)   # SHA-256(IP), never raw IP
    device     = models.CharField(
        max_length=10, choices=DEVICE_CHOICES, blank=True, default=""
    )
    created_at = models.DateTimeField(auto_now_add=True)


# ─── Faza 5.3 — Checklist organizare ─────────────────────────────────────────

class ChecklistTask(models.Model):
    """Task din checklist-ul de organizare al unui eveniment."""
    invitation   = models.ForeignKey(Invitatie, on_delete=models.CASCADE, related_name="checklist_tasks")
    titlu        = models.CharField(max_length=300)
    deadline     = models.DateField(null=True, blank=True)
    completed    = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    order        = models.PositiveIntegerField(default=0)
    created_at   = models.DateTimeField(auto_now_add=True)
    assignee_name = models.CharField(max_length=200, blank=True, default="")

    class Meta:
        ordering = ["order", "created_at"]

    def __str__(self):
        return self.titlu


# ─── Faza 5.4 — Timeline / Desfășurător ──────────────────────────────────────

class MomentEveniment(models.Model):
    """Un moment din desfășurătorul evenimentului."""
    invitation  = models.ForeignKey(Invitatie, on_delete=models.CASCADE, related_name="momente")
    titlu       = models.CharField(max_length=200)
    ora         = models.TimeField()
    descriere   = models.TextField(blank=True)
    responsabil = models.CharField(max_length=200, blank=True)
    order       = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["ora", "order"]

    def __str__(self):
        return f"{self.ora} — {self.titlu}"


# ─── Faza 7.1 — DJ Playlist colaborativ ──────────────────────────────────────

class MelodieSugerate(models.Model):
    """Melodie sugerată de un invitat pentru DJ."""
    invitation  = models.ForeignKey(Invitatie, on_delete=models.CASCADE, related_name="melodii_sugerate")
    titlu       = models.CharField(max_length=300)
    artist      = models.CharField(max_length=300)
    mesaj_dj    = models.TextField(blank=True, max_length=500)
    sugerat_de  = models.CharField(max_length=255)
    votes       = models.PositiveIntegerField(default=0)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-votes", "created_at"]

    def __str__(self):
        return f"{self.artist} — {self.titlu}"


class VotMelodie(models.Model):
    """Un vot al unui invitat pe o melodie. Unicat per sesiune."""
    melodie     = models.ForeignKey(MelodieSugerate, on_delete=models.CASCADE, related_name="voturi")
    session_key = models.CharField(max_length=100)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("melodie", "session_key")


# ─── Faza 7.2 — Sondaje & Votare ─────────────────────────────────────────────

class Sondaj(models.Model):
    TIP_CHOICES = [
        ("simpla",   "Alegere simplă"),
        ("multipla", "Alegere multiplă"),
        ("rating",   "Rating 1–5"),
        ("text",     "Text liber"),
    ]
    invitation  = models.ForeignKey(Invitatie, on_delete=models.CASCADE, related_name="sondaje")
    intrebare   = models.CharField(max_length=500)
    tip         = models.CharField(max_length=20, choices=TIP_CHOICES, default="simpla")
    activ       = models.BooleanField(default=True)
    expira_la   = models.DateTimeField(null=True, blank=True)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.intrebare


class OptiuneSondaj(models.Model):
    sondaj = models.ForeignKey(Sondaj, on_delete=models.CASCADE, related_name="optiuni")
    text   = models.CharField(max_length=300)
    order  = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order"]


class RaspunsSondaj(models.Model):
    sondaj       = models.ForeignKey(Sondaj, on_delete=models.CASCADE, related_name="raspunsuri_sondaj")
    optiune      = models.ForeignKey(OptiuneSondaj, on_delete=models.CASCADE, null=True, blank=True, related_name="raspunsuri")
    raspuns_text = models.TextField(blank=True)
    rating       = models.PositiveSmallIntegerField(null=True, blank=True)
    session_key  = models.CharField(max_length=100)
    created_at   = models.DateTimeField(auto_now_add=True)


# ─── Faza 7.5 — Wishlist / Listă cadouri ─────────────────────────────────────

class ProdusWishlist(models.Model):
    invitation       = models.ForeignKey(Invitatie, on_delete=models.CASCADE, related_name="wishlist")
    titlu            = models.CharField(max_length=300)
    link             = models.URLField(blank=True)
    pret_estimativ   = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    imagine_url      = models.URLField(blank=True)
    rezervat         = models.BooleanField(default=False)
    rezervat_de      = models.CharField(max_length=255, blank=True)  # hidden from guests
    order            = models.PositiveIntegerField(default=0)
    created_at       = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "created_at"]

    def __str__(self):
        return self.titlu


# ─── Faza 5.5 — Transport & Cazare ───────────────────────────────────────────

class TransportInfo(models.Model):
    """Informații logistice pentru un eveniment (shuttle, parcare, hoteluri)."""
    invitation       = models.OneToOneField(Invitatie, on_delete=models.CASCADE, related_name="transport_info")
    # Shuttle
    shuttle_activ    = models.BooleanField(default=False)
    shuttle_detalii  = models.TextField(blank=True, help_text="Ore plecare, punct plecare, capacitate etc.")
    # Parcare
    parcare_activ    = models.BooleanField(default=False)
    parcare_detalii  = models.TextField(blank=True)
    parcare_maps_url = models.URLField(blank=True)
    parcare_gratuita = models.BooleanField(default=True)
    parcare_locuri   = models.PositiveIntegerField(null=True, blank=True)
    # Info general
    info_general     = models.TextField(blank=True, help_text="Info suplimentar afișat în mini-site.")

    def __str__(self):
        return f"Transport — {self.invitation}"


class HotelRecomandat(models.Model):
    """Hotel recomandat invitaților pentru un eveniment."""
    transport_info    = models.ForeignKey(TransportInfo, on_delete=models.CASCADE, related_name="hoteluri")
    nume             = models.CharField(max_length=200)
    adresa           = models.CharField(max_length=300, blank=True)
    distanta_km      = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    link_rezervare   = models.URLField(blank=True)
    pret_estimativ   = models.CharField(max_length=100, blank=True, help_text="Ex: de la 250 lei/noapte")
    order            = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order"]

    def __str__(self):
        return self.nume


# ─── Faza 6.4 — Log activitate colaboratori ──────────────────────────────────

class ActivityLog(models.Model):
    """Înregistrare acțiune efectuată de un utilizator pe un eveniment."""

    ACTION_RSVP_ADDED      = 'rsvp_added'
    ACTION_RSVP_DELETED    = 'rsvp_deleted'
    ACTION_RSVP_PRESENT    = 'rsvp_present'
    ACTION_PHOTO_APPROVED  = 'photo_approved'
    ACTION_PHOTO_REJECTED  = 'photo_rejected'
    ACTION_PHOTO_DELETED   = 'photo_deleted'
    ACTION_CHECKLIST_DONE  = 'checklist_done'
    ACTION_COLLAB_ADDED    = 'collab_added'
    ACTION_COLLAB_REMOVED  = 'collab_removed'
    ACTION_BUDGET_ITEM     = 'budget_item'
    ACTION_GENERAL         = 'general'

    ACTION_LABELS = {
        ACTION_RSVP_ADDED:     'A adăugat invitat',
        ACTION_RSVP_DELETED:   'A șters invitat',
        ACTION_RSVP_PRESENT:   'A marcat prezent',
        ACTION_PHOTO_APPROVED: 'A aprobat poze',
        ACTION_PHOTO_REJECTED: 'A respins poze',
        ACTION_PHOTO_DELETED:  'A șters poze',
        ACTION_CHECKLIST_DONE: 'Task finalizat',
        ACTION_COLLAB_ADDED:   'A adăugat colaborator',
        ACTION_COLLAB_REMOVED: 'A eliminat colaborator',
        ACTION_BUDGET_ITEM:    'Modificare buget',
        ACTION_GENERAL:        'Acțiune generală',
    }

    invitation = models.ForeignKey(
        Invitatie, on_delete=models.CASCADE, related_name="activity_logs"
    )
    user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="activity_logs",
    )
    user_name  = models.CharField(max_length=200, blank=True, help_text="Snapshot nume la momentul acțiunii")
    action     = models.CharField(max_length=50, default=ACTION_GENERAL)
    detail     = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.created_at:%d.%m.%Y %H:%M} · {self.user_name} · {self.action}"

    @property
    def action_label(self):
        return self.ACTION_LABELS.get(self.action, self.action)


# ─── Faza 7.4 — Dar digital ──────────────────────────────────────────────────

class DarDigital(models.Model):
    """Configurare modul Dar digital pentru un eveniment."""
    invitation      = models.OneToOneField(Invitatie, on_delete=models.CASCADE, related_name="dar_digital")
    activ           = models.BooleanField(default=False)
    mesaj_intro     = models.TextField(blank=True, max_length=500,
                                       default="Dacă doriți să ne oferiți un dar simbolic, vă mulțumim din suflet!")
    sume_sugerate   = models.CharField(max_length=200, blank=True, default="50,100,200,500",
                                       help_text="Sume separate prin virgulă (RON)")
    moneda          = models.CharField(max_length=10, default="RON")
    # Stripe Connect sau direct (opțional)
    stripe_account  = models.CharField(max_length=100, blank=True,
                                       help_text="Stripe Connected Account ID (opțional)")

    def __str__(self):
        return f"DarDigital — {self.invitation}"

    @property
    def sume_list(self):
        try:
            return [int(s.strip()) for s in self.sume_sugerate.split(",") if s.strip().isdigit()]
        except Exception:
            return [100, 200, 500]


class DaruriPrimite(models.Model):
    """Un dar primit prin Stripe Payment Intent."""
    STATUS_PENDING   = "pending"
    STATUS_PAID      = "paid"
    STATUS_FAILED    = "failed"
    STATUS_CHOICES   = [
        (STATUS_PENDING, "În așteptare"),
        (STATUS_PAID,    "Plătit"),
        (STATUS_FAILED,  "Eșuat"),
    ]

    invitation           = models.ForeignKey(Invitatie, on_delete=models.CASCADE, related_name="daruri_primite")
    nume_donator         = models.CharField(max_length=255)
    email_donator        = models.CharField(max_length=255, blank=True)
    mesaj                = models.TextField(blank=True, max_length=500)
    suma                 = models.DecimalField(max_digits=10, decimal_places=2)
    moneda               = models.CharField(max_length=10, default="RON")
    status               = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    stripe_payment_intent = models.CharField(max_length=200, blank=True)
    stripe_client_secret  = models.CharField(max_length=500, blank=True)
    created_at           = models.DateTimeField(auto_now_add=True)
    paid_at              = models.DateTimeField(null=True, blank=True)
    # Sync buget
    budget_item_created  = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.nume_donator} — {self.suma} {self.moneda}"

    def mark_paid(self):
        from django.utils import timezone
        self.status = self.STATUS_PAID
        self.paid_at = timezone.now()
        self.save(update_fields=["status", "paid_at"])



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
    imagine = models.ImageField(upload_to="blog/", blank=True, null=True)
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


# ---------------------------------------------------------------------------
# Notificări in-app
# ---------------------------------------------------------------------------

class Notificare(models.Model):
    TIP_RSVP          = "rsvp_nou"
    TIP_FOTO          = "foto_noua"
    TIP_PRIMA_VIZITA  = "prima_vizualizare"
    TIP_RAPORT        = "raport"
    TIP_PLATA         = "plata"
    TIP_BUN_VENIT     = "bun_venit"
    TIP_COLABORATOR   = "colaborator"
    TIP_SISTEM        = "sistem"

    TIPURI = [
        (TIP_RSVP,         "RSVP nou"),
        (TIP_FOTO,         "Fotografie/video nouă"),
        (TIP_PRIMA_VIZITA, "Prima vizualizare"),
        (TIP_RAPORT,       "Raport eveniment"),
        (TIP_PLATA,        "Plată confirmată"),
        (TIP_BUN_VENIT,    "Bun venit"),
        (TIP_COLABORATOR,  "Colaborator acceptat"),
        (TIP_SISTEM,       "Sistem"),
    ]

    user       = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notificari")
    tip        = models.CharField(max_length=30, choices=TIPURI, default=TIP_SISTEM)
    titlu      = models.CharField(max_length=255)
    mesaj      = models.TextField(blank=True)
    link       = models.CharField(max_length=500, blank=True)
    citita     = models.BooleanField(default=False, db_index=True)
    invitation = models.ForeignKey(
        "Invitatie", on_delete=models.CASCADE,
        null=True, blank=True, related_name="notificari"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Notificare"
        verbose_name_plural = "Notificări"
        indexes = [
            # Badge count: filter(user=X, citita=False).count() — folosit la fiecare request
            models.Index(fields=["user", "citita"], name="notif_user_citita_idx"),
        ]

    def __str__(self):
        return f"[{self.tip}] {self.titlu} → {self.user_id}"
