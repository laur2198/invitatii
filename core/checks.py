"""Verificări de sistem pentru producție (`python manage.py check --deploy`, rulat de deploy.sh)."""
from django.conf import settings
from django.core.checks import Error, Tags, Warning, register


@register(Tags.security, deploy=True)
def chei_obligatorii_productie(app_configs=None, **kwargs):
    erori = []
    for nume in ("TURNSTILE_SITE_KEY", "TURNSTILE_SECRET_KEY"):
        if not getattr(settings, nume, ""):
            erori.append(Error(f"{nume} lipsește: fără el, protecția anti-robot (Turnstile) e oprită.",
                               id="fioriuniti.E001"))
    return erori


@register(Tags.security, deploy=True)
def destinatari_contact(app_configs=None, **kwargs):
    if settings.ADMINS:
        return []
    return [Warning("ADMINS e gol: cererile din formularul de contact nu ajung la nimeni (mail_admins).",
                    hint="Setează ADMINS=Nume:adresa@exemplu.ro în .env.", id="fioriuniti.W001")]
