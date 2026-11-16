"""S7: emailul de după nuntă — la 1–2 zile, o singură dată, doar invitații publicate, oferta potrivită pachetului."""
from datetime import timedelta

from django.core import mail
from django.test import TestCase, override_settings
from django.utils import timezone

from core import tasks
from core.models import Invitatie, Notificare
from core.services.rapoarte import trimite_rapoarte

from .helpers import creeaza_invitatie, creeaza_user, plan_test

SITE = "https://fioriuniti.ro"


@override_settings(SITE_URL=SITE)
class RaportDupaNuntaTest(TestCase):
    def setUp(self):
        for slug in ("esential", "complet", "premium", "galerie"):
            plan_test(slug)
        self.owner = creeaza_user("ana")

    def _inv(self, pachet="esential", zile_in_urma=1, slug="nunta", **extra):
        inv = creeaza_invitatie(self.owner, slug=slug, cu_poze=False, pachet=pachet, **extra)
        Invitatie.objects.filter(pk=inv.pk).update(data_nunti=timezone.localdate() - timedelta(days=zile_in_urma))
        return inv

    def _ruleaza(self):
        with self.captureOnCommitCallbacks(execute=True):
            return tasks.rapoarte_post_eveniment.delay().get()

    def test_fereastra_de_1_2_zile(self):
        for zile in (0, 1, 2, 3):
            self._inv(zile_in_urma=zile, slug=f"z{zile}")
        self.assertEqual(self._ruleaza(), {"trimise": 2, "sarite": 0})
        trimise = Invitatie.objects.filter(raport_trimis_la__isnull=False).values_list("link_personalizat", flat=True)
        self.assertEqual(set(trimise), {"z1", "z2"})

    def test_o_singura_data_chiar_daca_ruleaza_de_doua_ori(self):
        self._inv(zile_in_urma=1)
        self._ruleaza()
        self.assertEqual(self._ruleaza(), {"trimise": 0, "sarite": 0})
        # a doua zi (nunta acum 2 zile) tot nu se retrimite
        Invitatie.objects.update(data_nunti=timezone.localdate() - timedelta(days=2))
        self._ruleaza()
        self.assertEqual(len([m for m in mail.outbox if "Raport" in m.subject]), 1)
        self.assertEqual(Notificare.objects.filter(tip="raport").count(), 1)

    def test_nepublicata_sau_fara_data_exacta_nu_primeste(self):
        self._inv(publicata=False, slug="draft")
        inv = self._inv(slug="estimata")
        Invitatie.objects.filter(pk=inv.pk).update(data_nunti=None, data_estimata=timezone.localdate() - timedelta(1))
        self.assertEqual(self._ruleaza(), {"trimise": 0, "sarite": 0})
        self.assertEqual(len(mail.outbox), 0)

    def test_oferta_de_galerie_dupa_pachet(self):
        cazuri = {"esential": "Adaugă galeria — 199 lei", "complet": "Upgrade la Premium — 150 lei, include galeria",
                  "premium": None}
        for i, (pachet, text) in enumerate(cazuri.items()):
            inv = self._inv(pachet=pachet, slug=f"p{i}")
            mail.outbox.clear()
            Invitatie.objects.exclude(pk=inv.pk).update(raport_trimis_la=timezone.now())
            self._ruleaza()
            with self.subTest(pachet=pachet):
                corp = mail.outbox[0].alternatives[0][0]
                if text:
                    self.assertIn(text, corp)
                    self.assertIn(f'{SITE}/preturi/?inv={inv.pk}', corp)
                else:
                    self.assertNotIn("Adaugă galeria", corp)
                    self.assertIn(f"{SITE}/galerie/?inv={inv.pk}", corp)
                self.assertIn(f"{SITE}/raport/?inv={inv.pk}", corp)  # linkuri absolute
                self.assertNotIn('href="/', corp)

    def test_comanda_manuala_cu_o_zi_anume(self):
        self._inv(zile_in_urma=5)
        self.assertEqual(trimite_rapoarte(days_ago=5, dry_run=True)["trimise"], 1)
        self.assertFalse(Invitatie.objects.filter(raport_trimis_la__isnull=False).exists())  # dry run


class OfertaLaPublicareTest(TestCase):
    def test_mesajul_de_publicare_ofera_galeria(self):
        from django.urls import reverse

        from .test_verificare_email import _verifica
        for slug in ("esential", "complet", "premium", "galerie"):
            plan_test(slug)
        owner = creeaza_user("ana")
        _verifica(owner)
        self.client.force_login(owner)
        for pachet, text in (("complet", "Upgrade la Premium — 150 lei"), ("premium", None)):
            self.client = self.client_class()  # fără mesajele rămase din iterația anterioară
            self.client.force_login(owner)
            inv = creeaza_invitatie(owner, slug=pachet, cu_poze=False, publicata=False, pachet=pachet)
            r = self.client.post(reverse("invitatie_publicare", kwargs={"pk": inv.pk}))
            mesaje = " ".join(str(m) for m in r.wsgi_request._messages)
            with self.subTest(pachet=pachet):
                if text:
                    self.assertIn(text, mesaje)
                else:
                    self.assertNotIn("Galeria foto/video", mesaje)
