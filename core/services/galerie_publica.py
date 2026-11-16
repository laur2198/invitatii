"""Servicii: pagina publică a galeriei — datele albumului, modul preview, endpoint-urile pentru JS."""
from types import SimpleNamespace

from django.urls import reverse

from . import galerie_cod, galerie_direct
from .galerie import _get_gallery_media_page
from .galerie_acces import _build_gallery_access_url, _gallery_session_key

VALORI_PREVIEW = {"1", "true", "da", "yes"}


def e_organizator(request, invitatie) -> bool:
    return request.user.is_authenticated and (invitatie.owner_id == request.user.id or request.user.is_staff)


def galerie_deblocata(request, invitatie) -> bool:
    """B58: galeria unei invitații cu parolă e vizibilă doar după deblocarea invitației (sau pentru organizator).
    B92: codul QR valid (sau tokenul primit prin el) ține loc de parolă, doar pentru galerie."""
    if not invitatie.access_password or e_organizator(request, invitatie):
        return True
    if request.session.get(f"inv_access_{invitatie.id}", False) or galerie_cod.are_cod_in_sesiune(request, invitatie):
        return True
    return galerie_cod.token_permis(invitatie, galerie_cod.tokenuri_din_browser(request, invitatie)) is not None


def e_preview(request, invitatie) -> bool:
    """?preview=… are efect doar pentru proprietar sau staff."""
    cerut = (request.GET.get("preview") or "").lower() in VALORI_PREVIEW
    if not (cerut and request.user.is_authenticated):
        return False
    return invitatie.owner_id == request.user.id or request.user.is_staff


def _coperta(invitatie, elemente) -> str:
    if invitatie.imagine_coperta:
        return invitatie.imagine_coperta.url
    return elemente[0]["url_web"] if elemente else ""


def _data_eveniment(invitatie) -> dict:
    data = invitatie.data_nunti
    if not data:
        return {"event_date": "", "event_date_display": ""}
    return {"event_date": data.isoformat(), "event_date_display": data.strftime("%d.%m.%Y")}


def _vizibilitate(invitatie) -> dict:
    if invitatie.link_personalizat:
        return {"visibility": "link", "visibility_label": "Privat - acces prin link"}
    return {"visibility": "private", "visibility_label": "Privat"}


def _mesaj_invitati(invitatie) -> dict:
    mesaj = invitatie.gallery_guest_message or invitatie.gand_miri or invitatie.intro_miri or ""
    return {"guest_message": mesaj, "guest_message_variant": "important" if mesaj else "default"}


def _album(invitatie, slug_public, elemente, total, are_media, preview) -> dict:
    return {
        "id": str(invitatie.id),
        "slug_public": slug_public,
        "title": str(invitatie),
        **_data_eveniment(invitatie),
        "location": invitatie.locatie_eveniment or invitatie.oras or "",
        "cover_url": _coperta(invitatie, elemente),
        **_vizibilitate(invitatie),
        **_mesaj_invitati(invitatie),
        "allow_guest_upload": preview,
        "allow_message_edit": preview,
        "can_edit_message": preview,
        "media_count": total,
        "has_gallery_media": are_media,
        "gallery_auto_approve": invitatie.gallery_auto_approve,
    }


def _endpointuri(slug_public, preview) -> dict:
    def url(nume):
        return reverse(nume, kwargs={"slug_or_id": slug_public})
    return {
        "message_endpoint": url("galerie_publica_message_api") if preview else "",
        "upload_endpoint": url("galerie_publica_upload_api") if preview else "",
        "access_endpoint": url("galerie_publica_access_api"),
        "media_endpoint": url("galerie_publica_media_api"),
        "guest_upload_endpoint": url("galerie_publica_guest_upload"),
        "join_endpoint": url("galerie_publica_intra"),
        "guestbook_endpoint": url("galerie_guestbook"),
        "cerere_stergere_endpoint": url("galerie_cerere_stergere"),
        # S8: upload direct în R2 (doar când zona privată e pe S3/R2; altfel JS-ul urcă prin server)
        "upload_direct_endpoint": url("galerie_upload_direct_init") if galerie_direct.activ() else "",
    }


def context_galerie_publica(request, invitatie) -> dict:
    preview = e_preview(request, invitatie)
    slug_public = invitatie.link_personalizat or str(invitatie.id)
    elemente, are_urmatoare, total, are_media = _get_gallery_media_page(invitatie, page=1)
    album = _album(invitatie, slug_public, elemente, total, are_media, preview)
    token = request.session.get(_gallery_session_key(invitatie.id), "")
    return {
        "album": SimpleNamespace(**album),
        "album_json": album,
        "media_json": elemente,
        "initial_page": 1 if elemente else 0,
        "initial_has_next": are_urmatoare,
        "preview_mode": preview,
        "gallery_access_url": _build_gallery_access_url(request, invitatie, slug_public, token) if token else "",
        **_endpointuri(slug_public, preview),
    }
