"""S8: galeria se păstrează 12 luni de la nuntă — remindere (11 luni, 14 zile, 2 zile; fără dubluri), marcare la
termen (ascunsă, upload închis), ștergere din stocare și DB după 7 zile de grație, limită pe rulare + Sentry,
fără dată exactă → nimic. Nunta din teste: 13.06.2026 → termen 13.06.2027."""
import shutil
import tempfile
from datetime import date, datetime
from unittest import mock

from django.core import mail
from django.core.files.base import ContentFile
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from core.models import GalleryMedia, PastrareGalerie
from core.services import pastrare_galerie as pg
from core.services.galerie_upload import MESAJ_EXPIRATA, eroare_cerere

from .helpers import creeaza_invitatie, creeaza_user

MEDIA_TEMP = tempfile.mkdtemp(prefix="fioriuniti-test-pastrare-")
NUNTA = date(2026, 6, 13)


def la(zi, ora=6):
    return timezone.make_aware(datetime(zi.year, zi.month, zi.day, ora, 0))


@override_settings(MEDIA_ROOT=MEDIA_TEMP)
class Baza(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.addClassCleanup(shutil.rmtree, MEDIA_TEMP, ignore_errors=True)

    def setUp(self):
        self.owner = creeaza_user("ana")
        self.inv = self.invitatie("ana-si-mihai")

    def invitatie(self, slug, data=NUNTA, fisiere=2):
        inv = creeaza_invitatie(self.owner, slug=slug, cu_poze=False)
        inv.data_nunti = data
        inv.save(update_fields=["data_nunti"])
        for i in range(fisiere):
            m = GalleryMedia(invitation=inv, owner=self.owner, size=1024 * 1024)
            m.file.save(f"p{i}.jpg", ContentFile(b"jpeg"), save=False)
            m.fisier_web.save(f"p{i}-web.jpg", ContentFile(b"web"), save=False)
            m.save()
        return inv

    def ruleaza(self, zi, ora=6, **kw):
        with self.captureOnCommitCallbacks(execute=True):
            return pg.ruleaza(acum=la(zi, ora), **kw)

    def fisiere(self, inv):
        return [f.name for m in GalleryMedia.toate.filter(invitation=inv) for f in (m.file, m.fisier_web)]

    def exista(self, nume):
        return GalleryMedia.file.field.storage.exists(nume)


class CalendarTest(Baza):
    def test_plus_luni(self):
        self.assertEqual(pg.plus_luni(date(2024, 2, 29), 12), date(2025, 2, 28))
        self.assertEqual(pg.plus_luni(date(2026, 1, 31), 1), date(2026, 2, 28))
        self.assertEqual(pg.plus_luni(date(2027, 5, 13), -11), date(2026, 6, 13))

    def test_calendarul_complet(self):
        nume = self.fisiere(self.inv)
        self.assertEqual(self.ruleaza(date(2027, 5, 12))["remindere"], 0)
        self.ruleaza(date(2027, 5, 13))  # 11 luni
        self.ruleaza(date(2027, 5, 13), ora=18)  # a doua rulare în aceeași zi: fără dublură
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("încă o lună", mail.outbox[0].subject)
        corp = mail.outbox[0].alternatives[0][0]
        self.assertIn(f"/galerie/{self.inv.pk}/download-zip/", corp)
        self.assertIn("13 iunie 2027", corp)
        self.ruleaza(date(2027, 5, 30))  # cu 14 zile înainte
        self.ruleaza(date(2027, 6, 11))  # cu 2 zile înainte
        self.ruleaza(date(2027, 6, 12))
        self.assertEqual([m.subject for m in mail.outbox][1:], [pg_subiect("14_zile"), pg_subiect("2_zile")])

        self.assertEqual(self.ruleaza(date(2027, 6, 13))["marcate"], 1)  # termen: marcată, ascunsă
        self.assertFalse(GalleryMedia.objects.filter(invitation=self.inv).exists())
        self.assertTrue(all(self.exista(n) for n in nume))
        self.assertEqual(eroare_cerere([mock.Mock(size=1)], self.inv, True), MESAJ_EXPIRATA)

        self.assertEqual(self.ruleaza(date(2027, 6, 20), ora=5)["sterse"], 0)  # grația: 7 zile întregi
        self.assertEqual(self.ruleaza(date(2027, 6, 20))["sterse"], 1)
        self.assertFalse(GalleryMedia.toate.filter(invitation=self.inv).exists())
        self.assertFalse(any(self.exista(n) for n in nume))
        p = PastrareGalerie.objects.get(invitatie=self.inv)
        self.assertEqual((p.fisiere_sterse, p.octeti_stersi), (2, 2 * 1024 * 1024))
        self.assertEqual(len(mail.outbox), 3)

    def test_fara_data_exacta_nu_se_atinge_nimic(self):
        self.inv.data_nunti = None
        self.inv.save(update_fields=["data_nunti"])
        for zi in (date(2027, 5, 13), date(2027, 6, 13), date(2030, 1, 1)):
            self.assertEqual(self.ruleaza(zi), {"remindere": 0, "marcate": 0, "sterse": 0})
        self.assertFalse(PastrareGalerie.objects.exists())
        self.assertEqual(GalleryMedia.objects.filter(invitation=self.inv).count(), 2)
        self.assertEqual(mail.outbox, [])

    def test_galerie_goala_nu_primeste_remindere(self):
        gol = self.invitatie("fara-poze", fisiere=0)
        self.ruleaza(date(2027, 5, 13))
        self.assertFalse(PastrareGalerie.objects.filter(invitatie=gol).exists())

    def test_jobul_restant_trimite_doar_ultimul_reminder_si_amana_marcarea(self):
        self.ruleaza(date(2027, 6, 12))  # toate trei restante
        self.assertEqual([m.subject for m in mail.outbox], [pg_subiect("2_zile")])
        p = PastrareGalerie.objects.get(invitatie=self.inv)
        self.assertTrue(p.reminder_11_luni_la and p.reminder_14_zile_la and p.reminder_2_zile_la)
        self.assertEqual(self.ruleaza(date(2027, 6, 13))["marcate"], 0)  # ultimul reminder abia de o zi
        self.assertEqual(self.ruleaza(date(2027, 6, 14))["marcate"], 1)
        self.assertEqual(len(mail.outbox), 1)


class SigurantaTest(Baza):
    def _pana_la_marcare(self, *invitatii):
        for zi in (date(2027, 5, 13), date(2027, 5, 30), date(2027, 6, 11)):
            self.ruleaza(zi)

    def test_peste_limita_nu_marcheaza_nimic_si_alerteaza_sentry(self):
        self.invitatie("a-doua")
        self.invitatie("a-treia")
        self._pana_la_marcare()
        with mock.patch.object(pg.sentry_sdk, "capture_message") as sentry, \
                self.assertLogs("core.services.pastrare_galerie", "INFO") as log:
            self.assertEqual(self.ruleaza(date(2027, 6, 13), limita=2)["marcate"], 0)
        sentry.assert_called_once()
        self.assertIn("3 invitații de marcare > limita de 2", sentry.call_args.args[0])
        self.assertEqual(sum("invitația" in linie and "MB" in linie for linie in log.output), 3)  # lista, în log
        self.assertFalse(PastrareGalerie.objects.filter(marcata_la__isnull=False).exists())
        self.assertEqual(self.ruleaza(date(2027, 6, 13), limita=3)["marcate"], 3)

    def test_peste_limita_nu_sterge_nimic(self):
        self.invitatie("a-doua")
        self._pana_la_marcare()
        self.ruleaza(date(2027, 6, 13))
        with mock.patch.object(pg.sentry_sdk, "capture_message") as sentry:
            self.assertEqual(self.ruleaza(date(2027, 6, 20), limita=1)["sterse"], 0)
        sentry.assert_called_once()
        self.assertEqual(GalleryMedia.toate.count(), 4)

    def test_dry_run_nu_schimba_nimic(self):
        self._pana_la_marcare()
        trimise = len(mail.outbox)
        self.assertEqual(self.ruleaza(date(2027, 6, 13), dry_run=True)["marcate"], 1)
        self.assertFalse(PastrareGalerie.objects.filter(marcata_la__isnull=False).exists())
        self.assertEqual(len(mail.outbox), trimise)

    def test_eroare_de_stocare_pastreaza_randurile_si_nu_opreste_restul(self):
        alta = self.invitatie("a-doua")
        self._pana_la_marcare()
        self.ruleaza(date(2027, 6, 13))
        from django.core.files.storage import FileSystemStorage
        original = FileSystemStorage.delete

        def sterge(stocare, nume):
            if f"/{self.inv.pk}/" in nume:
                raise OSError("R2 indisponibil")
            return original(stocare, nume)
        with mock.patch("django.core.files.storage.FileSystemStorage.delete", sterge):
            self.assertEqual(self.ruleaza(date(2027, 6, 20))["sterse"], 1)
        self.assertTrue(GalleryMedia.toate.filter(invitation=self.inv).exists())
        self.assertIsNone(PastrareGalerie.objects.get(invitatie=self.inv).stearsa_la)
        self.assertFalse(GalleryMedia.toate.filter(invitation=alta).exists())
        self.assertEqual(self.ruleaza(date(2027, 6, 21))["sterse"], 1)  # a doua zi se reia

    def test_restaurare_in_perioada_de_gratie(self):
        self._pana_la_marcare()
        self.ruleaza(date(2027, 6, 13))
        self.assertTrue(pg.restaureaza(self.inv))
        self.assertEqual(GalleryMedia.objects.filter(invitation=self.inv).count(), 2)
        self.assertFalse(PastrareGalerie.objects.exists())  # reminderele o iau de la capăt
        self.assertFalse(pg.restaureaza(self.inv))

    def test_invitatia_stearsa_trece_prin_aceiasi_pasi_fara_emailuri(self):
        self.inv.soft_delete()
        self._pana_la_marcare()
        self.ruleaza(date(2027, 6, 13))
        self.ruleaza(date(2027, 6, 20))
        self.assertEqual(mail.outbox, [])
        self.assertFalse(GalleryMedia.toate.filter(invitation_id=self.inv.pk).exists())

    def test_comanda_si_beat(self):
        call_command("pastrare_galerie", "--dry-run", stdout=mock.Mock())
        with self.assertRaisesMessage(CommandError, "nu e marcată"):
            call_command("pastrare_galerie", "--restaureaza", str(self.inv.pk), stdout=mock.Mock())
        from django.conf import settings
        self.assertIn("core.tasks.pastrare_galerie", {v["task"] for v in settings.CELERY_BEAT_SCHEDULE.values()})


def pg_subiect(tip):
    from core.emails import SUBIECTE_PASTRARE
    return SUBIECTE_PASTRARE[tip]
