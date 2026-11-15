"""
Fiecare template de invitație din tabela `Templates` se randează:
- în preview-ul din catalog (`/catalog/model/<alias>/`);
- pe pagina publică văzută de invitați (`/inv/<slug>/`), ca vizitator anonim.
"""
from django.test import TestCase
from django.urls import reverse

from core.models import Templates

from .helpers import StaticeCaInProductie, creeaza_invitatie, creeaza_user, fara_loguri


def _status_sau_eroare(client, url):
    try:
        return client.get(url, secure=True).status_code
    except Exception as exc:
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

    def test_botez_lumina_acord_de_gen(self):
        inv = creeaza_invitatie(self.owner, slug="botez-test", sablon="botez_lumina.html",
                                cu_poze=False)
        url = reverse("inv_publica", kwargs={"slug_or_id": inv.link_personalizat})
        for prenume, asteptat in (("Maria", "Sunt botezată!"), ("Andrei", "Sunt botezat!")):
            inv.prenume_mireasa = prenume
            inv.save(update_fields=["prenume_mireasa"])
            self.assertContains(self.client.get(url, secure=True), asteptat)

    def test_preview_catalog(self):
        self._verifica(lambda s: reverse("afisare_model", kwargs={"model": s.alias}))

    def test_pagina_publica_pentru_invitati(self):
        def url_public(sablon):
            inv = creeaza_invitatie(
                self.owner, slug=f"test-sablon-{sablon.id}",
                sablon=sablon.template_url, cu_poze=True,
            )
            return reverse("inv_publica", kwargs={"slug_or_id": inv.link_personalizat})

        self._verifica(url_public)
