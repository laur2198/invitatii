"""
Setările pe medii (proiect/settings/base, dev, prod): prod încarcă PostgreSQL din
DATABASE_URL, e mereu fără DEBUG și refuză să pornească fără variabilele obligatorii.
Rulează într-un proces separat, ca să nu se amestece cu setările testelor.
"""
import json
import os
import subprocess
import sys

from django.conf import settings
from django.test import SimpleTestCase

SCRIPT = (
    "import json, django; django.setup(); from django.conf import settings as s; "
    "print(json.dumps({'debug': s.DEBUG, 'engine': s.DATABASES['default']['ENGINE'], "
    "'db': s.DATABASES['default']['NAME'], 'hosts': s.ALLOWED_HOSTS, "
    "'ssl': s.SECURE_SSL_REDIRECT, 'email': s.EMAIL_BACKEND}, default=str))"
)


def _ruleaza(modul, **env):
    mediu = {"PATH": os.environ.get("PATH", ""), "DJANGO_SETTINGS_MODULE": modul,
             "SECRET_KEY": "test", **env}
    return subprocess.run([sys.executable, "-c", SCRIPT], cwd=settings.BASE_DIR,
                          env=mediu, capture_output=True, text=True, timeout=60)


class SetariPeMediiTest(SimpleTestCase):
    def test_prod_foloseste_postgres_din_database_url(self):
        rezultat = _ruleaza("proiect.settings.prod", ALLOWED_HOSTS="fioriuniti.ro",
                            DATABASE_URL="postgres://u:p@db.local:5432/fioriuniti", DEBUG="True")
        self.assertEqual(rezultat.returncode, 0, rezultat.stderr[-500:])
        valori = json.loads(rezultat.stdout.strip().splitlines()[-1])
        self.assertFalse(valori["debug"], "DEBUG din .env nu trebuie să pornească debug-ul în prod")
        self.assertEqual(valori["engine"], "django.db.backends.postgresql")
        self.assertEqual(valori["db"], "fioriuniti")
        self.assertEqual(valori["hosts"], ["fioriuniti.ro"])
        self.assertTrue(valori["ssl"])
        self.assertEqual(valori["email"], "django.core.mail.backends.smtp.EmailBackend")

    def test_prod_refuza_sa_porneasca_fara_database_url(self):
        rezultat = _ruleaza("proiect.settings.prod", ALLOWED_HOSTS="fioriuniti.ro")
        self.assertNotEqual(rezultat.returncode, 0)
        self.assertIn("DATABASE_URL", rezultat.stderr)

    def test_dev_foloseste_sqlite_si_debug(self):
        rezultat = _ruleaza("proiect.settings.dev")
        self.assertEqual(rezultat.returncode, 0, rezultat.stderr[-500:])
        valori = json.loads(rezultat.stdout.strip().splitlines()[-1])
        self.assertTrue(valori["debug"])
        self.assertEqual(valori["engine"], "django.db.backends.sqlite3")
        self.assertFalse(valori["ssl"])
