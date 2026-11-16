"""Emailurile de lansare: linkuri absolute peste tot, domeniul corect (B69), fluxurile care le trimit."""
import re
from decimal import Decimal

from django.contrib.sites.models import Site
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from core import emails
from core.models import EventCollaborator, Plan, Purchase, Raspunsuri
from core.services.plati import confirma_plata
from core.services.site import sincronizeaza_site

from .helpers import PAROLA_TEST, creeaza_invitatie, creeaza_user

SITE = "https://fioriuniti.ro"
HREF = re.compile(r'href="([^"]*)"')


def _linkuri(mesaj) -> list:
    html = next(continut for continut, tip in mesaj.alternatives if tip == "text/html")
    return HREF.findall(html)


@override_settings(SITE_URL=SITE, SUPPORT_WHATSAPP_NUMBER="")
class LinkuriAbsoluteTest(TestCase):
    """Un link relativ într-un email nu duce nicăieri: toate trebuie să înceapă cu SITE_URL (sau wa.me)."""

    def setUp(self):
        self.owner = creeaza_user("ana")
        self.inv = creeaza_invitatie(self.owner, cu_poze=False)
        plan = Plan.objects.create(name="Complet", slug="complet-t", price=Decimal("299"))
        self.purchase = Purchase.objects.create(user=self.owner, plan=plan, amount=plan.price, status="paid")
        self.raspuns = Raspunsuri.objects.create(invitatie=self.inv, prenume="Ion", nume="Pop", raspuns="da",
                                                 confirmare=True, numar_persoane=2, email="ion@exemplu.ro")

    def test_toate_emailurile(self):
        collab = EventCollaborator.objects.create(invitation=self.inv, email="nasa@exemplu.ro",
                                                  invited_by=self.owner)
        trimise = {
            "bun venit": emails.send_welcome_email(self.owner),
            "rsvp": emails.send_rsvp_notification(self.inv, self.raspuns),
            "plata": emails.send_payment_receipt(self.purchase, self.owner),
            "raport": emails.send_raport_post_eveniment(self.inv, self.owner),
            "colaborator": emails.send_collaborator_invite(collab, f"{SITE}/colaboratori/accepta/x/", "Ana"),
            "stergere cont": emails.send_account_deletion_confirmation(self.owner),
            "ecard": emails.send_ecard_broadcast(self.inv, {}) == 1,
        }
        self.assertTrue(all(trimise.values()), trimise)
        for mesaj in mail.outbox:
            with self.subTest(subiect=mesaj.subject):
                linkuri = _linkuri(mesaj)
                self.assertTrue(linkuri)
                relative = [link for link in linkuri if not link.startswith((SITE + "/", SITE + '"', "https://wa.me/"))
                            and link != SITE]
                self.assertEqual(relative, [], "linkuri relative sau goale în email")

    def test_linkurile_duc_unde_trebuie(self):
        emails.send_rsvp_notification(self.inv, self.raspuns)
        emails.send_raport_post_eveniment(self.inv, self.owner)
        self.assertIn(f"{SITE}/raspunsuri/?inv={self.inv.id}", _linkuri(mail.outbox[0]))
        self.assertIn(f"{SITE}/raport/?inv={self.inv.id}", _linkuri(mail.outbox[1]))

    @override_settings(SUPPORT_WHATSAPP_NUMBER="+40 722 000 000")
    def test_whatsapp_doar_daca_exista_numar(self):
        emails.send_welcome_email(self.owner)
        self.assertIn("https://wa.me/40722000000", _linkuri(mail.outbox[0]))

    def test_fara_destinatar_nu_se_trimite_nimic(self):
        self.owner.email = ""
        self.assertFalse(emails.send_welcome_email(self.owner))
        self.assertEqual(mail.outbox, [])


@override_settings(SITE_URL=SITE)
class DomeniuTest(TestCase):
    def test_resetarea_parolei_duce_la_site_nu_la_example_com(self):
        """B69: linkul venea din Site (implicit example.com)."""
        creeaza_user("ana")
        self.client.post(reverse("password_reset"), {"email": "ana@exemplu.ro"})
        self.assertIn(f"{SITE}/parola/resetare/", mail.outbox[0].body)
        self.assertNotIn("example.com", mail.outbox[0].body)

    def test_site_sincronizat_din_site_url(self):
        sincronizeaza_site()
        site = Site.objects.get_current()
        self.assertEqual((site.domain, site.name), ("fioriuniti.ro", "Fiori Uniti"))


@override_settings(SITE_URL=SITE)
class FluxuriTest(TestCase):
    def setUp(self):
        self.owner = creeaza_user("ana")
        self.inv = creeaza_invitatie(self.owner, cu_poze=False)

    def test_inregistrarea_trimite_bun_venit(self):
        with self.captureOnCommitCallbacks(execute=True):
            self._inregistreaza()
        bun_venit = [m for m in mail.outbox if "Bun venit" in m.subject]  # + emailul de confirmare a adresei
        self.assertEqual([m.to for m in bun_venit], [["nou@exemplu.ro"]])

    def _inregistreaza(self):
        self.client.post(reverse("register"), {"username": "nou", "email": "nou@exemplu.ro", "prenume": "N",
                                               "nume": "N", "password1": PAROLA_TEST, "password2": PAROLA_TEST})

    def test_rsvp_public_anunta_organizatorul_pe_email(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse("inv_publica", kwargs={"slug_or_id": self.inv.link_personalizat}),
                             {"raspuns": "da", "prenume": "Ion", "nume": "Pop"})
        self.assertEqual([m.to for m in mail.outbox], [[self.owner.email]])

    def test_confirmarea_platii_trimite_emailul_o_singura_data(self):
        plan = Plan.objects.create(name="Complet", slug="complet-t", price=Decimal("299"))
        p = Purchase.objects.create(user=self.owner, plan=plan, amount=plan.price)
        with self.captureOnCommitCallbacks(execute=True):
            confirma_plata(p.pk, "pi_1")
        with self.captureOnCommitCallbacks(execute=True):
            confirma_plata(p.pk, "pi_1")  # webhook retrimis / pagina de succes: fără al doilea email
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(f"{SITE}/cont/plati/", _linkuri(mail.outbox[0]))

    def test_retrimite_bonul_trimite_emailul(self):
        plan = Plan.objects.create(name="Complet", slug="complet-t", price=Decimal("299"))
        p = Purchase.objects.create(user=self.owner, plan=plan, amount=plan.price, status="paid")
        self.client.force_login(self.owner)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse("plati_retrimite_bon", args=[p.id]))
        self.assertEqual(len(mail.outbox), 1)
