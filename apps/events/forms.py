import re
from datetime import date
from django import forms
from django.core.exceptions import ValidationError
from .models import Invitatie

LINK_RE = re.compile(r"^[A-Za-z0-9_-]+$")
TIME_RE = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")

class InvitatieForm(forms.ModelForm):
    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        self._owner = owner

    class Meta:
        model = Invitatie
        # Listăm explicit câmpurile pentru siguranță
        fields = (
            "nume_mireasa", "prenume_mireasa", "nume_mire", "prenume_mire",
            "intro_miri", "gand_miri", "data_nunti", "oras", "link_personalizat",
            "imagine_coperta", "mireasa_poza", "mire_poza",
            "nume_nas", "nume_nasa", "gand_nasi", "nas_poza", "nasa_poza",
            "nume_mama_mireasa", "nume_tata_mireasa", "gand_parinti_mireasa",
            "parinti_mireasa_mama_poza", "parinti_mireasa_tata_poza",
            "nume_mama_mire", "nume_tata_mire", "gand_parinti_mire",
            "parinti_mire_mama_poza", "parinti_mire_tata_poza",
            "civila_nume_locatie", "civila_ora", "civila_link_maps", "civila_poza_locatie",
            "biserica_nume", "ora_biserica", "religioasa_link_maps", "religioasa_poza_locatie",
            "locatie_eveniment", "ora_locatie", "petrecere_link_maps", "petrecere_poza_locatie",
            "rsvp_activ", "rsvp_deadline",
        )
        
        # ... (Widgets - poți păstra dicționarul 'widgets' uriaș din codul tău original, 
        #      dar pentru a economisi spațiu aici, îl voi omite. El funcționează la fel.)
        #      Recomandarea mea: Copiază dicționarul 'widgets' din fișierul vechi forms.py.

    def _validate_time(self, value: str, label: str):
        if value and not TIME_RE.match(value):
            raise ValidationError(f"{label}: ora trebuie în format 24h HH:MM (ex: 14:30).")

    def clean_civila_ora(self):
        val = (self.cleaned_data.get("civila_ora") or "").strip()
        self._validate_time(val, "Starea civilă")
        return val

    def clean_ora_biserica(self):
        val = (self.cleaned_data.get("ora_biserica") or "").strip()
        self._validate_time(val, "Cununia religioasă")
        return val

    def clean_ora_locatie(self):
        val = (self.cleaned_data.get("ora_locatie") or "").strip()
        self._validate_time(val, "Petrecerea")
        return val

    def clean_link_personalizat(self):
        return (self.cleaned_data.get("link_personalizat") or "").strip().lower()

    def clean(self):
        cleaned = super().clean()
        dl = cleaned.get("rsvp_deadline")
        dn = cleaned.get("data_nunti")
        if dl and dn and dl > dn:
            self.add_error("rsvp_deadline", "Deadline-ul RSVP nu poate fi după data nunții.")
        
        # Validare unicitate link
        link = (cleaned.get("link_personalizat") or "")
        if self._owner and link:
            qs = Invitatie.objects.filter(owner=self._owner, link_personalizat=link)
            if self.instance and self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                self.add_error("link_personalizat", "Acest link este deja folosit.")
        return cleaned