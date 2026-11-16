"""/healthz/: 200 cu DB + Redis + storage disponibile, 503 (fără detalii interne) dacă una pică."""
import os
import unittest
from unittest import mock

from django.db import OperationalError
from django.test import TestCase, override_settings
from django.urls import reverse

from core.views import monitorizare


class HealthzTest(TestCase):
    def setUp(self):
        monitorizare._ultima.update(cand=0.0, rezultat=None)
        self.url = reverse("healthz")

    def test_totul_ok(self):
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {"status": "ok", "db": "ok", "cache": "ok", "storage": "ok"})
        self.assertEqual(r["Cache-Control"], "no-store")

    def test_fiecare_dependenta_cazuta_da_503_fara_detalii(self):
        cazuri = {
            "db": mock.patch("core.views.monitorizare._sonda_db", side_effect=OperationalError("parola=secret")),
            "cache": mock.patch("django.core.cache.cache.get", return_value=None),
            "storage": mock.patch("django.core.files.storage.FileSystemStorage.exists", side_effect=OSError("r2")),
        }
        for nume, patch in cazuri.items():
            monitorizare._ultima.update(cand=0.0, rezultat=None)
            with self.subTest(dependenta=nume), patch, self.assertLogs("core.healthz", "ERROR"):
                r = self.client.get(self.url)
                self.assertEqual(r.status_code, 503)
                self.assertEqual(r.json()[nume], "fail")
                self.assertEqual(r.json()["status"], "fail")
                self.assertNotIn("secret", r.content.decode())

    def test_rezultatul_e_refolosit_cateva_secunde(self):
        with mock.patch("core.views.monitorizare._sonda_db") as sonda:
            self.client.get(self.url)
            self.client.get(self.url)
        self.assertEqual(sonda.call_count, 1)


@unittest.skipUnless(os.environ.get("REDIS_URL"), "fără REDIS_URL (CI are serviciu Redis)")
class HealthzRedisRealTest(TestCase):
    def test_cu_redis_real(self):
        monitorizare._ultima.update(cand=0.0, rezultat=None)
        redis = {"BACKEND": "django.core.cache.backends.redis.RedisCache", "LOCATION": os.environ["REDIS_URL"]}
        with override_settings(CACHES={"default": redis}):
            self.assertEqual(self.client.get(reverse("healthz")).json()["cache"], "ok")
        monitorizare._ultima.update(cand=0.0, rezultat=None)
        mort = {"BACKEND": "django.core.cache.backends.redis.RedisCache", "LOCATION": "redis://127.0.0.1:1/0"}
        with override_settings(CACHES={"default": mort}), self.assertLogs("core.healthz", "ERROR"):
            self.assertEqual(self.client.get(reverse("healthz")).status_code, 503)
