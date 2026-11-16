"""`creeaza_cont_demo`: refuză fără DEBUG, creează o nuntă completă, nu se dublează, --reset o recreează."""
import io

from django.contrib.auth.models import User
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from core.models import ChecklistTask, GalleryMedia, Invitatie, Purchase, Raspunsuri, SeatingPlan
from core.services import pachete
from core.services.verificare_email import email_verificat

EMAIL = "demo@fioriuniti.local"


def _ruleaza(*args) -> str:
    iesire = io.StringIO()
    call_command("creeaza_cont_demo", *args, stdout=iesire)
    return iesire.getvalue()


@override_settings(DEBUG=True)
class ContDemoTest(TestCase):
    def test_refuza_fara_debug(self):
        with override_settings(DEBUG=False), self.assertRaisesMessage(CommandError, "DEBUG=True"):
            _ruleaza()
        self.assertFalse(User.objects.exists())

    def test_creeaza_nunta_completa(self):
        iesire = _ruleaza()
        user = User.objects.get(email=EMAIL)
        parola = next(linie.split(": ", 1)[1] for linie in iesire.splitlines() if "Parolă" in linie)
        self.assertTrue(user.check_password(parola))
        self.assertTrue(email_verificat(user))
        inv = Invitatie.objects.get(owner=user)
        self.assertTrue(inv.e_publicata)
        self.assertEqual(pachete.drepturi(inv).pachet, "premium")
        self.assertEqual(Purchase.objects.get(invitation=inv).status, Purchase.STATUS_PAID)
        raspunsuri = Raspunsuri.objects.filter(invitatie=inv)
        self.assertEqual(raspunsuri.count(), 30)
        self.assertEqual(set(raspunsuri.values_list("raspuns", flat=True)), {"da", "nu", "poate"})
        self.assertTrue(inv.budget_categories.exists())
        self.assertTrue(ChecklistTask.objects.filter(invitation=inv, completed=True).exists())
        self.assertTrue(SeatingPlan.objects.filter(invitatie=inv).exists())
        self.assertGreaterEqual(GalleryMedia.objects.filter(invitation=inv).count(), 5)
        for cale in (reverse("login"), f"/inv/{inv.link_personalizat}/"):
            self.assertIn(cale, iesire)

    def test_login_si_paginile_merg(self):
        iesire = _ruleaza()
        parola = next(linie.split(": ", 1)[1] for linie in iesire.splitlines() if "Parolă" in linie)
        r = self.client.post(reverse("login"), {"email": EMAIL, "password": parola})
        self.assertRedirects(r, reverse("dashboard"), fetch_redirect_response=False)
        for nume in ("dashboard", "raspunsurile_mele", "budget_summary", "checklist", "organizare_mese",
                     "galerie_foto"):
            with self.subTest(pagina=nume):
                self.assertEqual(self.client.get(reverse(nume)).status_code, 200)

    def test_nu_se_dubleaza_iar_reset_recreeaza(self):
        _ruleaza()
        with self.assertRaisesMessage(CommandError, "--reset"):
            _ruleaza()
        vechi = User.objects.get(email=EMAIL).pk
        _ruleaza("--reset")
        self.assertEqual(User.objects.filter(email=EMAIL).count(), 1)
        self.assertNotEqual(User.objects.get(email=EMAIL).pk, vechi)
        self.assertEqual(Invitatie.all_objects.filter(link_personalizat="demo-ana-si-mihai").count(), 1)
        self.assertEqual(Purchase.objects.count(), 1)  # plata falsă veche ștearsă odată cu demo-ul
