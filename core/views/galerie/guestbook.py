"""Guestbook-ul galeriei: mesaje, moderare, print."""
import json

from django.contrib.auth.decorators import login_required
from django.core.serializers.json import DjangoJSONEncoder
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from core.models import GuestbookMessage, Invitatie
from core.services.acces import _resolve_invitation
from core.services.galerie_publica import galerie_deblocata
from core.services.pachete import GALERIE
from core.services.publicare import galerie_vizibila
from core.views.pachet_necesar import lipseste

# ---------------------------------------------------------------------------
# 4.6 Guestbook
# ---------------------------------------------------------------------------

@require_http_methods(["GET", "POST"])
def galerie_guestbook_api(request, slug_or_id: str):
    invitation = galerie_vizibila(request, slug_or_id)
    if not invitation:
        return JsonResponse({"error": "Invitatia nu a fost gasita"}, status=404)
    if not galerie_deblocata(request, invitation):  # B58: invitație cu parolă, nedeblocată
        return JsonResponse({"error": "Acces restrictionat"}, status=403)

    if request.method == "GET":
        is_owner = request.user.is_authenticated and (
            request.user.is_staff or invitation.owner_id == request.user.id
        )
        qs = GuestbookMessage.objects.filter(invitation=invitation)
        if not is_owner:
            qs = qs.filter(approved=True)
        qs = qs.order_by("created_at")
        data = [
            {
                "id": m.id,
                "autor_nume": m.autor_nume,
                "mesaj": m.mesaj,
                "approved": m.approved,
                "created_at": m.created_at.isoformat(),
            }
            for m in qs
        ]
        pending_count = (GuestbookMessage.objects.filter(invitation=invitation, approved=False).count()
                         if is_owner else 0)
        return JsonResponse(
            {"mesaje": data, "count": len(data), "pending_count": pending_count},
            encoder=DjangoJSONEncoder,
        )

    # POST — adaugă mesaj nou
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "Payload JSON invalid"}, status=400)

    autor_nume = (payload.get("autor_nume") or "").strip()[:255]
    mesaj = (payload.get("mesaj") or "").strip()[:500]

    if not autor_nume:
        return JsonResponse({"error": "Numele este obligatoriu."}, status=400)
    if not mesaj:
        return JsonResponse({"error": "Mesajul nu poate fi gol."}, status=400)

    msg = GuestbookMessage.objects.create(
        invitation=invitation,
        autor_nume=autor_nume,
        autor_email=(payload.get("autor_email") or "").strip()[:254],
        mesaj=mesaj,
        approved=False,
    )
    return JsonResponse({"ok": True, "id": msg.id})


@login_required
@require_POST
def galerie_guestbook_modereaza_api(request, slug_or_id: str, mesaj_pk: int):
    """Organizatorul aprobă sau șterge un mesaj din guestbook."""
    invitation = _resolve_invitation(slug_or_id)
    if not invitation:
        return JsonResponse({"error": "Invitatia nu a fost gasita"}, status=404)

    if not (request.user.is_staff or invitation.owner_id == request.user.id):
        return JsonResponse({"error": "Nu ai voie sa faci aceasta actiune"}, status=403)

    try:
        msg = GuestbookMessage.objects.get(pk=mesaj_pk, invitation=invitation)
    except GuestbookMessage.DoesNotExist:
        return JsonResponse({"error": "Mesajul nu a fost gasit."}, status=404)

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "Payload JSON invalid"}, status=400)

    action = (payload.get("action") or "").strip().lower()
    if action == "approve":
        msg.approved = True
        msg.save(update_fields=["approved"])
        return JsonResponse({"ok": True, "status": "approved"})
    elif action == "delete":
        msg.delete()
        return JsonResponse({"ok": True, "status": "deleted"})
    return JsonResponse({"error": "Actiune invalida. Foloseste 'approve' sau 'delete'."}, status=400)


# ---------------------------------------------------------------------------
# 4.6 Guestbook — print / PDF
# ---------------------------------------------------------------------------

@login_required
@require_GET
def galerie_guestbook_print(request, pk):
    """Pagină printabilă a guestbook-ului (organizator → File → Print → Save as PDF)."""
    try:
        invitation = Invitatie.objects.get(pk=pk)
    except Invitatie.DoesNotExist:
        from django.http import Http404
        raise Http404 from None

    if not (request.user.is_staff or invitation.owner_id == request.user.id):
        from django.http import Http404
        raise Http404

    blocat = lipseste(request, invitation, GALERIE)  # B12
    if blocat:
        return blocat

    mesaje = (
        GuestbookMessage.objects.filter(invitation=invitation, approved=True)
        .order_by("created_at")
    )
    context = {
        "invitation": invitation,
        "mesaje": mesaje,
        "total": mesaje.count(),
    }
    return render(request, "utilizator/guestbook_print.html", context)
