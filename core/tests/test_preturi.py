"""Prețurile oficiale (CLAUDE.md) în fixture-ul plans.json și pe pagina /preturi/ (B15)."""
from decimal import Decimal

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from core.models import Plan

PRETURI_OFICIALE = {"esential": "179", "complet": "299", "premium": "449", "galerie": "199"}


class PreturiTest(TestCase):
    def setUp(self):
        call_command("loaddata", "plans", verbosity=0)

    def test_fixture_are_preturile_oficiale(self):
        preturi = {p.slug: p.price for p in Plan.objects.all()}
        self.assertEqual(preturi, {s: Decimal(v) for s, v in PRETURI_OFICIALE.items()})
        self.assertTrue(all(p.currency == "RON" for p in Plan.objects.all()))

    def test_galeria_e_add_on_activ_din_s7_doar_pentru_esential(self):
        galerie = Plan.objects.get(slug="galerie")
        self.assertTrue(galerie.is_active)  # S7: se cumpără (doar pe Esențial — services/oferte.py)
        self.assertEqual(galerie.max_events, 0)
        self.assertIn("Esențial", galerie.description)

    def test_pagina_de_preturi_arata_cele_3_pachete(self):
        response = self.client.get(reverse("preturi"))
        self.assertEqual(response.status_code, 200)
        for nume in ("Esențial", "Complet", "Premium"):
            self.assertContains(response, nume)
        self.assertNotContains(response, 'value="galerie"')
        self.assertContains(response, "Cel mai popular", count=1)
