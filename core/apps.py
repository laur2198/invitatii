from django.apps import AppConfig
from django.db.models.signals import post_migrate


class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core'

    def ready(self):
        from core.services.site import sincronizeaza_site
        post_migrate.connect(sincronizeaza_site, sender=self, dispatch_uid="core.sincronizeaza_site")
        from core import checks, semnale  # noqa: F401 — checks se înregistrează la import
        semnale.conecteaza()
