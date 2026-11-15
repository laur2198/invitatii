"""
Public-facing pages: home, terms, privacy, contact.
"""
import json
import logging

from django.core.exceptions import ValidationError
from django.core.mail import mail_admins
from django.core.validators import validate_email
from django.http import JsonResponse
from django.shortcuts import render
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from core.models import ArticolBlog, ContactRequest, GalleryMedia, Invitatie

logger = logging.getLogger(__name__)


def galerie_landing(request):
    total_photos = GalleryMedia.objects.filter(media_type="photo").count()
    return render(request, "public/galerie_landing.html", {"total_photos": total_photos})


def despre_viewer(request):
    return render(request, "public/despre.html")


def blog_viewer(request):
    cat = request.GET.get("cat", "")
    qs = ArticolBlog.objects.filter(publicat=True)
    if cat:
        qs = qs.filter(categorie=cat)
    featured = qs.filter(featured=True).first()
    articole = qs.exclude(pk=featured.pk) if featured else qs
    return render(request, "public/blog.html", {
        "articole": articole,
        "featured": featured,
        "cat_activa": cat,
    })


def blog_articol_viewer(request, slug):
    from django.shortcuts import get_object_or_404
    articol = get_object_or_404(ArticolBlog, slug=slug, publicat=True)
    recente = ArticolBlog.objects.filter(publicat=True).exclude(pk=articol.pk)[:3]
    return render(request, "public/blog_articol.html", {
        "articol": articol,
        "recente": recente,
    })


def home_viewer(request):
    total_events  = Invitatie.objects.count()
    total_photos  = GalleryMedia.objects.filter(media_type="photo").count()
    return render(request, "index.html", {
        "total_events": total_events,
        "total_photos": total_photos,
    })


def terms_viewer(request):
    return render(request, "legal/terms.html")


def privacy_viewer(request):
    return render(request, "legal/privacy.html")


def contact_viewer(request):
    return render(request, "contact.html")


@require_POST
def contact_submit_api(request):
    content_type = (request.content_type or "").split(";", 1)[0].strip()
    if content_type == "application/json":
        try:
            payload = json.loads(request.body.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return JsonResponse({"errors": {"__all__": "Datele trimise nu sunt valide."}}, status=400)
    else:
        payload = request.POST.dict()

    # Honeypot
    if payload.get("website"):
        return JsonResponse({"ok": True})

    name = (payload.get("name") or "").strip()
    email = (payload.get("email") or "").strip()
    phone = (payload.get("phone") or "").strip()
    event_type = (payload.get("event") or "").strip()
    event_date_raw = (payload.get("date") or "").strip()
    guests_raw = (payload.get("guests") or "").strip()
    message = (payload.get("message") or "").strip()

    errors = {}

    if not name:
        errors["name"] = "Te rugăm să ne spui numele tău."

    if not email:
        errors["email"] = "Completează adresa de email."
    else:
        try:
            validate_email(email)
        except ValidationError:
            errors["email"] = "Adresa de email nu pare validă."

    allowed_event_types = {choice[0] for choice in ContactRequest.EVENT_TYPES}
    if not event_type:
        errors["event"] = "Selectează tipul evenimentului."
    elif event_type not in allowed_event_types:
        errors["event"] = "Tipul de eveniment selectat nu este valid."

    event_date = None
    if event_date_raw:
        event_date = parse_date(event_date_raw)
        if not event_date:
            errors["date"] = "Data trebuie în format YYYY-MM-DD."

    guests_estimate = None
    if guests_raw:
        try:
            guests_estimate = int(guests_raw)
            if guests_estimate <= 0:
                raise ValueError
        except (TypeError, ValueError):
            errors["guests"] = "Numărul estimativ de invitați trebuie să fie un număr pozitiv."

    if not message:
        errors["message"] = "Scrie pe scurt cum te putem ajuta."

    if errors:
        return JsonResponse({"errors": errors}, status=400)

    metadata = {
        "request_ip": request.META.get("REMOTE_ADDR", ""),
        "user_agent": request.META.get("HTTP_USER_AGENT", ""),
    }

    contact_request = ContactRequest.objects.create(
        name=name,
        email=email,
        phone=phone,
        event_type=event_type,
        event_date=event_date,
        guests_estimate=guests_estimate,
        message=message,
        metadata=metadata,
    )

    mail_body = [
        f"Nume: {name}",
        f"Email: {email}",
        f"Telefon: {phone or '-'}",
        f"Tip eveniment: {event_type}",
        f"Data estimată: {event_date.isoformat() if event_date else '-'}",
        f"Număr invitați: {guests_estimate or '-'}",
        "",
        "Mesaj:",
        message,
    ]
    try:
        mail_admins(
            subject=f"Cerere contact - {name}",
            message="\n".join(mail_body),
            fail_silently=True,
        )
    except Exception:  # cererea e deja salvată; emailul către admini e secundar
        logger.exception("Emailul către admini pentru cererea de contact %s a eșuat", contact_request.id)

    return JsonResponse({"ok": True, "id": str(contact_request.id)})
