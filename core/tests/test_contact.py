"""Formularul de contact (contact_submit_api): validare, honeypot, salvare, email către admini."""
import json

from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from core.models import ContactRequest

VALID = {"name": "Maria", "email": "maria@exemplu.ro", "phone": "0722", "event": "nunta",
         "date": "2027-06-12", "guests": "120", "message": "Bună ziua!"}


@override_settings(ADMINS=[("Admin", "admin@fioriuniti.ro")])
class ContactTest(TestCase):
    url = reverse("contact_submit")

    def test_cerere_valida_salvata_si_trimisa_adminilor(self):
        response = self.client.post(self.url, VALID)
        self.assertEqual(response.status_code, 200)
        cerere = ContactRequest.objects.get()
        self.assertEqual(response.json(), {"ok": True, "id": str(cerere.id)})
        self.assertEqual((cerere.guests_estimate, str(cerere.event_date)), (120, "2027-06-12"))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Cerere contact - Maria", mail.outbox[0].subject)

    def test_trimitere_ca_json(self):
        response = self.client.post(self.url, json.dumps(VALID), content_type="application/json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(ContactRequest.objects.count(), 1)

    def test_honeypot_nu_salveaza_nimic(self):
        response = self.client.post(self.url, {**VALID, "website": "spam.ro"})
        self.assertEqual(response.json(), {"ok": True})
        self.assertFalse(ContactRequest.objects.exists())

    def test_campuri_obligatorii(self):
        response = self.client.post(self.url, {})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()["errors"]), {"name", "email", "event", "message"})

    def test_valori_invalide(self):
        response = self.client.post(self.url, {**VALID, "email": "nu-e-email", "event": "petrecere",
                                               "date": "12.06.2027", "guests": "-3"})
        self.assertEqual(response.json()["errors"], {
            "email": "Adresa de email nu pare validă.",
            "event": "Tipul de eveniment selectat nu este valid.",
            "date": "Data trebuie în format YYYY-MM-DD.",
            "guests": "Numărul estimativ de invitați trebuie să fie un număr pozitiv.",
        })
        self.assertFalse(ContactRequest.objects.exists())

    def test_json_invalid_sau_cu_valori_care_nu_sunt_text(self):
        response = self.client.post(self.url, "{nu e json", content_type="application/json")
        self.assertEqual(response.status_code, 400)
        # B57: un număr în JSON dădea 500 (AttributeError pe .strip()).
        response = self.client.post(self.url, json.dumps({**VALID, "guests": 50}), content_type="application/json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(ContactRequest.objects.get().guests_estimate, 50)

    def test_doar_post(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)


class DestinatariContactTest(TestCase):
    """B73: ADMINS gol → mail_admins nu trimitea nimănui cererile de contact."""

    @override_settings(ADMINS=[("Laurențiu", "admin@exemplu.ro")])
    def test_cererea_ajunge_la_admini(self):

        self.client.post(reverse("contact_submit"), {**VALID})
        self.assertEqual([m.to for m in mail.outbox], [["admin@exemplu.ro"]])

    @override_settings(ADMINS=[])
    def test_check_deploy_avertizeaza_fara_admini(self):
        from django.core.checks import run_checks
        self.assertIn("fioriuniti.W001", [e.id for e in run_checks(include_deployment_checks=True)])
