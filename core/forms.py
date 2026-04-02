from django import forms
from django.contrib.auth.forms import UserCreationForm, PasswordChangeForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
import re
from datetime import date
from core.models import BudgetCategory, BudgetItem, Invitatie, Profile, Raspunsuri, Vendor


LINK_RE = re.compile(r"^[A-Za-z0-9_-]+$")  # litere, cifre, '-' și '_'
TIME_RE = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")  # HH:MM 24h

class InvitatieForm(forms.ModelForm):
    clear_password = forms.BooleanField(
        required=False,
        label="Elimină parola de acces",
        help_text="Bifează pentru a elimina parola de acces existentă.",
    )

    clear_password = forms.BooleanField(
        required=False,
        label="Sterge parola de acces",
        help_text="Bifează pentru a elimina parola și a face invitația accesibilă fără parolă.",
    )

    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        self._owner = owner
        # Never show the hash back in the password field
        self.fields["access_password"].required = False
        self.fields["access_password"].initial = ""
        if self.instance and self.instance.pk:
            self.initial["access_password"] = ""
            # Show clear checkbox only if a password is currently set
            self.fields["clear_password"].widget.attrs["data-show-if-password"] = "true"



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
            "rsvp_activ", "rsvp_deadline", "total_guests_expected",

            # — Acces & vizibilitate —
            "access_password",
            "is_public",
            "expiry_date",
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
    nume = forms.CharField(
        required=True,
        label="Nume",
        widget=forms.TextInput(attrs={"placeholder": "Ionescu"}),
    )
    prenume = forms.CharField(
        required=True,
        label="Prenume",
        widget=forms.TextInput(attrs={"placeholder": "Maria"}),
    )
    email = forms.EmailField(
        required=True,
        label="Adresă de e-mail",
        widget=forms.EmailInput(attrs={"placeholder": "maria@exemplu.ro"}),
    )

    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2", "nume", "prenume")
        labels = {
            "username": "Nume de utilizator",
        }
        help_texts = {
            "username": "Maxim 150 de caractere. Litere, cifre și @/./+/-/_ .",
        }
        error_messages = {
            "username": {
                "unique": "Acest nume de utilizator este deja folosit.",
            }
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Mesaje de validare parolă în română
        self.fields["password1"].label = "Parolă"
        self.fields["password1"].help_text = (
            "Minimum 8 caractere. Nu poate fi similară cu datele personale."
        )
        self.fields["password2"].label = "Confirmă parola"
        self.fields["password2"].help_text = "Introdu aceeași parolă pentru verificare."

    def clean_email(self):
        email = self.cleaned_data.get("email", "").strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("Această adresă de e-mail este deja înregistrată.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        # Salvează emailul și pe obiectul User (necesar pentru resetare parolă)
        user.email = self.cleaned_data.get("email", "")
        user.first_name = self.cleaned_data.get("prenume", "")
        user.last_name = self.cleaned_data.get("nume", "")
        if commit:
            user.save()
            Profile.objects.get_or_create(
                user=user,
                defaults={
                    "nume": self.cleaned_data.get("nume", ""),
                    "prenume": self.cleaned_data.get("prenume", ""),
                    "email": user.email,
                },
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


# ─── Account settings forms ──────────────────────────────────────────────────

class ProfileInfoForm(forms.ModelForm):
    """Editare informații de bază: nume, prenume, email, telefon."""
    first_name = forms.CharField(
        label="Prenume", max_length=150, required=False,
        widget=forms.TextInput(attrs={"placeholder": "Prenumele tău"}),
    )
    last_name = forms.CharField(
        label="Nume", max_length=150, required=False,
        widget=forms.TextInput(attrs={"placeholder": "Numele tău"}),
    )
    email = forms.EmailField(
        label="Adresă de e-mail", required=True,
        widget=forms.EmailInput(attrs={"placeholder": "email@exemplu.ro"}),
    )

    class Meta:
        model = Profile
        fields = ["avatar", "phone"]
        labels = {"avatar": "Fotografie profil", "phone": "Telefon"}
        widgets = {
            "phone": forms.TextInput(attrs={"placeholder": "+40 700 000 000"}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self._user = user
        if user:
            self.fields["first_name"].initial = user.first_name
            self.fields["last_name"].initial = user.last_name
            self.fields["email"].initial = user.email

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        qs = User.objects.filter(email__iexact=email)
        if self._user:
            qs = qs.exclude(pk=self._user.pk)
        if qs.exists():
            raise ValidationError("Această adresă de e-mail este deja folosită de un alt cont.")
        return email

    def save(self, commit=True):
        profile = super().save(commit=False)
        if self._user:
            self._user.first_name = self.cleaned_data.get("first_name", "")
            self._user.last_name = self.cleaned_data.get("last_name", "")
            self._user.email = self.cleaned_data["email"]
            if commit:
                self._user.save(update_fields=["first_name", "last_name", "email"])
        if commit:
            profile.save()
        return profile


class AccountPasswordChangeForm(PasswordChangeForm):
    """Wrapper cu etichete în română."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["old_password"].label = "Parola curentă"
        self.fields["new_password1"].label = "Parola nouă"
        self.fields["new_password2"].label = "Confirmă parola nouă"
        self.fields["old_password"].widget.attrs["placeholder"] = "Parola ta actuală"
        self.fields["new_password1"].widget.attrs["placeholder"] = "Minim 8 caractere"
        self.fields["new_password2"].widget.attrs["placeholder"] = "Repetă parola nouă"
        self.fields["new_password1"].help_text = ""


