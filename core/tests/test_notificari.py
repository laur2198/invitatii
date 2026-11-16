"""Notificări in-app: marcarea ca citită (doar a propriilor notificări — B52), deduplicarea (B85)."""
from django.test import TestCase
from django.urls import reverse

from core.models import Notificare, Raspunsuri
from core.notificari import notifica_rsvp_nou

from .helpers import creeaza_invitatie, creeaza_user


class NotificareCititaTest(TestCase):
    def setUp(self):
        self.ana = creeaza_user("ana")
        self.notificare = Notificare.objects.create(user=self.ana, titlu="RSVP nou")

    def test_proprietarul_o_marcheaza_citita(self):
        self.client.force_login(self.ana)
        response = self.client.post(reverse("notificare_citita", args=[self.notificare.pk]))
        self.assertEqual(response.json(), {"ok": True})
        self.notificare.refresh_from_db()
        self.assertTrue(self.notificare.citita)

    def test_altul_primeste_404_si_nu_schimba_nimic(self):
        self.client.force_login(creeaza_user("mihai"))
        response = self.client.post(reverse("notificare_citita", args=[self.notificare.pk]))
        self.assertEqual(response.status_code, 404)
        self.notificare.refresh_from_db()
        self.assertFalse(self.notificare.citita)


class DeduplicareTest(TestCase):
    def setUp(self):
        self.inv = creeaza_invitatie(creeaza_user("ana"), cu_poze=False)

    def _raspuns(self, prenume):
        return Raspunsuri.objects.create(invitatie=self.inv, confirmare=True, raspuns="da", nume="Pop",
                                         prenume=prenume, numar_persoane=1)

    def test_doua_rsvp_uri_diferite_in_5_minute_apar_amandoua(self):
        """B85: deduplicarea după tip + invitație pierdea al doilea RSVP."""
        notifica_rsvp_nou(self.inv, self._raspuns("Ion"))
        notifica_rsvp_nou(self.inv, self._raspuns("Maria"))
        self.assertEqual(Notificare.objects.filter(invitation=self.inv, tip="rsvp_nou").count(), 2)

    def test_aceeasi_notificare_dublata_e_ignorata(self):
        raspuns = self._raspuns("Ion")
        notifica_rsvp_nou(self.inv, raspuns)
        notifica_rsvp_nou(self.inv, raspuns)
        self.assertEqual(Notificare.objects.filter(invitation=self.inv, tip="rsvp_nou").count(), 1)
