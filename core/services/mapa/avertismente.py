"""View-uri fără rută și fișiere peste limita de linii (vezi CLAUDE.md → Limite)."""
import importlib
import inspect
import pkgutil
import re
from pathlib import Path

from django.views import View

from .analiza_cod import cale_relativa, colecteaza

LIMITE = {".py": 300, ".html": 250}
DIRECTOARE_COD = ("core", "proiect")
EXTENSII_TEXT = {".py", ".html", ".txt", ".js", ".css", ".json", ".xml"}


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
    """
    Fișiere din core/static la care nu duce nimic. Conservator: un fișier contează ca
    folosit dacă apare oriunde în cod (template, Python, JS, CSS, JSON) calea lui
    relativă SAU doar numele lui (ex. url("hero.jpg") dintr-un CSS).
    """
    radacina_statice = Path(base_dir, "core", "static")
    statice = sorted(c for c in radacina_statice.rglob("*") if c.is_file())
    texte = {}
    for director in DIRECTOARE_COD:
        for cale in Path(base_dir, director).rglob("*"):
            if cale.is_file() and cale.suffix in EXTENSII_TEXT \
                    and not {"migrations", "mapa"} & set(cale.parts):
                texte[cale] = cale.read_text(encoding="utf-8", errors="replace")
    rezultat = []
    for fisier in statice:
        relativ = fisier.relative_to(radacina_statice).as_posix()
        # numele trebuie să fie cuvânt întreg: „dashboard.css” nu e găsit în „base_dashboard.css”
        dupa_nume = re.compile(r"(?<![\w-])" + re.escape(fisier.name))
        if not any(
            (relativ in text or dupa_nume.search(text))
            for cale, text in texte.items() if cale != fisier
        ):
            rezultat.append(f"core/static/{relativ}")
    return rezultat
