"""Acțiunile care scriu în jurnalul de activitate (moderare galerie, RSVP) funcționează (B51)."""
import json

from django.test import TestCase
from django.urls import reverse

from core.models import ActivityLog, GalleryMedia, Raspunsuri

from .helpers import creeaza_invitatie, creeaza_user


class JurnalActivitateTest(TestCase):
    def setUp(self):
        self.user = creeaza_user("ana")
        self.inv = creeaza_invitatie(self.user, cu_poze=False)
        self.client.force_login(self.user)
        self.raspuns = Raspunsuri.objects.create(invitatie=self.inv, confirmare=True, nume="Pop",
                                                 prenume="Ion", numar_persoane=1)

    def _modereaza(self, media, actiune):
        url = reverse("galerie_moderare", kwargs={"slug_or_id": self.inv.link_personalizat})
        return self.client.post(url, json.dumps({"media_id": media.id, "action": actiune}),
                                content_type="application/json")

    def test_aprobare_si_respingere_poza(self):
        aprobata = GalleryMedia.objects.create(invitation=self.inv, owner=self.user, file="g/a.jpg",
                                               approved=False)
        respinsa = GalleryMedia.objects.create(invitation=self.inv, owner=self.user, file="g/b.jpg",
                                               approved=False)
        self.assertEqual(self._modereaza(aprobata, "approve").status_code, 200)
        self.assertEqual(self._modereaza(respinsa, "reject").status_code, 200)
        aprobata.refresh_from_db()
        self.assertTrue(aprobata.approved)
        self.assertFalse(GalleryMedia.objects.filter(pk=respinsa.pk).exists())
        self.assertEqual(
            sorted(ActivityLog.objects.values_list("action", flat=True)),
            [ActivityLog.ACTION_PHOTO_APPROVED, ActivityLog.ACTION_PHOTO_REJECTED],
        )

    def test_marcare_prezent_si_stergere_raspuns(self):
        r = self.client.post(reverse("toggle_present", args=[self.raspuns.pk]),
                             HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertEqual(r.json(), {"is_present": True})
        r = self.client.post(reverse("delete_raspuns", args=[self.raspuns.pk]))
        self.assertEqual(r.status_code, 302)
        self.assertFalse(Raspunsuri.objects.exists())
        self.assertEqual(
            sorted(ActivityLog.objects.values_list("action", flat=True)),
            [ActivityLog.ACTION_RSVP_DELETED, ActivityLog.ACTION_RSVP_PRESENT],
        )
