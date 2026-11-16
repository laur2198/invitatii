"""Descărcarea galeriei ca arhivă ZIP (organizator și invitați)."""
import io
import logging
import zipfile

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.utils.text import slugify
from django.views.decorators.http import require_GET

from core.models import GalleryMedia, Invitatie
from core.services import galerie_cod
from core.services.pachete import GALERIE
from core.services.publicare import galerie_vizibila
from core.views.pachet_necesar import lipseste

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# 4.8 Download ZIP
# ---------------------------------------------------------------------------

@login_required
@require_GET
def galerie_download_zip_owner(request, pk):
    """Organizatorul descarcă toate pozele aprobate ale evenimentului ca ZIP."""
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

    media_qs = (
        GalleryMedia.objects.filter(invitation=invitation, approved=True)
        .order_by("created_at")
    )

    slug = invitation.link_personalizat or str(invitation.id)
    filename = f"galerie-{slug}.zip"

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for media in media_qs:
            try:
                ext = (
                    media.original_name.rsplit(".", 1)[-1].lower()
                    if "." in media.original_name
                    else "jpg"
                )
                uploader = (media.uploader_name or "invitat").replace(" ", "_")[:30]
                ts = media.created_at.strftime("%Y%m%d_%H%M%S")
                arc_name = f"{ts}_{uploader}_{media.pk}.{ext}"
                with media.file.open("rb") as f:
                    zf.writestr(arc_name, f.read())
            except (OSError, ValueError):  # fișier lipsă / ilizibil — arhiva continuă fără el
                logger.warning("ZIP galerie: fișier sărit (media %s)", media.pk)
                continue
    buf.seek(0)

    response = HttpResponse(buf.read(), content_type="application/zip")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


@require_GET
def galerie_download_zip_guest(request, slug_or_id: str):
    """Invitatul descarcă propriile poze (identificat prin token) ca ZIP."""
    invitation = galerie_vizibila(request, slug_or_id)
    if not invitation:
        from django.http import Http404
        raise Http404

    # Tokenul din link (?token=), altfel cel din browser (B92: QR → cookie, RSVP → sesiune)
    din_link = (request.GET.get("token") or "").strip()
    candidati = [din_link] if din_link else galerie_cod.tokenuri_din_browser(request, invitation)
    if not candidati:
        return JsonResponse({"error": "Token lipsă."}, status=403)

    token_obj = galerie_cod.token_permis(invitation, candidati)
    if not token_obj:
        return JsonResponse({"error": "Token invalid sau acces revocat."}, status=403)

    # B61: „pozele mele” = fișierele încărcate cu acest token, nu cele cu același `uploader_name` (text liber).
    media_qs = GalleryMedia.objects.filter(
        invitation=invitation, approved=True, access_token=token_obj,
    ).order_by("created_at")

    if not media_qs.exists():
        return JsonResponse({"error": "Nu ai poze uploadate în această galerie."}, status=404)

    slug = invitation.link_personalizat or str(invitation.id)
    safe_name = (slugify(token_obj.guest_name) or "invitat")[:30]
    filename = f"pozele-mele-{slug}-{safe_name}.zip"

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for media in media_qs:
            try:
                ext = (
                    media.original_name.rsplit(".", 1)[-1].lower()
                    if "." in media.original_name
                    else "jpg"
                )
                ts = media.created_at.strftime("%Y%m%d_%H%M%S")
                arc_name = f"{ts}_{media.pk}.{ext}"
                with media.file.open("rb") as f:
                    zf.writestr(arc_name, f.read())
            except (OSError, ValueError):  # fișier lipsă / ilizibil — arhiva continuă fără el
                logger.warning("ZIP galerie: fișier sărit (media %s)", media.pk)
                continue
    buf.seek(0)

    response = HttpResponse(buf.read(), content_type="application/zip")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response
