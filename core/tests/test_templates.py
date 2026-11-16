"""
Fiecare template de invitație din tabela `Templates` se randează:
- în preview-ul din catalog (`/catalog/model/<alias>/`);
- pe pagina publică văzută de invitați (`/inv/<slug>/`), ca vizitator anonim.
"""
from django.test import TestCase, override_settings
from django.urls import reverse

from core.models import Templates

from .helpers import StaticeCaInProductie, creeaza_invitatie, creeaza_user, fara_loguri


def _status_sau_eroare(client, url):
    try:
        return client.get(url, secure=True).status_code
    except Exception as exc:  # noqa: BLE001 — orice eroare e raportată de test
        mesaj = str(exc).splitlines()[0][:160] if str(exc) else ""
        return f"{type(exc).__name__}: {mesaj}"


class TemplateInvitatieTest(StaticeCaInProductie, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = creeaza_user("mireasa")
        cls.sabloane = list(Templates.objects.order_by("id"))

    def test_exista_sabloane_in_db(self):
        self.assertTrue(self.sabloane, "Tabela Templates e goală după migrații.")

    def _verifica(self, construieste_url):
        erori = []
        with fara_loguri():
            for sablon in self.sabloane:
                url = construieste_url(sablon)
                rezultat = _status_sau_eroare(self.client, url)
                if rezultat != 200:
                    erori.append(f"#{sablon.id} {sablon.template_url}  {url}  →  {rezultat}")
        if erori:
            self.fail(
                f"\n{len(erori)} din {len(self.sabloane)} șabloane nu se randează:\n  "
                + "\n  ".join(erori)
            )

    @override_settings(FEATURE_FLAGS={"sabloane_alte_evenimente": True})
    def test_preview_catalog(self):
        # Flag pornit: verificăm că și șabloanele ascunse la lansare se randează.
        self._verifica(lambda s: reverse("afisare_model", kwargs={"model": s.alias}))

    def test_sabloanele_alte_evenimente_sunt_ascunse_la_lansare(self):
        ascuns = next(s for s in self.sabloane if s.categorie == "botez")
        nunta = next(s for s in self.sabloane if s.categorie == "nunta")
        catalog = self.client.get(reverse("catalog"), secure=True)
        self.assertNotContains(catalog, ascuns.alias)
        self.assertContains(catalog, nunta.alias)
        preview = self.client.get(reverse("afisare_model", kwargs={"model": ascuns.alias}), secure=True)
        self.assertEqual(preview.status_code, 404)

    def test_pagina_publica_pentru_invitati(self):
        def url_public(sablon):
            inv = creeaza_invitatie(
                self.owner, slug=f"test-sablon-{sablon.id}",
                sablon=sablon.template_url, cu_poze=True,
            )
            return reverse("inv_publica", kwargs={"slug_or_id": inv.link_personalizat})

        self._verifica(url_public)
