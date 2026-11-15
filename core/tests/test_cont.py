"""Cont: exportul GDPR al datelor."""
import json

from django.test import TestCase, override_settings
from django.urls import reverse

from core.models import ActivityLog

from .helpers import STATIC_SIMPLU, creeaza_invitatie, creeaza_user


@override_settings(STORAGES=STATIC_SIMPLU)
class ExportDateTest(TestCase):
    def setUp(self):
        self.user = creeaza_user("ana")
        self.inv = creeaza_invitatie(self.user, cu_poze=False)
        ActivityLog.objects.create(
            invitation=self.inv, user=self.user, action=ActivityLog.ACTION_GENERAL,
            detail="A editat invitația",
        )
        self.client.force_login(self.user)

    def test_export_contine_datele_userului(self):
        response = self.client.get(reverse("cont_export_date"), secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response["Content-Disposition"])
        date = json.loads(response.content)
        self.assertEqual(date["utilizator"]["username"], "ana")
        self.assertEqual([i["id"] for i in date["invitatii"]], [str(self.inv.id)])
        self.assertEqual(date["activitate"][0]["detail"], "A editat invitația")

    def test_export_cere_login(self):
        self.client.logout()
        response = self.client.get(reverse("cont_export_date"), secure=True)
        self.assertEqual(response.status_code, 302)
