"""View-uri fără rută și fișiere peste limita de linii (vezi CLAUDE.md → Limite)."""
import importlib
import inspect
import pkgutil
from pathlib import Path

from django.views import View

from .analiza_cod import cale_relativa, colecteaza
from .statice import colecteaza_statice

LIMITE = {".py": 300, ".html": 250}
DIRECTOARE_COD = ("core", "proiect")


def _e_view(obj):
    if inspect.isclass(obj):
        return issubclass(obj, View)
    if inspect.isfunction(obj):
        parametri = list(inspect.signature(inspect.unwrap(obj)).parameters)
        return bool(parametri) and parametri[0] == "request"
    return False


def view_uri_fara_ruta(rute, base_dir):
    """View-uri publice din core/views/* la care nu duce nicio rută (candidați de cod mort)."""
    tinte = {r.tinta for r in rute}
    pachet = importlib.import_module("core.views")
    rezultat = []
    # walk_packages: include și sub-pachetele (ex. core/views/galerie/)
    for info in pkgutil.walk_packages(pachet.__path__, prefix="core.views."):
        modul = importlib.import_module(info.name)
        for nume, obj in vars(modul).items():
            if nume.startswith("_") or getattr(obj, "__module__", None) != modul.__name__:
                continue
            if not _e_view(obj):
                continue
            tinta = obj if inspect.isclass(obj) else inspect.unwrap(obj)
            if tinta in tinte:
                continue
            _, linie = colecteaza(tinta)
            cale = cale_relativa(inspect.getsourcefile(tinta), base_dir)
            rezultat.append(f"`{nume}` — {cale}:{linie}")
    return sorted(rezultat)


def fisiere_peste_limita(base_dir):
    rezultat = []
    for director in DIRECTOARE_COD:
        for cale in Path(base_dir, director).rglob("*"):
            limita = LIMITE.get(cale.suffix)
            if not limita or not cale.is_file() or "migrations" in cale.parts:
                continue
            linii = len(cale.read_text(encoding="utf-8", errors="replace").splitlines())
            if linii > limita:
                rezultat.append((linii, cale_relativa(cale, base_dir), limita))
    return sorted(rezultat, key=lambda x: (-x[0], x[1]))


def statice_nereferite(base_dir):
    """Fișierele din core/static la care nu duce nimic (candidați de cod mort)."""
    return [f"core/static/{f.cale}" for f in colecteaza_statice(base_dir) if not f.referit_din]
