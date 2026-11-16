"""Galeria în dashboard-ul organizatorului: listă, cod QR, statistici."""
import io

import qrcode
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum
from django.http import HttpResponse
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_GET

from core.models import CerereStergere, GalleryMedia, GuestbookMessage, Invitatie
from core.services import galerie_cod
from core.services.acces import _get_selected_event
from core.services.galerie import _gather_invitation_media
from core.services.pachete import GALERIE
from core.views.pachet_necesar import lipseste


@login_required
def galerie_foto_viewer(request):
    current_invitation, invitatii, _ = _get_selected_event(request)
    invitatii = invitatii.select_related("owner").order_by("-created_at")
    if current_invitation:
        blocat = lipseste(request, current_invitation, GALERIE)  # B12: galeria e în Premium / add-on
        if blocat:
            return blocat

    # Daca e selectata o invitatie specifica, afisam doar albumul ei
    invitations_to_show = (
        [current_invitation] if current_invitation else list(invitatii)
    )

    albums = []
    media_items = []
    for invitatie in invitations_to_show:
        assets = _gather_invitation_media(invitatie)
        if assets:
            slug_public = invitatie.link_personalizat or str(invitatie.id)
            public_url = reverse("galerie_publica", kwargs={"slug_or_id": slug_public})
            albums.append(
                {
                    "id": str(invitatie.id),
                    "title": str(invitatie),
                    "count": len(assets),
                    "created_at": invitatie.created_at,
                    "public_url": public_url,
                    "preview_url": f"{public_url}?preview=1",
                    "edit_url": f"{reverse('edit')}?inv={invitatie.id}",
                    "stats_url": reverse("galerie_statistici", kwargs={"pk": str(invitatie.id)}),
                }
            )
            for asset in assets:
                media_items.append(
                    {
                        "invitation": str(invitatie),
                        "invitation_id": str(invitatie.id),
                        "url": asset["url"],
                        "label": asset["label"],
                        "type": "photo",
                    }
                )

    context = {
        "sidebar_active": "galerie_foto",
        "albums": albums,
        "media_items": media_items,
        "invitatii": invitatii,
        "current_invitation": current_invitation,
        "total_albums": len(albums),
        "total_media": len(media_items),
    }
    return render(request, "utilizator/galerie_foto.html", context)


# ---------------------------------------------------------------------------
# 4.9 QR Code
# ---------------------------------------------------------------------------

@login_required
@require_GET
def galerie_qr_view(request, pk):
    """Generează QR code PNG pentru galeria publică a unui eveniment."""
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

    slug_public = invitation.link_personalizat or str(invitation.id)
    gallery_url = galerie_cod.link_qr(request, invitation)  # B92: cu codul de acces, nu doar adresa galeriei

    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(gallery_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#172a1e", back_color="#fbf9f4")

    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)

    filename = f"qr-galerie-{slug_public}.png"
    response = HttpResponse(buffer.read(), content_type="image/png")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


# ---------------------------------------------------------------------------
# 4.10 Statistici galerie
# ---------------------------------------------------------------------------

@login_required
@require_GET
def galerie_statistici_view(request, pk):
    """Pagina de statistici live pentru galeria unui eveniment."""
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

    media_qs = GalleryMedia.objects.filter(invitation=invitation)
    total_media = media_qs.count()
    total_poze = media_qs.filter(media_type=GalleryMedia.TYPE_PHOTO).count()
    total_video = media_qs.filter(media_type=GalleryMedia.TYPE_VIDEO).count()
    total_pending = media_qs.filter(approved=False).count()
    total_approved = media_qs.filter(approved=True).count()

    # Contribuitori unici (după uploader_name, ignorând goale)
    contributori = (
        media_qs.filter(approved=True)
        .exclude(uploader_name="")
        .values("uploader_name")
        .annotate(cnt=Count("id"))
        .order_by("-cnt")
    )
    total_contributori = contributori.count()
    top_contributor = contributori.first()

    # Storage total (bytes)
    storage_bytes = media_qs.aggregate(total=Sum("size"))["total"] or 0
    storage_mb = round(storage_bytes / (1024 * 1024), 2)

    # Guestbook
    guestbook_qs = GuestbookMessage.objects.filter(invitation=invitation)
    total_mesaje_aprobate = guestbook_qs.filter(approved=True).count()
    total_mesaje_pending = guestbook_qs.filter(approved=False).count()

    # Cereri ștergere
    cereri_pending = CerereStergere.objects.filter(
        item_galerie__invitation=invitation, status=CerereStergere.STATUS_PENDING
    ).count()

    slug_public = invitation.link_personalizat or str(invitation.id)
    qr_url = reverse("galerie_qr", kwargs={"pk": str(invitation.id)})
    gallery_public_url = request.build_absolute_uri(
        reverse("galerie_publica", kwargs={"slug_or_id": slug_public})
    )

    context = {
        "sidebar_active": "galerie_foto",
        "invitation": invitation,
        "total_media": total_media,
        "total_poze": total_poze,
        "total_video": total_video,
        "total_pending": total_pending,
        "total_approved": total_approved,
        "total_contributori": total_contributori,
        "top_contributor": top_contributor,
        "storage_mb": storage_mb,
        "total_mesaje_aprobate": total_mesaje_aprobate,
        "total_mesaje_pending": total_mesaje_pending,
        "cereri_pending": cereri_pending,
        "qr_url": qr_url,
        "gallery_public_url": gallery_public_url,
        "gallery_auto_approve": invitation.gallery_auto_approve,
        "incarcari_oprite": invitation.galerie_incarcari_oprite,
        "slug_public": slug_public,
        "pending_items": list(
            media_qs.filter(approved=False).order_by("created_at")[:20].values(
                "id", "original_name", "uploader_name", "media_type", "created_at"
            )
        ),
    }
    return render(request, "utilizator/statistici_galerie.html", context)
