"""
Faza 7.3 — eCard mulțumire post-eveniment.
"""
import json

from django.contrib.auth.decorators import login_required
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST

from core.models import GalleryMedia, Invitatie
from core.services.acces import _get_selected_event


@login_required
def ecard_editor(request):
    inv, accessible, found = _get_selected_event(request)
    if not found or not inv:
        raise Http404

    photos = GalleryMedia.objects.filter(
        invitation=inv, approved=True, media_type="photo"
    ).order_by("-created_at")[:20]

    return render(request, "utilizator/ecard_editor.html", {
        "invitation": inv,
        "available_invitations": accessible,
        "photos": photos,
        "current": "ecard",
    })


@login_required
@require_POST
def ecard_save_api(request):
    inv, accessible, found = _get_selected_event(request)
    if not found or not inv:
        return JsonResponse({"error": "Invitație invalidă"}, status=400)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Date invalide"}, status=400)

    config = {
        "photo_url": (data.get("photo_url") or "").strip(),
        "mesaj": (data.get("mesaj") or "").strip()[:500],
        "semnaturi": (data.get("semnaturi") or "").strip()[:100],
    }
    request.session[f"ecard_{inv.id}"] = config
    return JsonResponse({"ok": True, "config": config})


@login_required
@require_POST
def ecard_broadcast_api(request):
    inv, accessible, found = _get_selected_event(request)
    if not found or not inv:
        return JsonResponse({"error": "Invitație invalidă"}, status=400)

    config = request.session.get(f"ecard_{inv.id}", {})
    if not config.get("mesaj"):
        return JsonResponse({"error": "Salvează eCard-ul înainte de a trimite."}, status=400)

    from core.emails import send_ecard_broadcast
    sent = send_ecard_broadcast(inv, config)
    return JsonResponse({"ok": True, "sent": sent})


def ecard_public(request, slug_or_id):
    inv = Invitatie.objects.filter(link_personalizat=slug_or_id).first()
    if not inv:
        inv = get_object_or_404(Invitatie, id=slug_or_id)

    config = request.session.get(f"ecard_{inv.id}", {})
    if not config.get("mesaj"):
        config["mesaj"] = "Vă mulțumim din suflet că ați fost alături de noi!"
    if not config.get("semnaturi"):
        config["semnaturi"] = inv.titlu_eveniment or "Cu drag,"

    return render(request, "utilizator/ecard_public.html", {
        "invitation": inv,
        "config": config,
    })
