"""
Runner de teste (TEST_RUNNER în settings): setări comune pentru toate testele.

- SECURE_SSL_REDIRECT=False: cu DEBUG=False, clientul de test primea 301 spre HTTPS (B16).
- RATELIMIT_ENABLE=False: contoarele din cache ar trece de la un test la altul; testele de limitare
  (test_limite, test_auth) le pornesc explicit.
- Statice fără manifest: testele de logică nu depind de collectstatic. Smoke-ul și
  testele de șabloane cer explicit manifestul real (STORAGES_PRODUCTIE), ca în producție.
"""
from django.conf import settings
from django.test import override_settings
from django.test.runner import DiscoverRunner

# Capturat înainte ca runner-ul să schimbe setările.
STORAGES_PRODUCTIE = dict(settings.STORAGES)

STORAGES_TEST = {
    **STORAGES_PRODUCTIE,
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}


class RunnerFioriUniti(DiscoverRunner):
    def setup_test_environment(self, **kwargs):
        super().setup_test_environment(**kwargs)
        self._setari_test = override_settings(
            SECURE_SSL_REDIRECT=False,
            RATELIMIT_ENABLE=False,
            STORAGES=STORAGES_TEST,
        )
        self._setari_test.enable()

    def teardown_test_environment(self, **kwargs):
        self._setari_test.disable()
        super().teardown_test_environment(**kwargs)
