"""Sentry: pornit doar cu DSN, fără date personale (GDPR), environment prod/staging."""
from unittest import mock

from django.test import SimpleTestCase

from proiect.sentry import init_sentry


class SentryTest(SimpleTestCase):
    def test_fara_dsn_nu_porneste(self):
        with mock.patch("proiect.sentry.sentry_sdk.init") as init:
            self.assertFalse(init_sentry("", environment="prod"))
        init.assert_not_called()

    def test_fara_date_personale(self):
        with mock.patch("proiect.sentry.sentry_sdk.init") as init:
            self.assertTrue(init_sentry("https://k@o1.ingest.sentry.io/1", environment="staging", release="abc123"))
        optiuni = init.call_args.kwargs
        self.assertIs(optiuni["send_default_pii"], False)
        self.assertEqual(optiuni["max_request_body_size"], "never")
        self.assertIs(optiuni["include_local_variables"], False)
        self.assertEqual((optiuni["environment"], optiuni["release"]), ("staging", "abc123"))

    def test_environment_necunoscut_refuzat(self):
        with self.assertRaises(ValueError):
            init_sentry("https://k@o1.ingest.sentry.io/1", environment="productie")
