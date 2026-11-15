"""Notificări in-app: marcarea ca citită (doar a propriilor notificări — B52)."""
from django.test import TestCase
from django.urls import reverse

from core.models import Notificare

from .helpers import creeaza_user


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
