from django import forms
from core.models import BudgetCategory, BudgetItem, Invitatie, Profile, Raspunsuri, Vendor
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
import re
from datetime import date
from django.core.exceptions import ValidationError


LINK_RE = re.compile(r"^[A-Za-z0-9_-]+$")  # litere, cifre, '-' și '_'
TIME_RE = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")  # HH:MM 24h

class InvitatieForm(forms.ModelForm):

    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        self._owner = owner

        

    class Meta:
        model = Invitatie
        fields = (
            # — Cuplu / intro / data / oraș —
            "nume_mireasa", "prenume_mireasa",
            "nume_mire", "prenume_mire",
            "intro_miri", "gand_miri",
            "data_nunti", "oras",

            # — Link public —
            "link_personalizat",

            # — Imagini principale —
            "imagine_coperta", "mireasa_poza", "mire_poza",

            # — Nași —
            "nume_nas", "nume_nasa", "gand_nasi",
            "nas_poza", "nasa_poza",

            # — Părinți mireasă —
            "nume_mama_mireasa", "nume_tata_mireasa", "gand_parinti_mireasa",
            "parinti_mireasa_mama_poza", "parinti_mireasa_tata_poza",

            # — Părinți mire —
            "nume_mama_mire", "nume_tata_mire", "gand_parinti_mire",
            "parinti_mire_mama_poza", "parinti_mire_tata_poza",

            # — Locații & ore —
            "civila_nume_locatie", "civila_ora", "civila_link_maps", "civila_poza_locatie",
            "biserica_nume", "ora_biserica", "religioasa_link_maps", "religioasa_poza_locatie",
            "locatie_eveniment", "ora_locatie", "petrecere_link_maps", "petrecere_poza_locatie",

            # — Config RSVP (nu răspunsuri) —
            "rsvp_activ", "rsvp_deadline",
        )

        widgets = {
             # — texte scurte —
            "nume_mireasa": forms.TextInput(attrs={"placeholder": "Nume mireasă"}),
            "prenume_mireasa": forms.TextInput(attrs={"placeholder": "Prenume mireasă"}),
            "nume_mire": forms.TextInput(attrs={"placeholder": "Nume mire"}),
            "prenume_mire": forms.TextInput(attrs={"placeholder": "Prenume mire"}),
            # — texte mai lungi —
            "intro_miri": forms.Textarea(attrs={"rows": 2, "placeholder": "Mesaj introductiv"}),
            "gand_miri": forms.Textarea(attrs={"rows": 2, "placeholder": "Gând pentru invitați"}),
            "gand_nasi": forms.Textarea(attrs={"rows": 2, "placeholder": "Un gând al nașilor"}),

            "oras": forms.TextInput(attrs={"placeholder": "Oraș"}),
            "data_nunti": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),

            "link_personalizat": forms.TextInput(attrs={"placeholder": "ex: ana-si-mihai"}),

            # — civilă —
            "civila_nume_locatie": forms.TextInput(attrs={"placeholder": "Starea civilă – locație"}),
            # Variantă A (păstrezi CharField + regex):
            "civila_ora": forms.TextInput(attrs={"placeholder": "HH:MM (24h)", "inputmode": "numeric"}),
            # Variantă B (dacă ai TimeField în model):
            # "civila_ora": forms.TimeInput(format="%H:%M", attrs={"placeholder": "HH:MM", "step": "60"}),

            "civila_link_maps": forms.URLInput(attrs={"placeholder": "https://maps..."}),

            # — religioasă —
            "biserica_nume": forms.TextInput(attrs={"placeholder": "Cununie religioasă — biserica"}),
            "ora_biserica": forms.TextInput(attrs={"placeholder": "HH:MM (24h)", "inputmode": "numeric"}),
            # sau TimeInput ca mai sus
            "religioasa_link_maps": forms.URLInput(attrs={"placeholder": "https://maps..."}),

            # — petrecere —
            "locatie_eveniment": forms.TextInput(attrs={"placeholder": "Restaurant / Sală"}),
            "ora_locatie": forms.TextInput(attrs={"placeholder": "HH:MM (24h)", "inputmode": "numeric"}),
            "petrecere_link_maps": forms.URLInput(attrs={"placeholder": "https://maps..."}),

            # — RSVP —
            "rsvp_activ": forms.CheckboxInput(),
            "rsvp_deadline": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),

            # — imagini (uniform accept) —
            "imagine_coperta": forms.ClearableFileInput(attrs={"accept": "image/*"}),
            "mireasa_poza": forms.ClearableFileInput(attrs={"accept": "image/*"}),
            "mire_poza": forms.ClearableFileInput(attrs={"accept": "image/*"}),
            "nasa_poza": forms.ClearableFileInput(attrs={"accept": "image/*"}),
            "nas_poza": forms.ClearableFileInput(attrs={"accept": "image/*"}),
            "parinti_mireasa_tata_poza": forms.ClearableFileInput(attrs={"accept": "image/*"}),
            "parinti_mireasa_mama_poza": forms.ClearableFileInput(attrs={"accept": "image/*"}),
            "parinti_mire_tata_poza": forms.ClearableFileInput(attrs={"accept": "image/*"}),
            "parinti_mire_mama_poza": forms.ClearableFileInput(attrs={"accept": "image/*"}),
            "civila_poza_locatie": forms.ClearableFileInput(attrs={"accept": "image/*"}),
            "religioasa_poza_locatie": forms.ClearableFileInput(attrs={"accept": "image/*"}),
            "petrecere_poza_locatie": forms.ClearableFileInput(attrs={"accept": "image/*"}),
        }
        help_texts = {
            "civila_ora": "Format 24h HH:MM (ex: 14:30)",
            "ora_biserica": "Format 24h HH:MM (ex: 16:00)",
            "ora_locatie": "Format 24h HH:MM (ex: 19:30)",
            "link_personalizat": "Doar litere/cifre și - sau _. Lasă gol dacă nu vrei link custom.",
        }

        error_messages = {
            "link_personalizat": {
                "invalid": "Folosește doar litere, cifre, '-' sau '_' (fără spații).",
            }
        }

    # — Validări ore —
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

    # — Link personalizat: normalizare minimă —
    def clean_link_personalizat(self):
        return (self.cleaned_data.get("link_personalizat") or "").strip().lower()

    def clean(self):
        cleaned = super().clean()

        # Deadline logic simplă
        dl = cleaned.get("rsvp_deadline")
        dn = cleaned.get("data_nunti")
        if dl and dn and dl > dn:
            self.add_error("rsvp_deadline", "Deadline-ul RSVP nu poate fi după data nunții.")
        if cleaned.get("rsvp_activ") and dl and dl < date.today():
            self.add_error("rsvp_deadline", "Deadline-ul RSVP nu poate fi în trecut dacă RSVP este activ.")

        # Unicitate link per owner (dacă a fost furnizat owner din view)
        link = (cleaned.get("link_personalizat") or "")
        if self._owner and link:
            qs = Invitatie.objects.filter(owner=self._owner, link_personalizat=link)
            if self.instance and self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                self.add_error("link_personalizat", "Acest link este deja folosit în contul tău.")

        return cleaned

class SignupForm(UserCreationForm):
    nume = forms.CharField(required=True)
    prenume = forms.CharField(required=True)
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2", "nume", "prenume")

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            Profile.objects.create(
                user=user,
                nume=self.cleaned_data.get("nume", ""),
                prenume=self.cleaned_data.get("prenume", ""),
                email=self.cleaned_data.get("email", "")
            )
        return user


class BudgetItemForm(forms.ModelForm):
    vendor_ref = forms.ModelChoiceField(
        queryset=Vendor.objects.none(),
        required=False,
        empty_label="Select a vendor",
    )

    class Meta:
        model = BudgetItem
        fields = (
            "title",
            "estimated_amount",
            "actual_amount",
            "status",
            "due_date",
            "vendor_ref",
            "vendor",
            "attachment",
            "notes",
        )
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "Ex: Fotograf"}),
            "estimated_amount": forms.NumberInput(attrs={"min": "0", "step": "0.01"}),
            "actual_amount": forms.NumberInput(attrs={"min": "0", "step": "0.01"}),
            "status": forms.Select(),
            "due_date": forms.DateInput(attrs={"type": "date"}),
            "vendor": forms.TextInput(attrs={"placeholder": "Optional"}),
            "attachment": forms.ClearableFileInput(),
            "notes": forms.Textarea(attrs={"rows": 3, "placeholder": "Optional"}),
        }
        help_texts = {
            "estimated_amount": "0 allowed.",
            "actual_amount": "0 allowed.",
        }

    def __init__(self, *args, event=None, **kwargs):
        super().__init__(*args, **kwargs)
        if event is not None:
            self.fields["vendor_ref"].queryset = Vendor.objects.filter(event=event).order_by(
                "name"
            )

    def clean(self):
        cleaned = super().clean()
        for field in ("estimated_amount", "actual_amount"):
            value = cleaned.get(field)
            if value is not None and value < 0:
                self.add_error(field, "Valorile negative nu sunt permise.")
        return cleaned


class BudgetCurrencyForm(forms.ModelForm):
    class Meta:
        model = Invitatie
        fields = ("currency",)


class BudgetCategoryForm(forms.ModelForm):
    class Meta:
        model = BudgetCategory
        fields = ("name", "order")
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Category name"}),
            "order": forms.NumberInput(attrs={"min": "0", "step": "1"}),
        }
        help_texts = {
            "order": "Optional. Lower comes first.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["order"].required = False

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("order") in (None, ""):
            cleaned["order"] = 0
        return cleaned
    

