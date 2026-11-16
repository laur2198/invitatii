"""S3 local pentru teste (moto, server HTTP real): upload-ul direct în R2 (S8) fără cont Cloudflare.

Zona privată (STORAGES["privat"]) e mutată pe S3Storage → serverul moto, cu un bucket gol la fiecare test.
URL-urile semnate se folosesc cu `requests` sau din browser (moto răspunde și la CORS).
Limită: moto NU verifică semnătura (acceptă și un PUT cu alt Content-Type) — de aceea testele verifică
apărarea reală, de pe server (mărimea din HEAD la confirmare, conținutul la procesare).
Fără moto (requirements-dev.txt), testele sunt sărite cu motivul afișat.
"""
import logging
import unittest

import boto3
import requests
from django.conf import settings
from django.test import override_settings

try:
    from moto.server import ThreadedMotoServer
except ImportError:  # pragma: no cover — CI îl instalează din requirements-dev.txt
    ThreadedMotoServer = None

BUCKET = "fiori-test-privat"
CHEI = {"access_key": "test", "secret_key": "test"}


class S3LocalMixin:
    @classmethod
    def setUpClass(cls):
        if ThreadedMotoServer is None:
            raise unittest.SkipTest("moto lipsește (pip install -r requirements-dev.txt)")
        logging.getLogger("werkzeug").setLevel(logging.ERROR)
        cls._moto = ThreadedMotoServer(ip_address="127.0.0.1", port=0, verbose=False)
        cls._moto.start()
        host, port = cls._moto.get_host_and_port()
        cls.s3_endpoint = f"http://{host}:{port}"
        privat = {"BACKEND": "storages.backends.s3.S3Storage", "OPTIONS": {
            **CHEI, "endpoint_url": cls.s3_endpoint, "bucket_name": BUCKET, "region_name": "us-east-1",
            "signature_version": "s3v4", "default_acl": None, "querystring_auth": True, "file_overwrite": False,
        }}
        cls._setari_s3 = override_settings(STORAGES={**settings.STORAGES, "privat": privat})
        cls._setari_s3.enable()
        try:
            super().setUpClass()
        except Exception:
            cls._opreste_s3()
            raise

    @classmethod
    def _opreste_s3(cls):
        cls._setari_s3.disable()
        cls._moto.stop()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._opreste_s3()

    def setUp(self):
        super().setUp()
        requests.post(f"{self.s3_endpoint}/moto-api/reset", timeout=5)
        self.s3 = boto3.client("s3", endpoint_url=self.s3_endpoint, region_name="us-east-1",
                               aws_access_key_id="test", aws_secret_access_key="test")
        self.s3.create_bucket(Bucket=BUCKET)

    def exista_in_s3(self, cheie) -> bool:
        return self.s3.list_objects_v2(Bucket=BUCKET, Prefix=cheie).get("KeyCount", 0) > 0
