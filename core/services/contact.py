"""Servicii: formularul de contact — citirea datelor, validarea, salvarea, emailul către admini."""
import json
import logging

from django.core.exceptions import ValidationError
from django.core.mail import mail_admins
from django.core.validators import validate_email
from django.utils.dateparse import parse_date

from core.models import ContactRequest
from core.services.limite import ip_client

logger = logging.getLogger(__name__)

CAMPURI = ("name", "email", "phone", "event", "date", "guests", "message", "website")


def date_din_cerere(request):
    """Câmpurile ca text curățat (JSON sau formular); None dacă JSON-ul e invalid.
    Valorile sunt convertite la text (B57: un număr în JSON dădea AttributeError → 500)."""
    content_type = (request.content_type or "").split(";", 1)[0].strip()
    if content_type == "application/json":
        try:
            brut = json.loads(request.body.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return None
        if not isinstance(brut, dict):
            return None
    else:
        brut = request.POST.dict()
    return {camp: str(brut.get(camp) or "").strip() for camp in CAMPURI}


def _eroare_email(email):
    if not email:
        return "Completează adresa de email."
    try:
        validate_email(email)
    except ValidationError:
        return "Adresa de email nu pare validă."
    return None


def _eroare_eveniment(tip):
    if not tip:
        return "Selectează tipul evenimentului."
    if tip not in {cod for cod, _ in ContactRequest.EVENT_TYPES}:
        return "Tipul de eveniment selectat nu este valid."
    return None


def _numar_invitati(valoare):
    """(număr sau None, eroare sau None)."""
    if not valoare:
        return None, None
    try:
        numar = int(valoare)
    except ValueError:
        numar = 0
    if numar <= 0:
        return None, "Numărul estimativ de invitați trebuie să fie un număr pozitiv."
    return numar, None


def valideaza(date):
    """(date curățate pentru model, erori pe câmp)."""
    data_eveniment = parse_date(date["date"]) if date["date"] else None
    invitati, eroare_invitati = _numar_invitati(date["guests"])
    erori = {
        "name": None if date["name"] else "Te rugăm să ne spui numele tău.",
        "email": _eroare_email(date["email"]),
        "event": _eroare_eveniment(date["event"]),
        "date": "Data trebuie în format YYYY-MM-DD." if date["date"] and not data_eveniment else None,
        "guests": eroare_invitati,
        "message": None if date["message"] else "Scrie pe scurt cum te putem ajuta.",
    }
    curate = {"name": date["name"], "email": date["email"], "phone": date["phone"],
              "event_type": date["event"], "event_date": data_eveniment,
              "guests_estimate": invitati, "message": date["message"]}
    return curate, {camp: eroare for camp, eroare in erori.items() if eroare}


def salveaza_si_anunta(curate, request):
    """Salvează cererea și trimite emailul către admini (eșecul emailului doar se loghează)."""
    cerere = ContactRequest.objects.create(**curate, metadata={
        "request_ip": ip_client(request),
        "user_agent": request.META.get("HTTP_USER_AGENT", ""),
    })
    data = curate["event_date"]
    corp = [
        f"Nume: {curate['name']}", f"Email: {curate['email']}", f"Telefon: {curate['phone'] or '-'}",
        f"Tip eveniment: {curate['event_type']}", f"Data estimată: {data.isoformat() if data else '-'}",
        f"Număr invitați: {curate['guests_estimate'] or '-'}", "", "Mesaj:", curate["message"],
    ]
    try:
        mail_admins(subject=f"Cerere contact - {curate['name']}", message="\n".join(corp), fail_silently=True)
    except Exception:  # cererea e deja salvată; emailul către admini e secundar
        logger.exception("Emailul către admini pentru cererea de contact %s a eșuat", cerere.id)
    return cerere
