"""Servicii: contul demo — o nuntă completă, gata de prezentat (doar în dezvoltare, `creeaza_cont_demo`).

Totul se generează local (poze cu Pillow, fără descărcări), plata Premium e marcată plătită fără Stripe.
"""
import io
import json
import secrets
from datetime import date, timedelta
from decimal import Decimal

from allauth.account.models import EmailAddress
from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone
from PIL import Image, ImageDraw

from core.models import (
    BudgetCategory,
    BudgetItem,
    ChecklistTask,
    GalleryMedia,
    GrupInvitati,
    Invitatie,
    Plan,
    Profile,
    Purchase,
    Raspunsuri,
    SeatingPlan,
)
from core.services import checklist
from core.services.cont_nou import username_aleator

SLUG = "demo-ana-si-mihai"
SESIUNE_DEMO = "demo"  # marchează plata falsă (Purchase.stripe_session_id) ca s-o recunoaștem la --reset

PRENUME = ["Ion", "Maria", "Andrei", "Elena", "Mihai", "Ioana", "Alexandru", "Ana", "Cristian", "Raluca",
           "Vlad", "Diana", "Radu", "Alina", "Bogdan", "Irina", "Sorin", "Larisa", "Paul", "Bianca",
           "Tudor", "Oana", "Matei", "Carmen", "Dan", "Roxana", "George", "Simona", "Victor", "Lavinia"]
NUME = ["Popescu", "Ionescu", "Pop", "Dumitru", "Stan", "Stoica", "Gheorghe", "Matei", "Rusu", "Munteanu"]
GRUPURI = ["Familia miresei", "Familia mirelui", "Prieteni", "Colegi"]
MENIURI = [Raspunsuri.MENIU_STANDARD] * 6 + [Raspunsuri.MENIU_VEGETARIAN, Raspunsuri.MENIU_VEGAN,
                                             Raspunsuri.MENIU_FARA_GLUTEN]
# (categorie, [(articol, estimat, cheltuit)])
BUGET = [
    ("Locație și meniu", [("Sala și meniul", 45000, 15000), ("Băuturi", 9000, 0)]),
    ("Foto și video", [("Fotograf", 6000, 2000), ("Videograf", 5000, 1500)]),
    ("Muzică", [("Formație", 7000, 2000)]),
    ("Ținute", [("Rochia de mireasă", 6000, 6000), ("Costumul mirelui", 2500, 2500)]),
    ("Decor și flori", [("Aranjamente florale", 4000, 0), ("Lumânări și cununii", 1200, 0)]),
]


def _plan(slug: str) -> Plan:
    """Planul din `plans.json` (prețuri reale); creat dacă baza locală n-a primit încă `loaddata plans`."""
    cale = settings.BASE_DIR / "core" / "fixtures" / "plans.json"
    campuri = next(o["fields"] for o in json.loads(cale.read_text(encoding="utf-8")) if o["fields"]["slug"] == slug)
    return Plan.objects.get_or_create(slug=slug, defaults={k: v for k, v in campuri.items() if k != "slug"})[0]


def _invitat_in_plan(r: Raspunsuri) -> dict:
    """Forma unui invitat în planul de mese (ca în pagina planului)."""
    return {"id": str(r.id), "name": f"{r.nume} {r.prenume}".strip(),
            "group": r.invitatie.oras or "Invitați confirmați", "count": max(1, r.numar_persoane or 1)}


def parola_noua() -> str:
    return f"Demo-{secrets.token_urlsafe(9)}-1a"


def _poza(text: str, culoare: tuple, marime=(1200, 800)) -> ContentFile:
    img = Image.new("RGB", marime, culoare)
    desen = ImageDraw.Draw(img)
    for i in range(0, marime[0], 60):  # o textură discretă, ca pozele să nu fie identice
        desen.line([(i, 0), (i - 300, marime[1])], fill=tuple(min(255, c + 18) for c in culoare), width=12)
    desen.text((40, marime[1] - 80), text, fill=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=82)
    return ContentFile(buf.getvalue())


def sterge_cont(email: str) -> bool:
    """--reset: contul demo, invitațiile lui și plata falsă.
    Doar plata demo (`SESIUNE_DEMO`) — regula „nu ștergem plăți” privește plățile reale."""
    user = User.objects.filter(email__iexact=email).first()
    if not user:
        return False
    Purchase.objects.filter(user=user, stripe_session_id=SESIUNE_DEMO).delete()
    Invitatie.all_objects.filter(owner=user).delete()
    user.delete()
    return True


def _cont(email: str, parola: str) -> User:
    user = User.objects.create_user(username=username_aleator(), email=email, password=parola,
                                    first_name="Ana", last_name="Popescu")
    Profile.objects.create(user=user, email=email, onboarding_done=True, termeni_acceptati_la=timezone.now())
    EmailAddress.objects.create(user=user, email=email, verified=True, primary=True)
    return user


def _invitatie(user) -> Invitatie:
    inv = Invitatie.objects.create(
        owner=user, link_personalizat=SLUG, sablon="nunta_minimalist.html",
        prenume_mireasa="Ana", nume_mireasa="Popescu", prenume_mire="Mihai", nume_mire="Ionescu",
        data_nunti=date.today() + timedelta(days=120), rsvp_deadline=date.today() + timedelta(days=75),
        oras="Cluj-Napoca", total_guests_expected=80,
        civila_nume_locatie="Primăria Cluj-Napoca", civila_ora="12:00",
        biserica_nume="Biserica Sf. Petru și Pavel", ora_biserica="15:00",
        locatie_eveniment="Restaurant Grădina Botanică", ora_locatie="19:00",
        nume_nas="Radu Stan", nume_nasa="Irina Stan",
        intro_miri="Ne căsătorim!", gand_miri="Vă așteptăm să sărbătorim împreună.",
        publicata_la=timezone.now(),
    )
    inv.imagine_coperta.save("demo-coperta.jpg", _poza("Ana & Mihai", (23, 42, 30)), save=True)
    return inv


def _plata_premium(user, inv) -> Purchase:
    plan = _plan("premium")
    return Purchase.objects.create(
        user=user, client_nume="Ana Popescu", client_email=user.email, plan=plan, invitation=inv,
        amount=plan.price, status=Purchase.STATUS_PAID, paid_at=timezone.now(), stripe_session_id=SESIUNE_DEMO,
    )


def _invitati(inv) -> list[Raspunsuri]:
    grupuri = [GrupInvitati.objects.create(invitatie=inv, nume=n) for n in GRUPURI]
    raspunsuri = []
    for i, prenume in enumerate(PRENUME):
        raspuns = Raspunsuri.RASPUNS_DA if i < 20 else (Raspunsuri.RASPUNS_NU if i < 26 else Raspunsuri.RASPUNS_POATE)
        r = Raspunsuri.objects.create(
            invitatie=inv, raspuns=raspuns, confirmare=raspuns == Raspunsuri.RASPUNS_DA,
            prenume=prenume, nume=NUME[i % len(NUME)], email=f"invitat{i + 1}@exemplu.ro",
            numar_persoane=1 + i % 3 if raspuns == Raspunsuri.RASPUNS_DA else 1,
            meniu=MENIURI[i % len(MENIURI)] if raspuns == Raspunsuri.RASPUNS_DA else "",
            alergii="nuci" if i % 9 == 4 else "",
            mesaj="Abia așteptăm!" if i % 5 == 0 else "",
            is_present=False,
        )
        r.grupuri.add(grupuri[i % len(grupuri)])
        raspunsuri.append(r)
    return raspunsuri


def _buget(inv) -> None:
    for ordine, (categorie, articole) in enumerate(BUGET, start=1):
        cat = BudgetCategory.objects.create(event=inv, name=categorie, order=ordine)
        for titlu, estimat, cheltuit in articole:
            BudgetItem.objects.create(category=cat, title=titlu, estimated_amount=Decimal(estimat),
                                      actual_amount=Decimal(cheltuit))


def _checklist(inv) -> int:
    checklist.genereaza(inv)
    primele = ChecklistTask.objects.filter(invitation=inv).order_by("order")[:6]
    ChecklistTask.objects.filter(pk__in=[t.pk for t in primele]).update(completed=True, completed_at=timezone.now())
    return ChecklistTask.objects.filter(invitation=inv).count()


def _plan_mese(user, inv, raspunsuri) -> None:
    confirmati = [r for r in raspunsuri if r.confirmare]
    mese_demo = []
    for nr in range(4):
        grupa = confirmati[nr * 4:(nr + 1) * 4]
        mese_demo.append({"id": f"tbl-demo-{nr + 1}", "name": f"Masa {nr + 1}", "capacity": 10,
                          "guests": [_invitat_in_plan(r) for r in grupa]})
    SeatingPlan.objects.create(owner=user, invitatie=inv, data={
        "tables": mese_demo, "unassigned": [_invitat_in_plan(r) for r in confirmati[16:]],
    })


def _galerie(user, inv) -> int:
    culori = [(120, 90, 70), (60, 90, 120), (140, 110, 60), (80, 120, 90), (110, 70, 100), (90, 90, 90)]
    for i, culoare in enumerate(culori, start=1):
        media = GalleryMedia(invitation=inv, owner=user, original_name=f"poza-{i}.jpg", approved=i != 6,
                             uploader_name="Ion Popescu" if i % 2 else "", width=1200, height=800)
        continut = _poza(f"Amintire {i}", culoare)
        media.size = continut.size
        media.file.save(f"demo-{i}.jpg", continut, save=True)
    return len(culori)


@transaction.atomic
def creeaza(email: str, parola: str) -> dict:
    user = _cont(email, parola)
    inv = _invitatie(user)
    _plata_premium(user, inv)
    raspunsuri = _invitati(inv)
    _buget(inv)
    sarcini = _checklist(inv)
    _plan_mese(user, inv, raspunsuri)
    poze = _galerie(user, inv)
    return {"user": user, "invitatie": inv, "invitati": len(raspunsuri), "sarcini": sarcini, "poze": poze}
