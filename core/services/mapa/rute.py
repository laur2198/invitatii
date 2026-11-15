"""Parcurgerea tuturor rutelor (fără admin-ul Django) și analiza view-ului fiecăreia."""
from dataclasses import dataclass

from django.urls import URLPattern, URLResolver, get_resolver

from .analiza_cod import InfoCod, analizeaza_view, tinta_view
from .functionalitati import functionalitate_pentru

NAMESPACE_EXCLUSE = {"admin"}
# Rute care există doar în dezvoltare (DEBUG): ar face harta dependentă de .env.
VIEW_URI_DEZVOLTARE = {"django.views.static.serve"}


@dataclass
class Ruta:
    url: str
    nume: str
    modul: str
    tinta: object
    info: InfoCod

    @property
    def cheie_functionalitate(self):
        return functionalitate_pentru(self.modul, self.url)


def _text_pattern(pattern) -> str:
    text = str(pattern)
    return text.removeprefix("^").removesuffix("$").replace("\\Z", "")


def _parcurge(patterns, prefix, namespace):
    for p in patterns:
        if isinstance(p, URLResolver):
            if p.namespace in NAMESPACE_EXCLUSE:
                continue
            ns = f"{namespace}{p.namespace}:" if p.namespace else namespace
            yield from _parcurge(p.url_patterns, prefix + _text_pattern(p.pattern), ns)
        elif isinstance(p, URLPattern):
            nume = f"{namespace}{p.name}" if p.name else ""
            yield "/" + prefix + _text_pattern(p.pattern), nume, p.callback


def colecteaza_rute(base_dir):
    """Lista de Ruta, sortată după URL și nume (output determinist)."""
    rute = []
    for url, nume, callback in _parcurge(get_resolver().url_patterns, "", ""):
        tinta = tinta_view(callback)
        if f"{tinta.__module__}.{tinta.__name__}" in VIEW_URI_DEZVOLTARE:
            continue
        rute.append(Ruta(
            url=url,
            nume=nume,
            modul=tinta.__module__,
            tinta=tinta,
            info=analizeaza_view(callback, base_dir),
        ))
    return sorted(rute, key=lambda r: (r.url, r.nume))
