"""
Paginile de eroare (B37): un link greșit dă 404 cu pagina proprie, nu 500;
o eroare neprevăzută afișează pagina 500 proprie. Cu manifestul de producție.
"""
from django.test import TestCase, override_settings
from django.urls import path

from .helpers import StaticeCaInProductie, fara_loguri


def _view_care_crapa(request):
    raise RuntimeError("eroare de test")


urlpatterns = [path("crapa/", _view_care_crapa)]


class Pagina404Test(StaticeCaInProductie, TestCase):
    def test_link_gresit_de_invitatie_sau_galerie_da_404_propriu(self):
        for url in ("/inv/link-gresit/", "/galerie-publica/link-gresit/", "/pagina-inexistenta/"):
            with self.subTest(url=url):
                response = self.client.get(url, secure=True)
                self.assertEqual(response.status_code, 404)
                self.assertContains(response, "Pagina nu a fost găsită", status_code=404)
                self.assertContains(response, 'name="robots" content="noindex"', status_code=404)


@override_settings(ROOT_URLCONF=__name__)
class Pagina500Test(StaticeCaInProductie, TestCase):
    def test_eroare_neprevazuta_afiseaza_pagina_500_proprie(self):
        self.client.raise_request_exception = False
        with fara_loguri():
            response = self.client.get("/crapa/", secure=True)
        self.assertEqual(response.status_code, 500)
        self.assertNotIn(b"<h1>Server Error (500)</h1>", response.content)
        self.assertIn("500".encode(), response.content)
