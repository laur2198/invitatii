"""Formulare: Înregistrare și setările contului."""
from allauth.account.models import EmailAddress
from django import forms
from django.contrib.auth import authenticate, password_validation
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone

from core.models import Profile
from core.services.cont_nou import username_aleator


class SignupForm(forms.Form):
    """B18: înregistrare cu email + parolă + acceptarea termenilor. Username-ul e generat (nu se cere)."""

    email = forms.EmailField(
        label="Adresă de e-mail",
        widget=forms.EmailInput(attrs={"placeholder": "maria@exemplu.ro", "autocomplete": "email"}),
    )
    password1 = forms.CharField(
        label="Parolă",
        strip=False,
        help_text="Minimum 8 caractere. Nu poate fi similară cu adresa de e-mail.",
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )
    termeni = forms.BooleanField(
        label="Sunt de acord cu Termenii și Condițiile și cu Politica de confidențialitate.",
        error_messages={"required": "Trebuie să accepți termenii pentru a crea contul."},
    )

    def clean_email(self):
        email = self.cleaned_data.get("email", "").strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("Această adresă de e-mail este deja înregistrată.")
        return email

    def clean(self):
        cleaned = super().clean()
        parola = cleaned.get("password1")
        if parola:
            try:  # validatorii din AUTH_PASSWORD_VALIDATORS, inclusiv asemănarea cu emailul
                password_validation.validate_password(parola, User(email=cleaned.get("email", "")))
            except ValidationError as eroare:
                self.add_error("password1", eroare)
        return cleaned

    def save(self):
        user = User(username=username_aleator(), email=self.cleaned_data["email"])
        user.set_password(self.cleaned_data["password1"])
        user.save()
        Profile.objects.get_or_create(user=user, defaults={
            "email": user.email, "termeni_acceptati_la": timezone.now(),
        })
        return user


class LoginEmailForm(forms.Form):
    """B18: login doar cu email (backend-ul allauth caută după email, inclusiv adresele confirmate)."""

    email = forms.EmailField(
        label="Adresă de e-mail",
        widget=forms.EmailInput(attrs={"placeholder": "nume@exemplu.ro", "autocomplete": "email"}),
    )
    password = forms.CharField(
        label="Parolă", strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user_cache = None
        super().__init__(*args, **kwargs)

    def clean(self):
        email, parola = self.cleaned_data.get("email"), self.cleaned_data.get("password")
        if email and parola:
            self.user_cache = authenticate(self.request, email=email, password=parola)
            if self.user_cache is None:  # și pentru conturile dezactivate: același mesaj, fără indicii
                raise ValidationError("Adresa de e-mail sau parola nu sunt corecte.", code="invalid_login")
        return self.cleaned_data

    def get_user(self):
        return self.user_cache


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
            email_vechi, self._user.email = self._user.email, self.cleaned_data["email"]
            if commit:
                self._user.save(update_fields=["first_name", "last_name", "email"])
                if email_vechi.lower() != self._user.email.lower():
                    # B79: adresa veche rămânea în EmailAddress → login cu ea și „verificat” pe adresa nouă.
                    EmailAddress.objects.filter(user=self._user).exclude(email__iexact=self._user.email).delete()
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
