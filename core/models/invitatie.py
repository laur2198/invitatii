"""Modele: Invitația și vizualizările ei."""
import uuid

from django.contrib.auth.models import User
from django.db import models
from django.db.models import Q
from django.utils import timezone
from django.utils.text import slugify

from core.stocare import ZONA_PUBLICA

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
    # Onboarding, „Nu avem încă data”: luna + anul estimate, salvate ca prima zi a lunii. Data exactă
    # (`data_nunti`) are prioritate oriunde e completată — vezi `data_referinta`.
    data_estimata = models.DateField(blank=True, null=True)
    oras = models.CharField(max_length=255, blank=True, default="")

    link_personalizat = models.SlugField(
        max_length=64,
        blank=True,
        default="",
        db_index=True,
        help_text="ex: ana-si-mihai (doar litere/cifre si - sau _)",
    )

    imagine_coperta = models.ImageField(storage=ZONA_PUBLICA, upload_to="cover/", blank=True, null=True)
    mireasa_poza = models.ImageField(storage=ZONA_PUBLICA, upload_to="miri/mireasa/", blank=True, null=True)
    mire_poza = models.ImageField(storage=ZONA_PUBLICA, upload_to="miri/mire/", blank=True, null=True)

    # Nasi
    nume_nas = models.CharField(max_length=255, blank=True, default="")
    nume_nasa = models.CharField(max_length=255, blank=True, default="")
    gand_nasi = models.CharField(max_length=255, blank=True, default="")
    nas_poza = models.ImageField(storage=ZONA_PUBLICA, upload_to="nasi/nas/", blank=True, null=True)
    nasa_poza = models.ImageField(storage=ZONA_PUBLICA, upload_to="nasi/nasa/", blank=True, null=True)

    # Parinti mireasa
    nume_mama_mireasa = models.CharField(max_length=255, blank=True, default="")
    nume_tata_mireasa = models.CharField(max_length=255, blank=True, default="")
    gand_parinti_mireasa = models.CharField(max_length=255, blank=True, default="")
    parinti_mireasa_mama_poza = models.ImageField(
        storage=ZONA_PUBLICA, upload_to="parinti/mireasa/mama/", blank=True, null=True)
    parinti_mireasa_tata_poza = models.ImageField(
        storage=ZONA_PUBLICA, upload_to="parinti/mireasa/tata/", blank=True, null=True)

    # Parinti mire
    nume_mama_mire = models.CharField(max_length=255, blank=True, default="")
    nume_tata_mire = models.CharField(max_length=255, blank=True, default="")
    gand_parinti_mire = models.CharField(max_length=255, blank=True, default="")
    parinti_mire_mama_poza = models.ImageField(
        storage=ZONA_PUBLICA, upload_to="parinti/mire/mama/", blank=True, null=True)
    parinti_mire_tata_poza = models.ImageField(
        storage=ZONA_PUBLICA, upload_to="parinti/mire/tata/", blank=True, null=True)

    # Locatii & ore
    civila_nume_locatie = models.CharField(max_length=255, blank=True, default="")
    civila_ora = models.CharField(max_length=5, blank=True, default="", help_text=HHMM_HELP)
    civila_link_maps = models.URLField(blank=True, default="")
    civila_poza_locatie = models.ImageField(storage=ZONA_PUBLICA, upload_to="locatii/civila/", blank=True, null=True)

    biserica_nume = models.CharField(max_length=255, blank=True, default="")
    ora_biserica = models.CharField(max_length=5, blank=True, default="", help_text=HHMM_HELP)
    religioasa_link_maps = models.URLField(blank=True, default="")
    religioasa_poza_locatie = models.ImageField(
        storage=ZONA_PUBLICA, upload_to="locatii/religioasa/", blank=True, null=True)

    locatie_eveniment = models.CharField(max_length=255, blank=True, default="")
    ora_locatie = models.CharField(max_length=5, blank=True, default="", help_text=HHMM_HELP)
    petrecere_link_maps = models.URLField(blank=True, default="")
    petrecere_poza_locatie = models.ImageField(
        storage=ZONA_PUBLICA, upload_to="locatii/petrecere/", blank=True, null=True)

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
    # B92: codul din QR-ul galeriei (intrarea invitaților de la nuntă, fără RSVP) — services/galerie_cod.py.
    # Diferit de parola invitației; se creează la prima generare a QR-ului și se poate regenera.
    galerie_cod = models.CharField(max_length=64, blank=True, default="")
    galerie_incarcari_oprite = models.BooleanField(
        default=False, help_text="Invitații nu mai pot încărca fișiere; galeria rămâne vizibilă.",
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

    # S7: publicată = vizibilă public (invitație, RSVP, galerie). Nepublicată: 404 pentru public, previzualizare
    # pentru owner/colaboratori. Se publică din `services/publicare.py` (pachet plătit + email confirmat).
    publicata_la = models.DateTimeField(null=True, blank=True, db_index=True)
    # S7: emailul de după nuntă (raport + oferta de galerie) a plecat — se trimite o singură dată.
    raport_trimis_la = models.DateTimeField(null=True, blank=True)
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
    def e_publicata(self) -> bool:
        return self.publicata_la is not None

    @property
    def data_referinta(self):
        """Data după care se calculează termenele: cea exactă, altfel cea estimată (lună + an)."""
        return self.data_nunti or self.data_estimata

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
