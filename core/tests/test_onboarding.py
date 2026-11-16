"""Onboarding: formularul, crearea invitației, data exactă vs. estimată, termenii pentru conturile sociale."""
from datetime import date, timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from core.forms.onboarding import OnboardingForm
from core.models import EventCollaborator, Invitatie, Profile

from .helpers import PAROLA_TEST, creeaza_invitatie, creeaza_user

AZI = date(2026, 11, 16)


def _date(**extra):
    return {"prenume_mireasa": " Ana ", "prenume_mire": "Mihai", "mod_data": "exacta",
            "data_nunti": "2027-06-12", "oras": "Cluj", "total_guests_expected": "120", **extra}


def _cont_nou(termeni=True, email="nou@exemplu.ro"):
    from django.utils import timezone
    user = User.objects.create_user(username=f"u_{email[:3]}", email=email, password=PAROLA_TEST)
    Profile.objects.create(user=user, onboarding_done=False,
                           termeni_acceptati_la=timezone.now() if termeni else None)
    return user


class FormularTest(TestCase):
    def _form(self, cere_termeni=False, **date_):
        return OnboardingForm(_date(**date_), cere_termeni=cere_termeni, azi=AZI)

    def test_data_exacta(self):
        f = self._form()
        self.assertTrue(f.is_valid(), f.errors)
        self.assertEqual(f.cleaned_data["data_nunti"], date(2027, 6, 12))
        self.assertIsNone(f.cleaned_data["data_estimata"])
        self.assertEqual(f.cleaned_data["prenume_mireasa"], "Ana")

    def test_data_estimata_luna_si_an(self):
        f = self._form(mod_data="estimata", data_nunti="", luna_estimata="9", an_estimat="2027")
        self.assertTrue(f.is_valid(), f.errors)
        self.assertIsNone(f.cleaned_data["data_nunti"])
        self.assertEqual(f.cleaned_data["data_estimata"], date(2027, 9, 1))

    def test_estimata_ignora_o_data_exacta_trimisa_din_greseala(self):
        f = self._form(mod_data="estimata", luna_estimata="9", an_estimat="2027")
        self.assertTrue(f.is_valid(), f.errors)
        self.assertIsNone(f.cleaned_data["data_nunti"])

    def test_luna_curenta_e_acceptata_luna_trecuta_nu(self):
        self.assertTrue(self._form(mod_data="estimata", luna_estimata="11", an_estimat="2026").is_valid())
        f = self._form(mod_data="estimata", luna_estimata="10", an_estimat="2026")
        self.assertFalse(f.is_valid())
        self.assertIn("luna_estimata", f.errors)

    def test_estimata_fara_luna_sau_an(self):
        self.assertFalse(self._form(mod_data="estimata", luna_estimata="", an_estimat="2027").is_valid())
        self.assertFalse(self._form(mod_data="estimata", luna_estimata="5", an_estimat="").is_valid())

    def test_an_in_afara_listei_e_respins(self):
        self.assertFalse(self._form(mod_data="estimata", luna_estimata="5", an_estimat="2040").is_valid())

    def test_data_exacta_lipsa_in_trecut_sau_prea_departe(self):
        for valoare in ("", "2026-11-15", "2033-01-01", "nu-e-data"):
            with self.subTest(valoare=valoare):
                f = self._form(data_nunti=valoare)
                self.assertFalse(f.is_valid())
                self.assertIn("data_nunti", f.errors)
        self.assertTrue(self._form(data_nunti=AZI.isoformat()).is_valid())  # azi e permis

    def test_prenumele_sunt_obligatorii(self):
        self.assertFalse(self._form(prenume_mire="   ").is_valid())

    def test_oras_si_invitati_optionale(self):
        f = self._form(oras="", total_guests_expected="")
        self.assertTrue(f.is_valid(), f.errors)
        self.assertFalse(self._form(total_guests_expected="-3").is_valid())

    def test_termenii_doar_cand_se_cer(self):
        self.assertNotIn("termeni", self._form().fields)
        self.assertFalse(self._form(cere_termeni=True).is_valid())
        self.assertTrue(self._form(cere_termeni=True, termeni="on").is_valid())


class OnboardingViewTest(TestCase):
    def setUp(self):
        self.user = _cont_nou()
        self.client.force_login(self.user)
        self.url = reverse("onboarding")

    def test_pagina_se_deschide(self):
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Nu avem încă data")
        self.assertNotContains(r, 'name="termeni"')
        self.assertContains(r, "noindex")

    def test_creeaza_invitatia_si_marcheaza_contul(self):
        r = self.client.post(self.url, _date(data_nunti=(date.today() + timedelta(days=200)).isoformat()))
        inv = Invitatie.objects.get(owner=self.user)
        self.assertRedirects(r, f"{reverse('dashboard')}?inv={inv.id}", fetch_redirect_response=False)
        self.assertEqual((inv.prenume_mireasa, inv.prenume_mire, inv.oras, inv.total_guests_expected),
                         ("Ana", "Mihai", "Cluj", 120))
        self.assertIsNone(inv.data_estimata)
        self.assertTrue(Profile.objects.get(user=self.user).onboarding_done)

    def test_data_estimata_ajunge_pe_invitatie(self):
        an = date.today().year + 1
        self.client.post(self.url, _date(mod_data="estimata", data_nunti="", luna_estimata="5", an_estimat=str(an)))
        inv = Invitatie.objects.get(owner=self.user)
        self.assertIsNone(inv.data_nunti)
        self.assertEqual(inv.data_estimata, date(an, 5, 1))
        self.assertEqual(inv.data_referinta, date(an, 5, 1))

    def test_formular_invalid_nu_creeaza_nimic(self):
        r = self.client.post(self.url, _date(prenume_mireasa=""))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Invitatie.objects.filter(owner=self.user).exists())
        self.assertFalse(Profile.objects.get(user=self.user).onboarding_done)

    def test_dupa_onboarding_nu_se_mai_repeta(self):
        self.client.post(self.url, _date(data_nunti=(date.today() + timedelta(days=200)).isoformat()))
        self.assertRedirects(self.client.get(self.url), reverse("dashboard"), fetch_redirect_response=False)
        self.client.post(self.url, _date(data_nunti=(date.today() + timedelta(days=200)).isoformat()))
        self.assertEqual(Invitatie.objects.filter(owner=self.user).count(), 1)  # fără dublură

    def test_anonim_e_trimis_la_login(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)


class TermeniContSocialTest(TestCase):
    def test_contul_social_accepta_termenii_in_onboarding(self):
        user = _cont_nou(termeni=False)
        self.client.force_login(user)
        url = reverse("onboarding")
        self.assertContains(self.client.get(url), 'name="termeni"')
        data_ok = (date.today() + timedelta(days=100)).isoformat()
        r = self.client.post(url, _date(data_nunti=data_ok))
        self.assertEqual(r.status_code, 200)  # fără termeni → refuzat
        self.assertFalse(Invitatie.objects.filter(owner=user).exists())
        self.client.post(url, _date(data_nunti=data_ok, termeni="on"))
        self.assertIsNotNone(Profile.objects.get(user=user).termeni_acceptati_la)
        self.assertTrue(Invitatie.objects.filter(owner=user).exists())


class CineNuTreceTest(TestCase):
    def test_colaboratorul_nu_face_onboarding(self):
        owner = creeaza_user("ana")
        inv = creeaza_invitatie(owner, cu_poze=False)
        nas = _cont_nou(email="nas@exemplu.ro")
        EventCollaborator.objects.create(invitation=inv, user=nas, email=nas.email, accepted=True,
                                         role=EventCollaborator.ROLE_NAS)
        self.client.force_login(nas)
        self.assertRedirects(self.client.get(reverse("onboarding")), reverse("dashboard"),
                             fetch_redirect_response=False)
        self.assertTrue(Profile.objects.get(user=nas).onboarding_done)
        self.assertFalse(Invitatie.objects.filter(owner=nas).exists())

    def test_contul_vechi_cu_invitatie_nu_face_onboarding(self):
        user = _cont_nou(email="vechi@exemplu.ro")
        Invitatie.objects.create(owner=user, prenume_mireasa="X", prenume_mire="Y")
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse("onboarding")).status_code, 302)
        self.assertEqual(Invitatie.objects.filter(owner=user).count(), 1)


class RedirectTest(TestCase):
    """B46: un cont fără onboarding și fără invitație ajunge la onboarding, nu la pagini goale / 404."""

    def test_inregistrarea_duce_la_onboarding(self):
        r = self.client.post(reverse("register"), {"email": "nou@exemplu.ro", "password1": PAROLA_TEST,
                                                   "termeni": "on"})
        self.assertRedirects(r, reverse("onboarding"), fetch_redirect_response=False)

    def test_next_sigur_are_prioritate_la_inregistrare(self):
        url = reverse("register") + "?next=/colaboratori/accepta/abc/"
        r = self.client.post(url, {"email": "nas@exemplu.ro", "password1": PAROLA_TEST, "termeni": "on"})
        self.assertRedirects(r, "/colaboratori/accepta/abc/", fetch_redirect_response=False)

    def test_paginile_de_organizare_trimit_la_onboarding(self):
        self.client.force_login(_cont_nou())
        for ruta in ("dashboard", "budget_summary", "checklist", "organizare_mese", "raspunsurile_mele",
                     "galerie_foto", "colaboratori", "creare_invitatie"):
            with self.subTest(ruta=ruta):
                self.assertRedirects(self.client.get(reverse(ruta)), reverse("onboarding"),
                                     fetch_redirect_response=False)

    def test_paginile_contului_si_cele_publice_raman_accesibile(self):
        self.client.force_login(_cont_nou())
        for ruta in ("cont_setari", "cont_sterge", "cont_export_date", "plati", "home", "preturi", "onboarding"):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.client.get(reverse(ruta)).status_code, 200)

    def test_acceptarea_colaborarii_nu_e_blocata(self):
        self.client.force_login(_cont_nou())
        r = self.client.get(reverse("colaborator_accepta", kwargs={"token": "inexistent"}))
        self.assertNotEqual(r.get("Location"), reverse("onboarding"))

    def test_dupa_onboarding_dashboard_se_deschide(self):
        self.client.force_login(_cont_nou())
        self.client.post(reverse("onboarding"), _date(data_nunti=(date.today() + timedelta(days=90)).isoformat()))
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)

    def test_cont_cu_invitatie_nu_e_redirectionat(self):
        user = creeaza_user("ana")
        creeaza_invitatie(user, cu_poze=False)
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)
