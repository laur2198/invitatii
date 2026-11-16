"""
Izolarea datelor între organizatori: userul B NU poate citi sau modifica obiectele userului A.

Rutele se iau automat din resolver: orice rută cu pk / *_id / *_pk / UUID în URL, plus API-urile
de galerie rezervate proprietarului (identificate după slug). Rutele viitoare sunt acoperite
fără efort. Pentru fiecare: B face GET și POST pe obiectul lui A.

Eșec = răspuns 2xx SAU orice modificare în datele lui A (snapshot serializat înainte/după).
Un 302 / 400 / 405 fără modificări e acceptat (nu expune și nu schimbă nimic).
"""
import json

from django.apps import apps
from django.core import serializers
from django.db import models, transaction
from django.test import TestCase
from django.urls import NoReverseMatch, reverse

from core.models import Invitatie

from .helpers import argumente_ruta, construieste_eveniment_complet, creeaza_user, fara_loguri, toate_rutele

# API-uri pe slug care sunt doar ale proprietarului (paginile publice pe slug sunt publice prin design).
SLUG_DOAR_PROPRIETAR = {"galerie_moderare", "galerie_auto_aprobare", "galerie_pending", "galerie_cereri_list"}
# Rute cu token: cine are linkul are acces, prin design (acceptarea invitației de colaborator).
EXCLUSE = {"colaborator_accepta", "password_reset_confirm"}
PAYLOAD_POST = {"inv": "", "action": "delete", "confirm": "1", "titlu": "B", "name": "B",
                "nume": "B", "prenume": "B", "raspuns": "da", "numar_persoane": "1"}


def _are_id(parametri):
    # slug_or_id = linkul public al invitației (pagini publice prin design) — nu e un id privat.
    return any(p == "pk" or (p.endswith(("_id", "_pk")) and p != "slug_or_id") for p in parametri)


def _snapshot(user, inv):
    """Toate rândurile legate de user/invitație (direct sau printr-un FK intermediar)."""
    rezultat = {"invitatie": serializers.serialize("json", Invitatie.all_objects.filter(pk=inv.pk))}
    for model in apps.get_app_config("core").get_models():
        filtre = models.Q(pk__in=[])
        for camp in model._meta.fields:
            if not camp.is_relation:
                continue
            tinta = camp.related_model
            if tinta is Invitatie:
                filtre |= models.Q(**{camp.name: inv})
            elif tinta is user.__class__:
                filtre |= models.Q(**{camp.name: user})
            else:
                for sub in tinta._meta.fields:
                    if sub.is_relation and sub.related_model is Invitatie:
                        filtre |= models.Q(**{f"{camp.name}__{sub.name}": inv})
        if filtre.children[1:]:
            rezultat[model.__name__] = serializers.serialize(
                "json", model._base_manager.filter(filtre).order_by("pk"))
    return rezultat


class IzolareAccesTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a = creeaza_user("organizator_a")
        cls.ids_a = construieste_eveniment_complet(cls.a, sufix="-a")
        cls.b = creeaza_user("organizator_b")
        cls.ids_b = construieste_eveniment_complet(cls.b, sufix="-b")

    def _rute_tinta(self):
        for nume, parametri in toate_rutele():
            if nume in EXCLUSE or not (_are_id(parametri) or nume in SLUG_DOAR_PROPRIETAR):
                continue
            kwargs = argumente_ruta(nume, parametri, self.ids_a)
            try:
                yield nume, reverse(nume, kwargs=kwargs) if kwargs is not None else None
            except NoReverseMatch:
                yield nume, None

    def _cere(self, metoda, url):
        inainte = _snapshot(self.a, self.ids_a["inv"])
        with transaction.atomic():
            if metoda == "GET":
                raspuns = self.client.get(url)
            else:
                date = {**PAYLOAD_POST, "inv": str(self.ids_a["inv"].pk)}
                raspuns = self.client.post(url, date)
                if raspuns.status_code < 300:
                    pass
                elif raspuns.status_code == 400:  # API JSON: reîncearcă cu corp JSON
                    raspuns = self.client.post(url, json.dumps(date), content_type="application/json")
            modificat = _snapshot(self.a, self.ids_a["inv"]) != inainte
            transaction.set_rollback(True)
        return raspuns.status_code, modificat

    def test_userul_b_nu_ajunge_la_obiectele_lui_a(self):
        self.client.force_login(self.b)
        verificate, picate, nerezolvate = 0, [], []
        with fara_loguri():
            for nume, url in self._rute_tinta():
                if url is None:
                    nerezolvate.append(nume)
                    continue
                for metoda in ("GET", "POST"):
                    try:
                        status, modificat = self._cere(metoda, url)
                    except Exception as exc:  # noqa: BLE001 — orice eroare e raportată de test
                        picate.append(f"{metoda} {url} ({nume}) → excepție {type(exc).__name__}")
                        continue
                    verificate += 1
                    if 200 <= status < 300 or modificat:
                        motiv = "date ale lui A modificate" if modificat else f"HTTP {status}"
                        picate.append(f"{metoda} {url} ({nume}) → {motiv}")
        self.assertFalse(nerezolvate, f"Rute cu id fără valori de test: {nerezolvate}")
        self.assertGreater(verificate, 40, "Prea puține rute verificate — enumerarea e stricată.")
        self.assertFalse(picate, f"\n{len(picate)} acces(e) ale lui B la datele lui A:\n  " + "\n  ".join(picate))
