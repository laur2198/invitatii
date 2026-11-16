"""
Ștergerea contului (B11): anonimizare, plățile rămân, invitațiile și fișierele dispar,
sesiunile se închid, conturile sociale și colaborările sunt scoase, email de confirmare.
"""
import shutil
import tempfile
from decimal import Decimal

from allauth.account.models import EmailAddress
from allauth.socialaccount.models import SocialAccount
from django.contrib.auth import SESSION_KEY
from django.contrib.auth.models import User
from django.contrib.sessions.models import Session
from django.core import mail
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from core.models import (
    ActivityLog,
    EventCollaborator,
    GalleryMedia,
    Invitatie,
    Plan,
    Purchase,
    Raspunsuri,
)

from .helpers import PAROLA_TEST, creeaza_invitatie, creeaza_user

MEDIA_TEMP = tempfile.mkdtemp(prefix="fioriuniti-test-media-")


@override_settings(MEDIA_ROOT=MEDIA_TEMP)
class StergereContTest(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.addClassCleanup(shutil.rmtree, MEDIA_TEMP, ignore_errors=True)

    def setUp(self):
        self.user = creeaza_user("ana")
        self.inv = creeaza_invitatie(self.user, slug="ana-mihai", cu_poze=False)
        self.client.force_login(self.user)

    def _sterge(self, confirmare=None):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(reverse("cont_sterge"), {
                "confirm_delete": confirmare or self.user.email,  # B78: confirmare cu emailul
            })

    def test_plata_ramane_cu_datele_clientului(self):
        plan = Plan.objects.create(name="Complet", slug="complet", price=Decimal("299"))
        plata = Purchase.objects.create(
            user=self.user, plan=plan, invitation=self.inv, amount=Decimal("299"),
            status=Purchase.STATUS_PAID,
        )
        self._sterge()
        plata.refresh_from_db()
        self.assertIsNone(plata.user)
        self.assertIsNone(plata.invitation)
        self.assertEqual((plata.client_nume, plata.client_email), ("Ana Popescu", "ana@exemplu.ro"))
        self.assertEqual((plata.status, plata.amount), (Purchase.STATUS_PAID, Decimal("299")))

    def test_userul_e_anonimizat_si_nu_se_mai_poate_loga(self):
        self._sterge()
        user = User.objects.get(pk=self.user.pk)
        self.assertTrue(user.username.startswith("sters-"))
        self.assertEqual((user.email, user.first_name, user.last_name), ("", "", ""))
        self.assertFalse(user.is_active)
        self.assertFalse(user.has_usable_password())
        self.assertFalse(Client().login(username="ana", password=PAROLA_TEST))
        self.assertFalse(Client().login(email="ana@exemplu.ro", password=PAROLA_TEST))

    def test_invitatiile_proprii_si_fisierele_sunt_sterse(self):
        cale_poza = default_storage.save("cover/test.jpg", ContentFile(b"jpg"))
        Invitatie.objects.filter(pk=self.inv.pk).update(imagine_coperta=cale_poza)
        media = GalleryMedia.objects.create(
            invitation=self.inv, owner=self.user,
            file=default_storage.save("gallery/poza.jpg", ContentFile(b"jpg")),
        )
        Raspunsuri.objects.create(invitatie=self.inv, confirmare=True, nume="Pop",
                                  prenume="Ion", numar_persoane=1)
        stearsa_soft = creeaza_invitatie(self.user, slug="veche", cu_poze=False)
        stearsa_soft.soft_delete()

        self._sterge()
        self.assertFalse(Invitatie.all_objects.filter(owner_id=self.user.pk).exists())
        self.assertFalse(Raspunsuri.objects.exists())
        self.assertFalse(default_storage.exists(cale_poza))
        self.assertFalse(default_storage.exists(media.file.name))

    def test_sesiunile_sunt_inchise(self):
        alt_dispozitiv = Client()
        alt_dispozitiv.force_login(self.user)
        self._sterge()
        for sesiune in Session.objects.all():
            self.assertNotEqual(sesiune.get_decoded().get(SESSION_KEY), str(self.user.pk))
        raspuns = alt_dispozitiv.get(reverse("dashboard"))
        self.assertEqual(raspuns.status_code, 302)  # trimis la login

    def test_conturile_sociale_si_adresele_de_email_sunt_sterse(self):
        SocialAccount.objects.create(user=self.user, provider="google", uid="123")
        EmailAddress.objects.create(user=self.user, email="ana@exemplu.ro", verified=True)
        self._sterge()
        self.assertFalse(SocialAccount.objects.filter(user=self.user).exists())
        self.assertFalse(EmailAddress.objects.filter(user=self.user).exists())

    def test_scos_din_colaborarile_la_invitatiile_altora(self):
        alt_cuplu = creeaza_user("maria")
        inv_alta = creeaza_invitatie(alt_cuplu, slug="maria-ion", cu_poze=False)
        EventCollaborator.objects.create(invitation=inv_alta, user=self.user,
                                         email=self.user.email, accepted=True)
        poza = GalleryMedia.objects.create(invitation=inv_alta, owner=self.user,
                                           file="gallery/x.jpg", uploader_name="Ana Popescu",
                                           uploader_email="ana@exemplu.ro")
        ActivityLog.objects.create(invitation=inv_alta, user=self.user, user_name="Ana Popescu")

        self._sterge()
        self.assertFalse(EventCollaborator.objects.filter(invitation=inv_alta).exists())
        self.assertTrue(Invitatie.objects.filter(pk=inv_alta.pk).exists())
        poza.refresh_from_db()  # galeria altui cuplu rămâne, fără datele userului
        self.assertEqual((poza.uploader_name, poza.uploader_email), ("", ""))
        jurnal = ActivityLog.objects.get(invitation=inv_alta)
        self.assertEqual((jurnal.user_id, jurnal.user_name), (None, "Cont șters"))

    def test_emailul_de_confirmare_e_trimis(self):
        self._sterge()
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["ana@exemplu.ro"])
        self.assertIn("evidența plăților", mail.outbox[0].body)

    def test_confirmare_gresita_nu_sterge_nimic(self):
        self._sterge(confirmare="altcineva")
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, "ana")
        self.assertTrue(Invitatie.objects.filter(pk=self.inv.pk).exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_pagina_de_confirmare_se_deschide(self):
        response = self.client.get(reverse("cont_sterge"))
        self.assertContains(response, "evidența plăților")
