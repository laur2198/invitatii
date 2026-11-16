"""Moderarea galeriei: aprobare, auto-aprobare, cereri de ștergere."""
import json

from django.contrib.auth.decorators import login_required
from django.core.serializers.json import DjangoJSONEncoder
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from core.models import CerereStergere, GalleryMedia
from core.services.acces import _resolve_invitation
from core.services.galerie import _serialize_gallery_media, sterge_media
from core.services.publicare import galerie_vizibila

# ---------------------------------------------------------------------------
# 4.4 Moderare — aprobare / respingere per item (owner only)
# ---------------------------------------------------------------------------

@login_required
@require_POST
def galerie_moderare_api(request, slug_or_id: str):
    """Aprobă sau respinge un item din galerie. Payload: {media_id, action: 'approve'|'reject'}"""
    invitation = _resolve_invitation(slug_or_id)
    if not invitation:
        return JsonResponse({"error": "Invitatia nu a fost gasita"}, status=404)

    if not (request.user.is_staff or invitation.owner_id == request.user.id):
        return JsonResponse({"error": "Nu ai voie sa faci aceasta actiune"}, status=403)

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "Payload JSON invalid"}, status=400)

    media_id = payload.get("media_id")
    action = (payload.get("action") or "").strip().lower()

    if action not in ("approve", "reject"):
        return JsonResponse({"error": "Actiune invalida. Foloseste 'approve' sau 'reject'."}, status=400)

    try:
        media = GalleryMedia.objects.get(id=media_id, invitation=invitation)
    except (GalleryMedia.DoesNotExist, ValueError):
        return JsonResponse({"error": "Item-ul nu a fost gasit."}, status=404)

    if action == "approve":
        media.approved = True
        media.save(update_fields=["approved"])
        from core.models import ActivityLog
        from core.services.activitate import log_activity
        log_activity(invitation, request.user, ActivityLog.ACTION_PHOTO_APPROVED,
                     f"Aprobat: {media.original_name or str(media.id)}")
        return JsonResponse({"ok": True, "status": "approved", "id": str(media.id)})
    else:
        from core.models import ActivityLog
        from core.services.activitate import log_activity
        log_activity(invitation, request.user, ActivityLog.ACTION_PHOTO_REJECTED,
                     f"Respins: {media.original_name or str(media_id)}")
        sterge_media(media)  # B95: și fișierul din stocare, nu doar rândul
        return JsonResponse({"ok": True, "status": "deleted", "id": str(media_id)})


@login_required
@require_POST
def galerie_auto_approve_api(request, slug_or_id: str):
    """Toggle auto-aprobare galerie. Payload: {enabled: true|false}"""
    invitation = _resolve_invitation(slug_or_id)
    if not invitation:
        return JsonResponse({"error": "Invitatia nu a fost gasita"}, status=404)

    if not (request.user.is_staff or invitation.owner_id == request.user.id):
        return JsonResponse({"error": "Nu ai voie sa faci aceasta actiune"}, status=403)

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "Payload JSON invalid"}, status=400)

    enabled = bool(payload.get("enabled", False))
    invitation.gallery_auto_approve = enabled
    invitation.save(update_fields=["gallery_auto_approve"])
    return JsonResponse({"ok": True, "gallery_auto_approve": enabled})


@login_required
@require_GET
def galerie_pending_api(request, slug_or_id: str):
    """Returnează itemele în așteptare (pending) pentru organizator."""
    invitation = _resolve_invitation(slug_or_id)
    if not invitation:
        return JsonResponse({"error": "Invitatia nu a fost gasita"}, status=404)

    if not (request.user.is_staff or invitation.owner_id == request.user.id):
        return JsonResponse({"error": "Nu ai voie sa faci aceasta actiune"}, status=403)

    pending_qs = GalleryMedia.objects.filter(invitation=invitation, approved=False).order_by("created_at")
    items = [_serialize_gallery_media(m, invitation) for m in pending_qs]
    return JsonResponse(
        {"items": items, "count": len(items)},
        encoder=DjangoJSONEncoder,
    )


# ---------------------------------------------------------------------------
# 4.5 Cerere ștergere
# ---------------------------------------------------------------------------

@require_POST
def galerie_cerere_stergere_api(request, slug_or_id: str):
    """Invitatul creează o cerere de ștergere pentru un item."""
    invitation = galerie_vizibila(request, slug_or_id)
    if not invitation:
        return JsonResponse({"error": "Invitatia nu a fost gasita"}, status=404)

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "Payload JSON invalid"}, status=400)

    media_id = payload.get("media_id")
    try:
        media = GalleryMedia.objects.get(id=media_id, invitation=invitation, approved=True)
    except (GalleryMedia.DoesNotExist, ValueError):
        return JsonResponse({"error": "Item-ul nu a fost gasit."}, status=404)

    solicitat_de_nume = (payload.get("nume") or "").strip()[:100]
    if not solicitat_de_nume:
        return JsonResponse({"error": "Numele solicitantului este obligatoriu."}, status=400)

    motiv_cod = (payload.get("motiv_cod") or CerereStergere.MOTIV_ALTUL).strip()
    if motiv_cod not in dict(CerereStergere.MOTIV_CHOICES):
        motiv_cod = CerereStergere.MOTIV_ALTUL

    cerere = CerereStergere.objects.create(
        item_galerie=media,
        solicitat_de_nume=solicitat_de_nume,
        solicitat_de_email=(payload.get("email") or "").strip()[:254],
        motiv_cod=motiv_cod,
        motiv_text=(payload.get("motiv_text") or "").strip()[:500],
    )
    return JsonResponse({"ok": True, "cerere_id": cerere.id})


@login_required
@require_POST
def galerie_cerere_stergere_procesa_api(request, slug_or_id: str, cerere_pk: int):
    """Organizatorul aprobă sau respinge o cerere de ștergere."""
    invitation = _resolve_invitation(slug_or_id)
    if not invitation:
        return JsonResponse({"error": "Invitatia nu a fost gasita"}, status=404)

    if not (request.user.is_staff or invitation.owner_id == request.user.id):
        return JsonResponse({"error": "Nu ai voie sa faci aceasta actiune"}, status=403)

    try:
        cerere = CerereStergere.objects.get(
            pk=cerere_pk, item_galerie__invitation=invitation, status=CerereStergere.STATUS_PENDING
        )
    except CerereStergere.DoesNotExist:
        return JsonResponse({"error": "Cererea nu a fost gasita."}, status=404)

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "Payload JSON invalid"}, status=400)

    action = (payload.get("action") or "").strip().lower()
    if action not in ("approve", "reject"):
        return JsonResponse({"error": "Actiune invalida."}, status=400)

    now = timezone.now()
    cerere.data_decizie = now
    cerere.mesaj_organizator = (payload.get("mesaj") or "").strip()[:500]

    if action == "approve":
        cerere.status = CerereStergere.STATUS_APPROVED
        cerere.save(update_fields=["status", "data_decizie", "mesaj_organizator"])
        sterge_media(cerere.item_galerie)  # B95: poza pentru care s-a cerut ștergerea dispare și din stocare
        return JsonResponse({"ok": True, "status": "approved", "item_sters": True})
    else:
        cerere.status = CerereStergere.STATUS_REJECTED
        cerere.save(update_fields=["status", "data_decizie", "mesaj_organizator"])
        return JsonResponse({"ok": True, "status": "rejected", "item_sters": False})


@login_required
@require_GET
def galerie_cereri_stergere_list_api(request, slug_or_id: str):
    """Listează cererile de ștergere pending pentru un eveniment."""
    invitation = _resolve_invitation(slug_or_id)
    if not invitation:
        return JsonResponse({"error": "Invitatia nu a fost gasita"}, status=404)

    if not (request.user.is_staff or invitation.owner_id == request.user.id):
        return JsonResponse({"error": "Nu ai voie sa faci aceasta actiune"}, status=403)

    cereri = CerereStergere.objects.filter(
        item_galerie__invitation=invitation
    ).select_related("item_galerie").order_by("-data_cerere")

    status_filter = request.GET.get("status")
    if status_filter in (CerereStergere.STATUS_PENDING, CerereStergere.STATUS_APPROVED, CerereStergere.STATUS_REJECTED):
        cereri = cereri.filter(status=status_filter)

    data = [
        {
            "id": c.id,
            "media_id": str(c.item_galerie_id),
            "media_url": c.item_galerie.file.url if c.item_galerie.file else "",
            "solicitat_de_nume": c.solicitat_de_nume,
            "motiv_cod": c.motiv_cod,
            "motiv_text": c.motiv_text,
            "status": c.status,
            "data_cerere": c.data_cerere.isoformat(),
        }
        for c in cereri
    ]
    return JsonResponse(
        {"cereri": data, "count": len(data)},
        encoder=DjangoJSONEncoder,
    )
