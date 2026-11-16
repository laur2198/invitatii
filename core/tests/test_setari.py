"""
Setările pe medii (proiect/settings/base, dev, prod): prod încarcă PostgreSQL din
DATABASE_URL, e mereu fără DEBUG și cu SMTP, și refuză să pornească fără variabilele
obligatorii. Rulează în procese separate, cu ENV_DIR spre un director controlat, ca să
nu depindă nici de setările testelor, nici de .env-ul local al dezvoltatorului.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

SCRIPT = (
    "import json, django; django.setup(); from django.conf import settings as s; "
    "print(json.dumps({'debug': s.DEBUG, 'engine': s.DATABASES['default']['ENGINE'], "
    "'db': s.DATABASES['default']['NAME'], 'hosts': s.ALLOWED_HOSTS, "
    "'ssl': s.SECURE_SSL_REDIRECT, 'email': s.EMAIL_BACKEND}, default=str))"
)


def _ruleaza(modul, comanda=None, env_dir=None, **env):
    """Subproces cu un mediu curat; fără env_dir → un director gol (niciun .env citit)."""
    with tempfile.TemporaryDirectory() as gol:
        mediu = {"PATH": os.environ.get("PATH", ""), "DJANGO_SETTINGS_MODULE": modul,
                 "ENV_DIR": env_dir or gol, **env}
        return subprocess.run(comanda or [sys.executable, "-c", SCRIPT], cwd=settings.BASE_DIR,
                              env=mediu, capture_output=True, text=True, timeout=120)


class SetariPeMediiTest(SimpleTestCase):
    def test_prod_foloseste_postgres_din_database_url(self):
        rezultat = _ruleaza("proiect.settings.prod", SECRET_KEY="test", ALLOWED_HOSTS="fioriuniti.ro",
                            DATABASE_URL="postgres://u:p@db.local:5432/fioriuniti", DEBUG="True",
                            EMAIL_BACKEND="django.core.mail.backends.console.EmailBackend")
        self.assertEqual(rezultat.returncode, 0, rezultat.stderr[-500:])
        valori = json.loads(rezultat.stdout.strip().splitlines()[-1])
        self.assertFalse(valori["debug"], "DEBUG din .env nu trebuie să pornească debug-ul în prod")
        self.assertEqual(valori["engine"], "django.db.backends.postgresql")
        self.assertEqual(valori["db"], "fioriuniti")
        self.assertEqual(valori["hosts"], ["fioriuniti.ro"])
        self.assertTrue(valori["ssl"])
        self.assertEqual(valori["email"], "django.core.mail.backends.smtp.EmailBackend",
                         "prod trebuie să ignore EMAIL_BACKEND din mediu")

    def test_prod_refuza_sa_porneasca_fara_database_url(self):
        rezultat = _ruleaza("proiect.settings.prod", SECRET_KEY="test", ALLOWED_HOSTS="fioriuniti.ro")
        self.assertNotEqual(rezultat.returncode, 0)
        self.assertIn("DATABASE_URL", rezultat.stderr)

    def test_dev_foloseste_sqlite_si_debug(self):
        rezultat = _ruleaza("proiect.settings.dev", SECRET_KEY="test")
        self.assertEqual(rezultat.returncode, 0, rezultat.stderr[-500:])
        valori = json.loads(rezultat.stdout.strip().splitlines()[-1])
        self.assertTrue(valori["debug"])
        self.assertEqual(valori["engine"], "django.db.backends.sqlite3")
        self.assertFalse(valori["ssl"])

    def test_env_example_copiat_ca_env_porneste_aplicatia(self):
        with tempfile.TemporaryDirectory() as director:
            shutil.copy(Path(settings.BASE_DIR) / ".env.example", Path(director) / ".env")
            rezultat = _ruleaza("proiect.settings.dev", env_dir=director,
                                comanda=[sys.executable, "manage.py", "check"])
        self.assertEqual(rezultat.returncode, 0, rezultat.stderr[-800:])
        self.assertIn("no issues", rezultat.stdout)
