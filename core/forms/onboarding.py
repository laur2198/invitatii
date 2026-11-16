"""Formular: onboarding-ul unui cont nou — cine se căsătorește, când, unde, cu câți invitați."""
from datetime import date

from django import forms
from django.core.exceptions import ValidationError

LUNI = [
    (1, "ianuarie"), (2, "februarie"), (3, "martie"), (4, "aprilie"), (5, "mai"), (6, "iunie"),
    (7, "iulie"), (8, "august"), (9, "septembrie"), (10, "octombrie"), (11, "noiembrie"), (12, "decembrie"),
]
ANI_IN_AVANS = 5  # o nuntă planificată mai departe de atât e aproape sigur o greșeală de tastare

MOD_EXACTA = "exacta"
MOD_ESTIMATA = "estimata"


def _ani_posibili(azi: date):
    return [(an, str(an)) for an in range(azi.year, azi.year + ANI_IN_AVANS + 1)]


class OnboardingForm(forms.Form):
    prenume_mireasa = forms.CharField(label="Prenume mireasă", max_length=255)
    prenume_mire = forms.CharField(label="Prenume mire", max_length=255)

    mod_data = forms.ChoiceField(
        label="Data nunții",
        choices=[(MOD_EXACTA, "Știm data"), (MOD_ESTIMATA, "Nu avem încă data")],
        initial=MOD_EXACTA,
        widget=forms.RadioSelect,
    )
    data_nunti = forms.DateField(label="Data", required=False, widget=forms.DateInput(attrs={"type": "date"}))
    luna_estimata = forms.TypedChoiceField(label="Luna", choices=LUNI, coerce=int, required=False)
    an_estimat = forms.TypedChoiceField(label="Anul", choices=[], coerce=int, required=False)

    oras = forms.CharField(label="Orașul nunții", max_length=255, required=False)
    total_guests_expected = forms.IntegerField(
        label="Câți invitați estimați?", min_value=0, max_value=5000, required=False,
    )
    termeni = forms.BooleanField(
        label="Sunt de acord cu Termenii și Condițiile și cu Politica de confidențialitate.",
        error_messages={"required": "Trebuie să accepți termenii pentru a continua."},
    )

    def __init__(self, *args, cere_termeni: bool = False, azi: date | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.azi = azi or date.today()
        self.fields["an_estimat"].choices = _ani_posibili(self.azi)
        if not cere_termeni:  # cont din formular: termenii sunt acceptați la înregistrare
            del self.fields["termeni"]

    def clean_prenume_mireasa(self):
        return self.cleaned_data["prenume_mireasa"].strip()

    def clean_prenume_mire(self):
        return self.cleaned_data["prenume_mire"].strip()

    def clean_oras(self):
        return self.cleaned_data.get("oras", "").strip()

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("mod_data") == MOD_ESTIMATA:
            cleaned["data_nunti"] = None
            cleaned["data_estimata"] = self._data_estimata(cleaned)
        else:
            cleaned["data_estimata"] = None
            self._verifica_data_exacta(cleaned)
        return cleaned

    def _verifica_data_exacta(self, cleaned):
        data = cleaned.get("data_nunti")
        if data is None:
            if "data_nunti" not in self.errors:
                self.add_error("data_nunti", "Alege data nunții sau „Nu avem încă data”.")
        elif data < self.azi:
            self.add_error("data_nunti", "Data nunții nu poate fi în trecut.")
        elif data.year > self.azi.year + ANI_IN_AVANS:
            self.add_error("data_nunti", f"Alege o dată în următorii {ANI_IN_AVANS} ani.")

    def _data_estimata(self, cleaned):
        luna, an = cleaned.get("luna_estimata"), cleaned.get("an_estimat")
        if not luna or not an:
            raise ValidationError("Alege luna și anul estimate.")
        estimata = date(an, luna, 1)
        if estimata < self.azi.replace(day=1):
            self.add_error("luna_estimata", "Luna estimată nu poate fi în trecut.")
        return estimata
