"""
Funcțiile ascunse la lansare (feature flags OFF) nu apar nicăieri în UI și rutele lor dau 404.
Parcurge toate paginile GET (anonim + logat cu un eveniment complet) și caută linkuri spre ele.
"""
import re

from django.db import transaction
from django.test import TestCase
from django.urls import NoReverseMatch, reverse

from .helpers import (
    argumente_ruta,
    construieste_eveniment_complet,
    creeaza_user,
    fara_loguri,
    toate_rutele,
)

# Rutele fiecărei funcții ascunse (prefixe de URL; {slug} = linkul public, {pk} = id-ul invitației).
RUTE_ASCUNSE = {
    "playlist": ["/playlist/", "/inv/{slug}/playlist/"],
    "sondaje": ["/sondaje/", "/inv/{slug}/sondaje/"],
    "ecard": ["/ecard/", "/inv/{slug}/ecard/"],
    "dar_digital": ["/dar-digital/", "/inv/{slug}/dar/"],
    "wishlist": ["/wishlist/", "/inv/{slug}/wishlist/"],
    "transport": ["/transport/", "/inv/{slug}/transport/"],
    "etichete": ["/etichete/"],
    "statistici_extinse": ["/stats/"],
    "export_invitatie": ["/invitatie/{pk}/export/jpg/", "/invitatie/{pk}/export/pdf/"],
}


class FunctiiAscunseTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = creeaza_user("mireasa")
        cls.ids = construieste_eveniment_complet(cls.owner)
        valori = {"slug": cls.ids["inv"].link_personalizat, "pk": cls.ids["inv"].pk}
        cls.tipare = {
            flag: re.compile("|".join(re.escape(p.format(**valori)) for p in prefixe))
            for flag, prefixe in RUTE_ASCUNSE.items()
        }

    def _pagini_html(self):
        with fara_loguri():
            for nume, parametri in toate_rutele():
                kwargs = argumente_ruta(nume, parametri, self.ids)
                try:
                    url = reverse(nume, kwargs=kwargs or None) if kwargs is not None else None
                except NoReverseMatch:
                    url = None
                if not url:
                    continue
                with transaction.atomic():
                    response = self.client.get(url)
                    transaction.set_rollback(True)
                if response.status_code == 200 and "html" in response.get("Content-Type", ""):
                    yield url, response.content.decode("utf-8", errors="replace")

    def _verifica_fara_linkuri(self):
        gasite = []
        for url, html in self._pagini_html():
            for flag, tipar in self.tipare.items():
                potrivire = tipar.search(html)
                if potrivire and not url.startswith(potrivire.group(0)):
                    gasite.append(f"{url} → link spre „{flag}” ({potrivire.group(0)})")
        self.assertFalse(gasite, "\nLinkuri spre funcții ascunse:\n  " + "\n  ".join(gasite))

    def test_anonim_nu_vede_linkuri_spre_functii_ascunse(self):
        self._verifica_fara_linkuri()

    def test_logat_nu_vede_linkuri_spre_functii_ascunse(self):
        self.client.force_login(self.owner)
        self._verifica_fara_linkuri()

    def test_rutele_functiilor_ascunse_dau_404(self):
        self.client.force_login(self.owner)
        valori = {"slug": self.ids["inv"].link_personalizat, "pk": self.ids["inv"].pk}
        for flag, prefixe in RUTE_ASCUNSE.items():
            for prefix in prefixe:
                url = prefix.format(**valori)
                with self.subTest(flag=flag, url=url):
                    self.assertEqual(self.client.get(url).status_code, 404)
