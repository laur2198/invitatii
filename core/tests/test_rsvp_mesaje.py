"""B88: invitatul vede mesajele după RSVP (erori, plafon) pe ORICE șablon de invitație.
Înainte, doar `belvedere_nocturn` le afișa — pe celelalte, un RSVP fără nume părea trimis, dar nu se salva."""
from pathlib import Path

from django.test import TestCase
from django.urls import reverse

from core.models import Raspunsuri

from .helpers import creeaza_invitatie, creeaza_user

MODELE = Path(__file__).resolve().parents[1] / "templates" / "modele"
SABLOANE = sorted(p.name for p in MODELE.glob("*.html") if not p.name.startswith("_"))


class MesajeRsvpTest(TestCase):
    def test_eroarea_rsvp_apare_pe_fiecare_sablon(self):
        self.assertGreaterEqual(len(SABLOANE), 10)
        owner = creeaza_user("ana")
        for i, sablon in enumerate(SABLOANE):
            inv = creeaza_invitatie(owner, slug=f"s{i}", sablon=sablon)
            with self.subTest(sablon=sablon):
                r = self.client.post(reverse("inv_publica", kwargs={"slug_or_id": inv.link_personalizat}),
                                     {"raspuns": "da", "prenume": "", "nume": ""})
                self.assertEqual(r.status_code, 200)
                self.assertContains(r, "Completează prenumele.", count=1)  # o dată, nu de două ori
        self.assertFalse(Raspunsuri.objects.exists())
