"""
RSVP public, cap-coadă: invitatul confirmă pe pagina invitației → răspunsul apare la
organizator (listă, contoare, notificare). Plus RSVP închis (termen depășit,
rsvp_activ=False) și date invalide — pe ambele căi de intrare: pagina invitației
(/inv/<slug>/, folosită de formular) și /inv/<slug>/confirmare/.
"""
from datetime import date, timedelta

from django.contrib.auth.hashers import make_password
from django.contrib.messages import get_messages
from django.test import TestCase
from django.urls import reverse

from core.models import Invitatie, Notificare, Raspunsuri

from .helpers import creeaza_invitatie, creeaza_user


class RsvpPublicTest(TestCase):
    def setUp(self):
        self.organizator = creeaza_user("ana")
        self.inv = creeaza_invitatie(self.organizator, cu_poze=False)
        slug = {"slug_or_id": self.inv.link_personalizat}
        self.url_pagina = reverse("inv_publica", kwargs=slug)
        self.url_confirmare = reverse("rsvp_confirmare", kwargs=slug)

    def _raspunde(self, url, **date_):
        return self.client.post(url, {"raspuns": "da", "prenume": "Ion", "nume": "Pop",
                                      "numar_persoane": "2", **date_})

    def _lista_organizator(self):
        organizator = self.client_class()
        organizator.force_login(self.organizator)
        return organizator.get(f"{reverse('raspunsurile_mele')}?inv={self.inv.id}").context

    def test_confirmare_apare_la_organizator(self):
        response = self._raspunde(self.url_pagina, meniu="vegetarian", alergii="nuci",
                                  email="ion@exemplu.ro", mesaj="Abia așteptăm!")
        self.assertRedirects(response, self.url_pagina, fetch_redirect_response=False)
        self.assertIn("Multumim! Ti-am inregistrat raspunsul.",
                      [str(m) for m in get_messages(response.wsgi_request)])
        r = Raspunsuri.objects.get(invitatie=self.inv)
        self.assertEqual((r.prenume, r.nume, r.raspuns, r.confirmare, r.numar_persoane, r.meniu, r.alergii),
                         ("Ion", "Pop", "da", True, 2, "vegetarian", "nuci"))
        ctx = self._lista_organizator()
        self.assertEqual([x.pk for x in ctx["raspunsuri"]], [r.pk])
        self.assertEqual(ctx["confirmed_people"], 2)
        self.assertTrue(Notificare.objects.filter(user=self.organizator, tip=Notificare.TIP_RSVP).exists())

    def test_refuz_si_poate(self):
        self._raspunde(self.url_pagina, raspuns="nu", prenume="Maria")
        self._raspunde(self.url_pagina, raspuns="poate", prenume="Dan", numar_persoane="3")
        self.assertEqual(
            sorted(Raspunsuri.objects.values_list("prenume", "raspuns", "confirmare")),
            [("Dan", "poate", False), ("Maria", "nu", False)],
        )
        ctx = self._lista_organizator()
        self.assertEqual((ctx["confirmed_people"], ctx["declined_count"], ctx["poate_count"]), (0, 1, 1))

    def test_confirmarea_pe_ruta_dedicata(self):
        response = self._raspunde(self.url_confirmare, meniu="vegan")
        self.assertRedirects(response, f"{self.url_confirmare}?raspuns=da&nr=2&meniu=vegan",
                             fetch_redirect_response=False)
        multumire = self.client.get(response["Location"])
        self.assertTemplateUsed(multumire, "rsvp_confirmare.html")
        self.assertEqual((multumire.context["numar_persoane"], multumire.context["meniu_display"]), (2, "Vegan"))
        self.assertEqual(Raspunsuri.objects.count(), 1)

    def test_date_invalide_nu_sunt_salvate(self):
        for date_ in ({"prenume": ""}, {"nume": ""}, {"raspuns": "", "confirmare": ""}):
            with self.subTest(date_=date_):
                response = self._raspunde(self.url_pagina, **date_)
                self.assertEqual(response.status_code, 200)
                self._raspunde(self.url_confirmare, **date_)
        self.assertFalse(Raspunsuri.objects.exists())

    def test_numar_de_persoane_invalid_devine_1(self):
        self._raspunde(self.url_pagina, numar_persoane="abc", prenume="A")
        self._raspunde(self.url_pagina, numar_persoane="-5", prenume="B")
        self.assertEqual(sorted(Raspunsuri.objects.values_list("prenume", "numar_persoane")),
                         [("A", 1), ("B", 1)])

    def _verifica_inchis(self):
        for url in (self.url_pagina, self.url_confirmare):
            with self.subTest(url=url):
                self._raspunde(url)
        self.assertFalse(Raspunsuri.objects.exists())
        self.assertEqual(self._lista_organizator()["confirmed_people"], 0)

    def test_rsvp_inchis_dupa_termen(self):
        Invitatie.objects.filter(pk=self.inv.pk).update(rsvp_deadline=date.today() - timedelta(days=1))
        self._verifica_inchis()

    def test_rsvp_dezactivat(self):
        Invitatie.objects.filter(pk=self.inv.pk).update(rsvp_activ=False)
        self._verifica_inchis()

    def test_parola_invitatiei_nu_poate_fi_ocolita(self):
        Invitatie.objects.filter(pk=self.inv.pk).update(access_password=make_password("secret"))
        self._verifica_inchis()
        self.client.post(self.url_pagina, {"_pw_check": "1", "access_password": "secret"})
        self._raspunde(self.url_confirmare)
        self.assertEqual(Raspunsuri.objects.count(), 1)  # după deblocare, merge
