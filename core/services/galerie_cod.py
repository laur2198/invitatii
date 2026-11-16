"""Servicii: codul QR al galeriei (B92) — intrarea invitaților de la nuntă, fără RSVP.

- Codul (192 de biți, aleator) e diferit de parola invitației. QR-ul duce la
  `/galerie-publica/<slug>/?cod=<cod>`; se creează la prima generare a QR-ului.
- Cod valid → sesiunea reține amprenta codului (nu codul), iar pagina se redirecționează fără `?cod`
  (codul nu rămâne în istoric și nu pleacă în Referer). Codul ține loc și de parola invitației, doar
  pentru galerie (`galerie_publica.galerie_deblocata`).
- Invitatul își scrie numele → primește un token propriu (`GalleryAccessToken`), într-un cookie HttpOnly.
  Identitatea e tokenul, nu numele (B60/B61): „pozele mele” și ZIP-ul merg pe token.
- Regenerarea codului: QR-ul vechi nu mai merge; tokenurile deja emise rămân valide.
- Codul și tokenurile sunt mascate în loguri și în Sentry (`proiect/ascundere.py`).
"""
import hashlib
import hmac
import secrets

from django.conf import settings
from django.urls import reverse

from core.models import GalleryAccessToken, Invitatie

from .galerie_acces import _gallery_session_key, _generate_gallery_token

COOKIE_PREFIX = "fg_"
COOKIE_CALE = "/galerie-publica/"
COOKIE_DURATA = 400 * 24 * 3600  # maximul acceptat de Chrome; acoperă cele 12 luni de păstrare a galeriei
SESIUNE_COD = "galerie_cod_{}"
MESAJ_COD_INVALID = ("Codul QR nu mai este valid. Cereți mirilor codul nou sau deschideți galeria "
                     "din linkul primit la confirmare.")
MESAJ_INCARCARI_OPRITE = "Organizatorii au oprit încărcările. Galeria rămâne deschisă pentru vizualizare."


def genereaza_cod() -> str:
    return secrets.token_urlsafe(24)  # 24 de octeți = 192 de biți


def cod_galerie(invitatie: Invitatie) -> str:
    """Codul curent; îl creează la prima cerere. Update condiționat: două cereri simultane nu produc
    două coduri (QR-ul descărcat primul ar fi rămas invalid)."""
    if not invitatie.galerie_cod:
        Invitatie.objects.filter(pk=invitatie.pk, galerie_cod="").update(galerie_cod=genereaza_cod())
        invitatie.refresh_from_db(fields=["galerie_cod"])
    return invitatie.galerie_cod


def regenereaza(invitatie: Invitatie) -> None:
    invitatie.galerie_cod = genereaza_cod()
    invitatie.save(update_fields=["galerie_cod"])


def link_qr(request, invitatie: Invitatie) -> str:
    slug = invitatie.link_personalizat or str(invitatie.id)
    url = request.build_absolute_uri(reverse("galerie_publica", kwargs={"slug_or_id": slug}))
    return f"{url}?cod={cod_galerie(invitatie)}"


def _egale(a: str, b: str) -> bool:
    return bool(a and b) and hmac.compare_digest(a.encode(), b.encode())


def _amprenta(cod: str) -> str:
    return hashlib.sha256(cod.encode()).hexdigest()


def cod_valid(invitatie: Invitatie, cod: str) -> bool:
    return _egale(invitatie.galerie_cod, (cod or "").strip())


def retine_cod(request, invitatie: Invitatie) -> None:
    request.session[SESIUNE_COD.format(invitatie.id)] = _amprenta(invitatie.galerie_cod)


def are_cod_in_sesiune(request, invitatie: Invitatie) -> bool:
    """Browserul a intrat cu codul CURENT (după regenerare, amprenta veche nu mai e valabilă)."""
    if not invitatie.galerie_cod:
        return False
    return _egale(request.session.get(SESIUNE_COD.format(invitatie.id), ""), _amprenta(invitatie.galerie_cod))


def nume_cookie(invitatie: Invitatie) -> str:
    return f"{COOKIE_PREFIX}{invitatie.pk.hex}"


def tokenuri_din_browser(request, invitatie: Invitatie) -> list[str]:
    """Tokenurile pe care le are browserul: cel primit prin QR (cookie), apoi cel de la RSVP (sesiune)."""
    candidati = [request.COOKIES.get(nume_cookie(invitatie), ""),
                 request.session.get(_gallery_session_key(invitatie.id), "")]
    return [t for t in candidati if t]


def token_permis(invitatie: Invitatie, candidati) -> GalleryAccessToken | None:
    """Primul token valid (ALLOWED) al invitației, în ordinea candidaților."""
    for valoare in candidati:
        token = GalleryAccessToken.objects.filter(
            invitation=invitatie, token=valoare, status=GalleryAccessToken.STATUS_ALLOWED).first()
        if token:
            return token
    return None


def intra_cu_numele(request, invitatie: Invitatie, nume: str) -> GalleryAccessToken:
    """Tokenul invitatului intrat prin QR: refolosește tokenul din cookie (reîncercări, alt nume),
    altfel creează unul nou. Nelegat de RSVP."""
    existent = token_permis(invitatie, [request.COOKIES.get(nume_cookie(invitatie), "")])
    if existent:
        existent.guest_name = nume
        existent.save(update_fields=["guest_name", "updated_at"])
        return existent
    return GalleryAccessToken.objects.create(
        invitation=invitatie, token=_generate_gallery_token(), guest_name=nume,
        status=GalleryAccessToken.STATUS_ALLOWED, allow_upload=True,
    )


def seteaza_cookie(response, invitatie: Invitatie, token: GalleryAccessToken) -> None:
    response.set_cookie(
        nume_cookie(invitatie), token.token, max_age=COOKIE_DURATA, path=COOKIE_CALE, httponly=True,
        secure=getattr(settings, "SESSION_COOKIE_SECURE", False), samesite="Lax",
    )


def poate_incarca(invitatie: Invitatie, token: GalleryAccessToken | None) -> bool:
    return bool(token and token.allow_upload and not invitatie.galerie_incarcari_oprite)
