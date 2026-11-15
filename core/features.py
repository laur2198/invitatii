"""
Feature flags: funcțiile ascunse la lansare (vezi CLAUDE.md → „Funcții ascunse la lansare”).

Flag OFF = butoanele ascunse din UI (`{% if features.<nume> %}`) + rutele dau 404
(`@necesita_flag("<nume>")`). Codul rămâne — o funcție ascunsă NU e cod mort.

Valorile implicite sunt aici; pot fi suprascrise per mediu prin settings.FEATURE_FLAGS
(ex. pe staging), fără schimbare de cod.
"""
from functools import wraps

from django.conf import settings
from django.http import Http404

FLAGS_IMPLICITE = {
    # B13: exportul JPG/PDF cerea Playwright + Chromium pe server. După lansare:
    # export generat din șabloanele noi (vezi planul).
    "export_invitatie": False,
    # Funcții ascunse la lansare (CLAUDE.md) — reactivate după cerere reală.
    "playlist": False,
    "sondaje": False,
    "wishlist": False,
    "ecard": False,
    "etichete": False,
    "transport": False,
    "statistici_extinse": False,
    "dar_digital": False,
    # Șabloanele de botez / majorat / aniversare: ascunse din catalog (invitațiile
    # existente care le folosesc se afișează în continuare).
    "sabloane_alte_evenimente": False,
}

# Categoriile de șabloane controlate de flag-ul „sabloane_alte_evenimente”.
CATEGORII_ALTE_EVENIMENTE = ("botez", "majorat", "aniversare")


def activ(nume: str) -> bool:
    """True dacă funcția e activă. Un nume necunoscut e o greșeală de programare → KeyError."""
    if nume not in FLAGS_IMPLICITE:
        raise KeyError(f"Feature flag necunoscut: {nume!r} (adaugă-l în core/features.py)")
    return bool(getattr(settings, "FEATURE_FLAGS", {}).get(nume, FLAGS_IMPLICITE[nume]))


def toate() -> dict:
    """Starea tuturor flag-urilor (pentru template-uri)."""
    return {nume: activ(nume) for nume in FLAGS_IMPLICITE}


def necesita_flag(nume: str):
    """Decorator de view: 404 când funcția e oprită."""
    activ(nume)  # validează numele la import, nu la primul request

    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if not activ(nume):
                raise Http404("Funcție indisponibilă.")
            return view(request, *args, **kwargs)
        return wrapper
    return decorator


def rute_cu_flag(nume: str, rute: list) -> list:
    """Aplică @necesita_flag pe toate rutele unui grup din urls.py (404 când e oprit)."""
    decorator = necesita_flag(nume)
    for ruta in rute:
        ruta.callback = decorator(ruta.callback)
    return rute


def categorie_sablon_vizibila(categorie: str) -> bool:
    return categorie not in CATEGORII_ALTE_EVENIMENTE or activ("sabloane_alte_evenimente")
