import uuid
from django.db import models
from django.contrib.auth.models import User
from django.utils.text import slugify
from django.db.models import Q

# Helper pentru formatul orelor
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

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="invitatii", blank=True, null=True)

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

    # Media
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

    # Settings
    rsvp_activ = models.BooleanField(default=True)
    rsvp_deadline = models.DateField(blank=True, null=True)
    gallery_guest_message = models.TextField(blank=True, default="")
    currency = models.CharField(
        max_length=3, choices=CURRENCY_CHOICES, default=CURRENCY_RON
    )
    
    sablon = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True, blank=True, null=True)

    class Meta:
        # Păstrăm compatibilitatea cu baza de date veche
        db_table = 'core_invitatie'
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
        # Generare automată de slug (link personalizat)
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
                # Verificăm unicitatea
                while unique and Invitatie.objects.filter(
                    owner=self.owner,
                    link_personalizat=unique,
                ).exclude(pk=self.pk).exists():
                    index += 1
                    unique = f"{candidate}-{index}"
                if unique:
                    self.link_personalizat = unique

        super().save(*args, **kwargs)


class DesignTheme(models.Model):
    # Fostul model 'Templates'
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

    class Meta:
        db_table = 'core_templates' # Mapare la tabelul vechi
        constraints = [
            models.UniqueConstraint(
                fields=["alias"],
                condition=~Q(alias=""),
                name="unique_template_alias",
            )
        ]

    def __str__(self):
        return self.titlu or "Template fara titlu"