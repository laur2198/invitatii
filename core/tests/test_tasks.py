"""Task-urile Celery: emailurile în fundal (cu reîncercare la erori SMTP), programările de pe beat."""
from decimal import Decimal
from io import StringIO
from smtplib import SMTPException, SMTPServerDisconnected
from unittest import mock

from celery.exceptions import Retry
from django.conf import settings
from django.contrib.sessions.models import Session
from django.core import mail
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from core import tasks
from core.models import EventCollaborator, Notificare, Plan, Purchase, Raspunsuri
from proiect.celery import app

from .helpers import creeaza_invitatie, creeaza_user


class EmailuriInFundalTest(TestCase):
    def setUp(self):
        self.owner = creeaza_user("ana")
        self.inv = creeaza_invitatie(self.owner, cu_poze=False)

    def test_fiecare_task_trimite_emailul(self):
        raspuns = Raspunsuri.objects.create(invitatie=self.inv, prenume="Ion", nume="Pop", raspuns="da",
                                            confirmare=True, numar_persoane=1)
        plan = Plan.objects.create(name="Complet", slug="complet-t", price=Decimal("299"))
        purchase = Purchase.objects.create(user=self.owner, plan=plan, amount=plan.price, status="paid")
        collab = EventCollaborator.objects.create(invitation=self.inv, email="nasa@exemplu.ro", invited_by=self.owner)
        self.assertTrue(tasks.email_bun_venit.delay(self.owner.pk).get())
        self.assertTrue(tasks.email_rsvp_nou.delay(raspuns.pk).get())
        self.assertTrue(tasks.email_bon_plata.delay(purchase.pk).get())
        self.assertTrue(tasks.email_colaborator.delay(collab.pk, "https://x/accepta/", "Ana").get())
        self.assertTrue(tasks.email_cont_sters.delay("fost@exemplu.ro").get())
        self.assertEqual([m.to[0] for m in mail.outbox],
                         [self.owner.email, self.owner.email, self.owner.email, "nasa@exemplu.ro", "fost@exemplu.ro"])

    def test_obiect_sters_intre_timp_nu_da_eroare(self):
        self.assertFalse(tasks.email_bun_venit.delay(999999).get())
        self.assertFalse(tasks.email_rsvp_nou.delay(999999).get())
        self.assertFalse(tasks.email_bon_plata.delay(999999).get())

    def test_eroare_smtp_e_reincercata(self):
        """O eroare SMTP nu pierde emailul: task-ul cere reîncercare (pe worker: backoff 60s, 120s, … max 5)."""
        for task in (tasks.email_bun_venit, tasks.email_rsvp_nou, tasks.email_bon_plata, tasks.email_colaborator,
                     tasks.email_cont_sters):
            with self.subTest(task=task.name):
                self.assertIn(SMTPException, task.autoretry_for)
                self.assertEqual(task.max_retries, 5)
        eroare = SMTPServerDisconnected("conexiune închisă")
        with mock.patch("core.emails.send_mail", side_effect=eroare), self.assertLogs("core", "ERROR"), \
                self.assertRaises(Retry):
            tasks.email_bun_venit.apply(args=[self.owner.pk]).get()

    def test_eroare_de_sablon_nu_e_reincercata(self):
        with mock.patch("core.emails.render_to_string", side_effect=ValueError), self.assertLogs("core", "ERROR"):
            self.assertFalse(tasks.email_bun_venit.apply(args=[self.owner.pk]).get())

    def test_programat_dupa_commit(self):
        with self.captureOnCommitCallbacks(execute=False) as programate:
            tasks.programeaza(tasks.email_bun_venit, self.owner.pk)
        self.assertEqual(len(programate), 1)
        self.assertEqual(mail.outbox, [])  # nimic înainte de commit


class BeatTest(TestCase):
    def test_programarile_au_task_uri_existente(self):
        inregistrate = set(app.tasks)
        for nume, intrare in settings.CELERY_BEAT_SCHEDULE.items():
            with self.subTest(programare=nume):
                self.assertIn(intrare["task"], inregistrate)

    def test_raport_post_eveniment(self):
        owner = creeaza_user("ana")
        inv = creeaza_invitatie(owner, cu_poze=False)
        type(inv).objects.filter(pk=inv.pk).update(data_nunti=timezone.localdate() - timezone.timedelta(days=1))
        rezultat = tasks.rapoarte_post_eveniment.delay().get()
        self.assertEqual(rezultat, {"trimise": 1, "sarite": 0})
        self.assertTrue(Notificare.objects.filter(user=owner).exists())
        iesire = StringIO()
        call_command("send_raport_emails", "--dry-run", stdout=iesire)  # comanda manuală rămâne
        self.assertIn("DRY RUN", iesire.getvalue())

    def test_curata_sesiunile_expirate(self):
        Session.objects.create(session_key="expirata", session_data="", expire_date=timezone.now()
                               - timezone.timedelta(days=1))
        tasks.curata_sesiuni.delay().get()
        self.assertFalse(Session.objects.filter(session_key="expirata").exists())


class RapoarteCazuriTest(TestCase):
    def _invitatie_de_ieri(self, owner):
        inv = creeaza_invitatie(owner or creeaza_user("tmp"), slug=f"ieri-{owner.pk if owner else 0}", cu_poze=False)
        type(inv).objects.filter(pk=inv.pk).update(data_nunti=timezone.localdate() - timezone.timedelta(days=1),
                                                   **({} if owner else {"owner": None}))
        return inv

    def test_fara_proprietar_si_notificare_esuata_nu_opresc_restul(self):
        from core.services.rapoarte import trimite_rapoarte
        self._invitatie_de_ieri(None)
        self._invitatie_de_ieri(creeaza_user("ana"))
        with mock.patch("core.notificari.notifica_raport_eveniment", side_effect=RuntimeError), \
                self.assertLogs("core.services.rapoarte", "ERROR"):
            self.assertEqual(trimite_rapoarte(), {"trimise": 0, "sarite": 2})
