"""Comenzi de management: creeaza_cont_test (B32 — fără credențiale în cod)."""
import os
from io import StringIO
from unittest import mock

from django.contrib.auth.models import User
from django.core.management import CommandError, call_command
from django.test import TestCase

from core.models import Invitatie

COMANDA = "core.management.commands.creeaza_cont_test"


@mock.patch(f"{COMANDA}._download", return_value="")  # fără rețea în teste
class CreeazaContTestTest(TestCase):
    def test_refuza_fara_credentiale_in_env(self, _download):
        with mock.patch.dict(os.environ, {"CONT_TEST_USERNAME": "", "CONT_TEST_PAROLA": ""}):
            with self.assertRaisesMessage(CommandError, "CONT_TEST_USERNAME"):
                call_command("creeaza_cont_test", stdout=StringIO())
        self.assertFalse(User.objects.exists())

    def test_creeaza_contul_din_env_fara_sa_afiseze_parola(self, _download):
        env = {"CONT_TEST_USERNAME": "tester", "CONT_TEST_PAROLA": "Parola-Din-Env-1"}
        iesire = StringIO()
        with mock.patch.dict(os.environ, env):
            call_command("creeaza_cont_test", stdout=iesire)
        user = User.objects.get(username="tester")
        self.assertTrue(user.check_password("Parola-Din-Env-1"))
        self.assertTrue(Invitatie.objects.filter(owner=user, link_personalizat="tester-ana-mihai").exists())
        self.assertNotIn("Parola-Din-Env-1", iesire.getvalue())
