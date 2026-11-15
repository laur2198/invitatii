"""Pagina publică a invitației (parolă, vizualizări, RSVP)."""
from datetime import date
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.clickjacking import xframe_options_sameorigin
from core.models import Invitatie
from core.services.rsvp import _process_rsvp_submission
from core.services.galerie_acces import _build_gallery_access_url, _gallery_session_key


@xframe_options_sameorigin
def invitatie_publica_by_slug(request, slug_or_id: str):
    import hashlib
    from datetime import date as _date
    from uuid import UUID as _UUID
    from core.models import InvitatieView

    inv = Invitatie.objects.filter(link_personalizat=slug_or_id).first()
    if not inv:
        try:
            _ = _UUID(slug_or_id)
            inv = get_object_or_404(Invitatie, id=slug_or_id)
        except ValueError:
            inv = None

    if not inv:
        return render(request, "404.html", status=404)

    # ── Expiry check ──────────────────────────────────────────────────────
    if inv.expiry_date and inv.expiry_date < _date.today():
        return render(request, "utilizator/inv_expirata.html", {"inv": inv}, status=410)

    # ── Password protection ───────────────────────────────────────────────
    from django.contrib.auth.hashers import check_password as _check_pw, is_password_usable, make_password as _make_pw
    _pw_session_key = f"inv_access_{inv.id}"
    if inv.access_password:
        unlocked = request.session.get(_pw_session_key, False)
        if not unlocked:
            if request.method == "POST" and request.POST.get("_pw_check"):
                entered = request.POST.get("access_password", "").strip()
                stored = inv.access_password

                if is_password_usable(stored):
                    # Normal path: properly hashed password
                    valid = _check_pw(entered, stored)
                else:
                    # Legacy plain-text password: compare and immediately re-hash
                    valid = (entered == stored)
                    if valid:
                        inv.access_password = _make_pw(entered)
                        inv.save(update_fields=["access_password"])

                if valid:
                    request.session[_pw_session_key] = True
                else:
                    return render(request, "utilizator/inv_password.html", {
                        "inv": inv, "error": "Parolă incorectă."
                    })
            else:
                return render(request, "utilizator/inv_password.html", {"inv": inv})

    # ── Track anonymous view (GET only, skip bots/editors) ───────────────
    if request.method == "GET":
        ua = request.META.get("HTTP_USER_AGENT", "")
        is_bot = any(b in ua.lower() for b in ("bot", "crawl", "spider", "python", "curl"))
        is_owner = request.user.is_authenticated and getattr(inv, "owner_id", None) == request.user.id
        if not is_bot and not is_owner:
            ip = (
                request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip()
                or request.META.get("REMOTE_ADDR", "")
            )
            ip_hash = hashlib.sha256(ip.encode()).hexdigest()
            device = "mobile" if "mobile" in ua.lower() else (
                "tablet" if "tablet" in ua.lower() else "desktop"
            )
            is_first_view = not InvitatieView.objects.filter(invitatie=inv).exists()
            InvitatieView.objects.create(
                invitatie=inv, ip_hash=ip_hash, device=device
            )
            if is_first_view:
                from core.notificari import notifica_prima_vizualizare
                try:
                    notifica_prima_vizualizare(inv)
                except Exception:
                    pass

    # ── RSVP status ───────────────────────────────────────────────────────
    rsvp_closed = False
    if inv.rsvp_deadline and inv.rsvp_deadline < _date.today():
        rsvp_closed = True
    if not inv.rsvp_activ:
        rsvp_closed = True

    if request.method == "POST" and rsvp_closed and not request.POST.get("_pw_check"):
        from django.contrib import messages as _messages
        _messages.error(request, "Ne pare rău, perioada de confirmare s-a încheiat.")
        return redirect("inv_publica", slug_or_id=slug_or_id)

    redirect_response = _process_rsvp_submission(
        request,
        inv,
        "inv_publica",
        {"slug_or_id": slug_or_id},
    )
    if redirect_response:
        return redirect_response

    template_url = f"modele/{inv.sablon or 'nunta_minimalist.html'}"
    slug_public = inv.link_personalizat or str(inv.id)
    session_token = request.session.get(_gallery_session_key(inv.id), "")
    gallery_access_url = (
        _build_gallery_access_url(request, inv, slug_public, session_token)
        if session_token
        else ""
    )
    from django.conf import settings as _settings
    site_url = getattr(_settings, "SITE_URL", "http://localhost:8000").rstrip("/")
    return render(
        request,
        template_url,
        {
            "obj": inv,
            "detalii": inv,
            "gallery_access_url": gallery_access_url,
            "is_preview": False,
            "rsvp_closed": rsvp_closed,
            "is_public": inv.is_public,
            "site_url": site_url,
        },
    )
