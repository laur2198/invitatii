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


# Variabile R2 obligatorii în prod (valori false; nu se face nicio conexiune).
R2_TEST = {"R2_ACCOUNT_ID": "contfals", "R2_ACCESS_KEY_ID": "k", "R2_SECRET_ACCESS_KEY": "s",
           "R2_BUCKET_PUBLIC": "fiori-public", "R2_BUCKET_PRIVAT": "fiori-privat"}


class SetariPeMediiTest(SimpleTestCase):
    def test_prod_foloseste_postgres_din_database_url(self):
        rezultat = _ruleaza("proiect.settings.prod", **R2_TEST, SECRET_KEY="test", ALLOWED_HOSTS="fioriuniti.ro",
                            DATABASE_URL="postgres://u:p@db.local:5432/fioriuniti", DEBUG="True",
                            REDIS_URL="redis://cache.local:6379/0",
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
        rezultat = _ruleaza("proiect.settings.prod", **R2_TEST, SECRET_KEY="test", ALLOWED_HOSTS="fioriuniti.ro",
                            REDIS_URL="redis://cache.local:6379/0")
        self.assertNotEqual(rezultat.returncode, 0)
        self.assertIn("DATABASE_URL", rezultat.stderr)

    def test_prod_refuza_sa_porneasca_fara_redis(self):
        rezultat = _ruleaza("proiect.settings.prod", **R2_TEST, SECRET_KEY="test", ALLOWED_HOSTS="fioriuniti.ro",
                            DATABASE_URL="sqlite:///:memory:")
        self.assertNotEqual(rezultat.returncode, 0)
        self.assertIn("REDIS_URL", rezultat.stderr)

    def test_prod_cache_redis_si_broker_celery(self):
        script = ("import django; django.setup(); from django.conf import settings as s; "
                  "print(s.CACHES['default']['BACKEND'], s.CACHES['default']['LOCATION'], s.CELERY_BROKER_URL, "
                  "s.CELERY_TASK_ALWAYS_EAGER)")
        rezultat = _ruleaza("proiect.settings.prod", **R2_TEST, comanda=[sys.executable, "-c", script], SECRET_KEY="t",
                            ALLOWED_HOSTS="fioriuniti.ro", DATABASE_URL="sqlite:///:memory:",
                            REDIS_URL="redis://127.0.0.1:6379/0")
        self.assertEqual(rezultat.returncode, 0, rezultat.stderr[-500:])
        self.assertEqual(rezultat.stdout.split(), ["django.core.cache.backends.redis.RedisCache",
                                                   "redis://127.0.0.1:6379/0", "redis://127.0.0.1:6379/1", "False"])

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


# Statice fără manifest (ca în restul testelor): pagina 404 nu trebuie să depindă de un collectstatic rulat
# înainte (în CI rulează după teste).
PROXY = (
    "import django; django.setup(); from django.conf import settings as s; from django.test import Client; "
    "from django.test.utils import override_settings; "
    "st = {**s.STORAGES, 'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}}; "
    "o = override_settings(STORAGES=st); o.enable(); c = Client(); "
    "r1 = c.get('/b24-nu-exista/'); r2 = c.get('/b24-nu-exista/', HTTP_X_FORWARDED_PROTO='https'); "
    "print(r1.status_code, r1.get('Location', ''), r2.status_code, r2.get('Location', ''))"
)


class ProxyHttpsTest(SimpleTestCase):
    """B24: în spatele nginx/Cloudflare, o cerere venită pe HTTPS nu mai e redirecționată (fără buclă)."""

    def test_x_forwarded_proto_https_nu_mai_e_redirectionat(self):
        rezultat = _ruleaza("proiect.settings.prod", **R2_TEST, comanda=[sys.executable, "-c", PROXY],
                            SECRET_KEY="test",
                            ALLOWED_HOSTS="testserver", DATABASE_URL="sqlite:///:memory:",
                            REDIS_URL="redis://127.0.0.1:6379/0")
        self.assertEqual(rezultat.returncode, 0, rezultat.stderr[-800:])
        cod_http, locatie, cod_https, locatie_https = (rezultat.stdout.strip().splitlines()[-1].split(" ") + [""])[:4]
        self.assertEqual((cod_http, locatie), ("301", "https://testserver/b24-nu-exista/"))
        self.assertNotIn(cod_https, ("301", "302"), "cererea HTTPS de la proxy e redirecționată din nou → buclă")
        self.assertEqual(locatie_https, "")

    def test_csrf_trusted_origins_implicit_din_allowed_hosts(self):
        script = ("import django; django.setup(); from django.conf import settings as s; "
                  "print(','.join(s.CSRF_TRUSTED_ORIGINS))")
        rezultat = _ruleaza("proiect.settings.prod", **R2_TEST, comanda=[sys.executable, "-c", script], SECRET_KEY="t",
                            ALLOWED_HOSTS="fioriuniti.ro,www.fioriuniti.ro", DATABASE_URL="sqlite:///:memory:",
                            REDIS_URL="redis://127.0.0.1:6379/0")
        self.assertEqual(rezultat.stdout.strip().splitlines()[-1],
                         "https://fioriuniti.ro,https://www.fioriuniti.ro")


class SentryInProdTest(SimpleTestCase):
    def test_prod_cu_dsn_porneste_sentry_fara_pii(self):
        script = ("import django; django.setup(); import sentry_sdk; o = sentry_sdk.get_client().options; "
                  "print(o['environment'], o['send_default_pii'], o['max_request_body_size'])")
        rezultat = _ruleaza("proiect.settings.prod", **R2_TEST, comanda=[sys.executable, "-c", script], SECRET_KEY="t",
                            ALLOWED_HOSTS="fioriuniti.ro", DATABASE_URL="sqlite:///:memory:",
                            REDIS_URL="redis://127.0.0.1:6379/0", SENTRY_DSN="https://k@o1.ingest.sentry.io/1")
        self.assertEqual(rezultat.returncode, 0, rezultat.stderr[-500:])
        self.assertEqual(rezultat.stdout.split()[-3:], ["prod", "False", "never"])


class R2InProdTest(SimpleTestCase):
    def test_prod_zone_r2_si_default_privat(self):
        script = ("import django; django.setup(); from django.conf import settings as s; S = s.STORAGES; "
                  "print(S['public']['BACKEND'], S['public']['OPTIONS']['querystring_auth'], "
                  "S['public']['OPTIONS']['custom_domain'], S['privat']['OPTIONS']['querystring_auth'], "
                  "S['privat']['OPTIONS']['querystring_expire'], S['default'] == S['privat'], "
                  "S['staticfiles']['BACKEND'].rsplit('.', 1)[-1])")
        rezultat = _ruleaza("proiect.settings.prod", **R2_TEST, comanda=[sys.executable, "-c", script], SECRET_KEY="t",
                            ALLOWED_HOSTS="fioriuniti.ro", DATABASE_URL="sqlite:///:memory:",
                            REDIS_URL="redis://127.0.0.1:6379/0")
        self.assertEqual(rezultat.returncode, 0, rezultat.stderr[-500:])
        self.assertEqual(rezultat.stdout.split(), ["storages.backends.s3.S3Storage", "False", "media.fioriuniti.ro",
                                                   "True", "3600", "True", "CompressedManifestStaticFilesStorage"])

    def test_prod_refuza_sa_porneasca_fara_r2(self):
        rezultat = _ruleaza("proiect.settings.prod", SECRET_KEY="t", ALLOWED_HOSTS="fioriuniti.ro",
                            DATABASE_URL="sqlite:///:memory:", REDIS_URL="redis://127.0.0.1:6379/0")
        self.assertNotEqual(rezultat.returncode, 0)
        self.assertIn("R2_", rezultat.stderr)


class HealthzInProdTest(SimpleTestCase):
    def test_healthz_exceptat_de_la_redirect_ssl(self):
        """deploy.sh verifică http://127.0.0.1:8000/healthz/ (fără X-Forwarded-Proto)."""
        script = ("import django; django.setup(); from django.conf import settings as s; import re; "
                  "print(any(re.match(p, 'healthz/') for p in s.SECURE_REDIRECT_EXEMPT), "
                  "any(re.match(p, 'login/') for p in s.SECURE_REDIRECT_EXEMPT))")
        rezultat = _ruleaza("proiect.settings.prod", **R2_TEST, comanda=[sys.executable, "-c", script], SECRET_KEY="t",
                            ALLOWED_HOSTS="fioriuniti.ro", DATABASE_URL="sqlite:///:memory:",
                            REDIS_URL="redis://127.0.0.1:6379/0")
        self.assertEqual(rezultat.returncode, 0, rezultat.stderr[-500:])
        self.assertEqual(rezultat.stdout.split()[-2:], ["True", "False"])


class StagingSetariTest(SimpleTestCase):
    def test_staging_mosteneste_prod_cu_protectie_si_sentry_staging(self):
        script = ("import django; django.setup(); from django.conf import settings as s; import sentry_sdk; "
                  "print(s.STAGING, s.MIDDLEWARE[1], s.SECURE_SSL_REDIRECT, s.SENTRY_ENVIRONMENT, "
                  "sentry_sdk.get_client().options['environment'])")
        rezultat = _ruleaza("proiect.settings.staging", **R2_TEST, comanda=[sys.executable, "-c", script],
                            SECRET_KEY="t", ALLOWED_HOSTS="staging.fioriuniti.ro", DATABASE_URL="sqlite:///:memory:",
                            REDIS_URL="redis://127.0.0.1:6379/0", STAGING_UTILIZATOR="u", STAGING_PAROLA="p",
                            SENTRY_DSN="https://k@o1.ingest.sentry.io/1")
        self.assertEqual(rezultat.returncode, 0, rezultat.stderr[-500:])
        self.assertEqual(rezultat.stdout.split()[-5:],
                         ["True", "core.middleware_staging.ProtectieStaging", "True", "staging", "staging"])

    def test_staging_refuza_fara_parola(self):
        rezultat = _ruleaza("proiect.settings.staging", **R2_TEST, SECRET_KEY="t", ALLOWED_HOSTS="x",
                            DATABASE_URL="sqlite:///:memory:", REDIS_URL="redis://127.0.0.1:6379/0")
        self.assertNotEqual(rezultat.returncode, 0)
        self.assertIn("STAGING_UTILIZATOR", rezultat.stderr)
