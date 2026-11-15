"""
Smoke test: fiecare rută GET a aplicației nu dă 500, cu DEBUG=False și cu
manifestul static real (ca în producție), atât pentru vizitator anonim, cât și
pentru un user logat cu o invitație.

+ `collectstatic` trebuie să treacă (fără manifest, în producție toate paginile dau 500).
"""
import tempfile

from django.conf import settings
from django.core.management import call_command
from django.db import transaction
from django.test import TestCase, override_settings
from django.urls import NoReverseMatch, reverse

from .helpers import (
    StaticeCaInProductie,
    argumente_ruta,
    construieste_eveniment_complet,
    creeaza_user,
    fara_loguri,
    toate_rutele,
)
from .runner import STORAGES_PRODUCTIE


def _cere(client, url):
    """GET izolat într-un savepoint, ca efectele unei rute să nu le afecteze pe celelalte."""
    try:
        with transaction.atomic():
            response = client.get(url, secure=True)
            transaction.set_rollback(True)
    except Exception as exc:  # noqa: BLE001 — orice eroare e raportată de test
        mesaj = str(exc).splitlines()[0][:160] if str(exc) else ""
        return f"{type(exc).__name__}: {mesaj}"
    if response.status_code >= 500:
        return f"HTTP {response.status_code}"
    return None


class SmokeTest(StaticeCaInProductie, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = creeaza_user("mireasa")
        cls.ids = construieste_eveniment_complet(cls.owner)

    def _parcurge(self, client, query=""):
        erori, sarite, verificate = [], [], 0
        with fara_loguri():
            for nume, parametri in toate_rutele():
                kwargs = argumente_ruta(nume, parametri, self.ids)
                if kwargs is None:
                    sarite.append(nume)
                    continue
                try:
                    url = reverse(nume, kwargs=kwargs or None)
                except NoReverseMatch:
                    sarite.append(nume)
                    continue
                verificate += 1
                eroare = _cere(client, url + query)
                if eroare:
                    erori.append(f"{url}  →  {eroare}")
        return erori, sarite, verificate

    def _raporteaza(self, cine, erori, sarite, verificate):
        self.assertGreater(verificate, 100, "Prea puține rute verificate — enumerarea e stricată.")
        if erori:
            self.fail(
                f"\n[{cine}] {len(erori)} din {verificate} rute dau 500 "
                f"(sărite, fără reverse posibil: {', '.join(sarite) or '—'}):\n  "
                + "\n  ".join(erori)
            )

    def test_debug_e_dezactivat(self):
        self.assertFalse(settings.DEBUG)

    def test_anonim_nicio_ruta_nu_da_500(self):
        self._raporteaza("anonim", *self._parcurge(self.client))

    def test_logat_nicio_ruta_nu_da_500(self):
        self.client.force_login(self.owner)
        self._raporteaza("logat", *self._parcurge(self.client))

    # Oricine poate scrie un ?inv= greșit în URL (link trunchiat, copiat greșit).
    def test_anonim_inv_invalid_nu_da_500(self):
        self._raporteaza("anonim, ?inv invalid", *self._parcurge(self.client, "?inv=nu-e-uuid"))

    def test_logat_inv_invalid_nu_da_500(self):
        self.client.force_login(self.owner)
        self._raporteaza("logat, ?inv invalid", *self._parcurge(self.client, "?inv=nu-e-uuid"))


class CollectstaticTest(TestCase):
    """Fără collectstatic reușit nu există manifest → în producție toate paginile dau 500."""

    def test_collectstatic_trece(self):
        with tempfile.TemporaryDirectory() as static_root:
            with override_settings(STATIC_ROOT=static_root, STORAGES=STORAGES_PRODUCTIE):
                call_command("collectstatic", interactive=False, verbosity=0)
                manifest = settings.STORAGES["staticfiles"]["BACKEND"]
        self.assertIn("Manifest", manifest, "Producția trebuie să folosească manifestul.")
