"""B87: select-urile personalizate (.csel) trebuie să-și afișeze butonul — altfel orice <select> e invizibil.

Constructorul există în două locuri (site.js pentru paginile publice, inline în base_dashboard.html); verificat
și în Chromium la reparație. Testul prinde regresia fără browser: butonul creat e și adăugat în pagină.
"""
from pathlib import Path

from django.test import SimpleTestCase

RADACINA = Path(__file__).resolve().parents[1]
CONSTRUCTORI = [RADACINA / "static/scripts/site.js", RADACINA / "templates/utilizator/base_dashboard.html"]


class SelectPersonalizatTest(SimpleTestCase):
    def test_butonul_e_adaugat_in_pagina(self):
        for fisier in CONSTRUCTORI:
            with self.subTest(fisier=fisier.name):
                text = fisier.read_text(encoding="utf-8")
                self.assertIn("function buildCsel", text)
                self.assertIn("wrap.appendChild(trigger)", text)
