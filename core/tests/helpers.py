"""
Utilitare comune pentru teste: date de test realiste și enumerarea rutelor GET.

Statice: runner-ul (`core/tests/runner.py`) folosește implicit statice fără manifest.
`StaticeCaInProductie` (smoke, șabloane) rulează `collectstatic` într-un director
temporar și folosește manifestul real → orice `{% static %}` spre un fișier
inexistent dă 500, exact ca în producție.
"""
import logging
import tempfile
from contextlib import contextmanager
from datetime import date, time, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.core.management import call_command
from django.test import override_settings
from django.urls import URLPattern, URLResolver, get_resolver
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from core.models import (
    ArticolBlog,
    BudgetCategory,
    BudgetItem,
    CerereStergere,
    ChecklistTask,
    EventCollaborator,
    GalleryMedia,
    GrupInvitati,
    GuestbookMessage,
    HotelRecomandat,
    Invitatie,
    MelodieSugerate,
    MomentEveniment,
    Notificare,
    Plan,
    ProdusWishlist,
    Profile,
    Purchase,
    Raspunsuri,
    Sondaj,
    SupportArticle,
    SupportCategory,
    Templates,
    TransportInfo,
)
from core.services.galerie import INVITATION_MEDIA_FIELDS

from .runner import STORAGES_PRODUCTIE

PAROLA_TEST = "Parola-Test-2026!"

class StaticeCaInProductie:
    """Mixin pentru TestCase: statice servite din manifestul generat de collectstatic."""

    @classmethod
    def setUpClass(cls):
        cls._static_root = tempfile.TemporaryDirectory()
        cls._static_override = override_settings(
            STATIC_ROOT=cls._static_root.name, STORAGES=STORAGES_PRODUCTIE,
        )
        cls._static_override.enable()
        # Class cleanup (nu tearDownClass): Django scoate tot așa un @override_settings de pe
        # clasă, iar ordinea LIFO trebuie păstrată, altfel manifestul „scapă” în clasele următoare.
        cls.addClassCleanup(cls._static_root.cleanup)
        cls.addClassCleanup(cls._static_override.disable)
        call_command("collectstatic", interactive=False, verbosity=0)
        super().setUpClass()


# Namespace-uri care nu sunt ale aplicației (admin-ul Django are suita lui).
NAMESPACE_EXCLUSE = {"admin"}


@contextmanager
def fara_loguri():
    """Oprește logurile de request în timpul testelor (erorile sunt raportate de test)."""
    logging.disable(logging.CRITICAL)
    try:
        yield
    finally:
        logging.disable(logging.NOTSET)


def creeaza_user(username="mireasa", **extra):
    user = User.objects.create_user(
        username=username,
        email=f"{username}@exemplu.ro",
        password=PAROLA_TEST,
        first_name="Ana",
        last_name="Popescu",
        **extra,
    )
    Profile.objects.get_or_create(user=user, defaults={
        "prenume": "Ana", "nume": "Popescu", "onboarding_done": True,
        "avatar": "avatars/test.jpg",
    })
    return user


def plan_test(slug):
    """Planul cu prețurile și limitele din fixture-ul real `plans.json` (fără pk-urile lui: unele teste
    își creează propriile planuri)."""
    import json
    from pathlib import Path
    fixture = Path(__file__).resolve().parents[1] / "fixtures" / "plans.json"
    campuri = next(o["fields"] for o in json.loads(fixture.read_text(encoding="utf-8")) if o["fields"]["slug"] == slug)
    return Plan.objects.get_or_create(slug=slug, defaults={k: v for k, v in campuri.items() if k != "slug"})[0]


def cumpara_pachet(invitatie, slug="premium"):
    """O plată confirmată pentru invitație (B12: drepturile țin de pachetul invitației)."""
    plan = plan_test(slug)
    return Purchase.objects.create(user=invitatie.owner, plan=plan, invitation=invitatie, amount=plan.price,
                                   status=Purchase.STATUS_PAID)


def creeaza_invitatie(owner, slug="ana-si-mihai", sablon="nunta_minimalist.html", cu_poze=True, publicata=True,
                      pachet="premium"):
    """Implicit publicată, cu pachetul Premium (acces la tot) — testele scrise înainte de B12 verifică
    funcțiile, nu pachetele. `pachet=None` = gratuit; `publicata=False` = nepublicată."""
    inv = Invitatie.objects.create(
        owner=owner,
        prenume_mireasa="Ana", nume_mireasa="Popescu",
        prenume_mire="Mihai", nume_mire="Ionescu",
        data_nunti=date.today() + timedelta(days=200),
        rsvp_deadline=date.today() + timedelta(days=150),
        oras="Cluj-Napoca",
        link_personalizat=slug,
        sablon=sablon,
        rsvp_activ=True,
        publicata_la=timezone.now() if publicata else None,
    )
    if cu_poze:
        # O invitație reală are poze încărcate; template-urile accesează `.url`.
        Invitatie.objects.filter(pk=inv.pk).update(
            **{camp: f"test/{camp}.jpg" for camp, _ in INVITATION_MEDIA_FIELDS}
        )
        inv.refresh_from_db()
    if pachet:
        cumpara_pachet(inv, pachet)
    return inv


def construieste_eveniment_complet(owner, sufix=""):
    """Un eveniment cu câte un obiect din fiecare modul; întoarce id-urile pentru rute."""
    inv = creeaza_invitatie(owner, slug=f"ana-si-mihai{sufix}")
    colaborator = creeaza_user(f"nasa{sufix}")
    raspuns = Raspunsuri.objects.create(
        invitatie=inv, confirmare=True, raspuns="da", nume="Pop", prenume="Ion",
        email="ion@exemplu.ro", numar_persoane=2,
    )
    grup = GrupInvitati.objects.create(invitatie=inv, nume="Familia mirelui")
    categorie = BudgetCategory.objects.create(event=inv, name="Locație", order=1)
    item = BudgetItem.objects.create(
        category=categorie, title="Avans sală", estimated_amount=Decimal("1000"),
    )
    collab = EventCollaborator.objects.create(
        invitation=inv, user=colaborator, email=colaborator.email,
        role=EventCollaborator.ROLE_NAS, invited_by=owner,
    )
    plan = Plan.objects.create(name="Complet", slug=f"complet{sufix}", price=Decimal("299"))
    purchase = Purchase.objects.create(
        user=owner, plan=plan, invitation=inv, amount=Decimal("299"),
        status=Purchase.STATUS_PAID,
    )
    media = GalleryMedia.objects.create(
        invitation=inv, owner=owner, file="gallery/test.jpg", original_name="test.jpg",
    )
    transport = TransportInfo.objects.create(invitation=inv, info_general="Parcare la sală")
    sondaj = Sondaj.objects.create(invitation=inv, intrebare="Ce meniu preferați?")
    support_cat = SupportCategory.objects.create(name="General", slug=f"general-test{sufix}")
    support = SupportArticle.objects.create(
        category=support_cat, title="Cum public", slug=f"cum-public-test{sufix}", content="Text",
    )
    blog = ArticolBlog.objects.filter(publicat=True).first() or ArticolBlog.objects.create(
        titlu="Articol test", slug="articol-test", publicat=True,
    )
    sablon = (
        Templates.objects.filter(template_url="nunta_minimalist.html").first()
        or Templates.objects.first()
    )
    ids = {
        "inv": inv,
        "raspuns_pk": raspuns.pk,
        "grup_pk": grup.pk,
        "category_id": categorie.pk,
        "item_id": item.pk,
        "collab_id": collab.pk,
        "token_colaborator": collab.token,
        "purchase_id": purchase.pk,
        "melodie_id": MelodieSugerate.objects.create(
            invitation=inv, titlu="Hora", artist="Taraf", sugerat_de="Ion",
        ).pk,
        "sondaj_id": sondaj.pk,
        "produs_id": ProdusWishlist.objects.create(invitation=inv, titlu="Set farfurii").pk,
        "hotel_id": HotelRecomandat.objects.create(transport_info=transport, nume="Hotel").pk,
        "task_id": ChecklistTask.objects.create(invitation=inv, titlu="Rezervă sala").pk,
        "moment_id": MomentEveniment.objects.create(
            invitation=inv, titlu="Primirea invitaților", ora=time(18, 0),
        ).pk,
        "cerere_pk": CerereStergere.objects.create(
            item_galerie=media, solicitat_de_nume="Ion",
        ).pk,
        "mesaj_pk": GuestbookMessage.objects.create(
            invitation=inv, autor_nume="Ion", mesaj="Felicitări!",
        ).pk,
        "notificare_pk": Notificare.objects.create(user=owner, titlu="Bun venit").pk,
        "slug_suport": support.slug,
        "slug_blog": blog.slug,
        "alias_sablon": sablon.alias if sablon else "inexistent",
        "uidb64": urlsafe_base64_encode(force_bytes(owner.pk)),
        "token_resetare": default_token_generator.make_token(owner),
    }
    return ids


# ── Enumerarea rutelor ────────────────────────────────────────────────────────

def _parametri(pattern):
    converters = getattr(pattern, "converters", None)
    if converters is not None:
        return set(converters)
    return set(pattern.regex.groupindex)


def toate_rutele(patterns=None, namespace="", parametri=frozenset()):
    """Generator de (nume_complet, parametri) pentru toate rutele cu nume."""
    if patterns is None:
        patterns = get_resolver().url_patterns
    for p in patterns:
        if isinstance(p, URLResolver):
            if p.namespace in NAMESPACE_EXCLUSE:
                continue
            ns = f"{namespace}{p.namespace}:" if p.namespace else namespace
            yield from toate_rutele(p.url_patterns, ns, parametri | _parametri(p.pattern))
        elif isinstance(p, URLPattern) and p.name:
            yield f"{namespace}{p.name}", parametri | _parametri(p.pattern)


# Valori pentru parametrii întregi, după numele rutei (același nume `pk` are sensuri diferite).
_PK_DUPA_RUTA = {
    "delete_raspuns": "raspuns_pk",
    "edit_raspuns": "raspuns_pk",
    "toggle_present": "raspuns_pk",
    "grup_detail": "grup_pk",
    "notificare_citita": "notificare_pk",
}


def argumente_ruta(nume, parametri, ids):
    """Construiește kwargs pentru reverse(); întoarce None dacă ruta nu poate fi construită."""
    kwargs = {}
    for param in parametri:
        if param == "pk":
            cheie = _PK_DUPA_RUTA.get(nume)
            kwargs[param] = ids[cheie] if cheie else ids["inv"].pk
        elif param == "slug_or_id":
            kwargs[param] = ids["inv"].link_personalizat
        elif param == "slug":
            kwargs[param] = ids["slug_blog"] if nume == "blog_articol" else ids["slug_suport"]
        elif param in ("model", "sablon"):
            kwargs[param] = ids["alias_sablon"]
        elif param == "uidb64":
            kwargs[param] = ids["uidb64"]
        elif param == "token":
            kwargs[param] = (
                ids["token_resetare"] if nume == "password_reset_confirm"
                else ids["token_colaborator"]
            )
        elif param in ids:
            kwargs[param] = ids[param]
        else:
            return None
    return kwargs


def proceseaza_upload_imediat(testcase):
    """Uploadurile din galerie se procesează în fundal, după commit (S8). În testele care verifică rezultatul
    imediat după upload, procesarea (validare + variantă web) rulează pe loc, cu task-ul real."""
    from unittest import mock
    for modul in ("core.services.galerie_upload", "core.services.galerie_direct"):
        patch = mock.patch(f"{modul}.programeaza", side_effect=lambda task, *args: task(*args))
        patch.start()
        testcase.addCleanup(patch.stop)
