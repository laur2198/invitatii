"""
Analiză statică (AST) a unui view: unde e definit, ce template-uri randează,
ce modele, formulare și servicii folosește. Nu execută codul view-ului.
"""
import ast
import importlib
import inspect
import sys
import textwrap
from dataclasses import dataclass, field
from pathlib import Path

from django.db import models
from django.forms.forms import BaseForm

# Modulele considerate „servicii” (logica de business).
MODULE_SERVICII = (
    "core.services", "core.notificari", "core.emails", "core.utils",
)

EXTENSII_SABLON = (".html", ".txt")


@dataclass
class InfoCod:
    locatie: str = ""
    sabloane: set = field(default_factory=set)
    modele: set = field(default_factory=set)
    formulare: set = field(default_factory=set)
    servicii: set = field(default_factory=set)


def e_nume_sablon(text: str) -> bool:
    if any(c in text for c in ' "=*?\n') or text.startswith(("http", "/", ".", "{")):
        return False
    # „modele/{…}” = cale dinamică de template (f-string fără extensie la final)
    return text.endswith(EXTENSII_SABLON) or (text.endswith("{…}") and "/" in text)


def cale_relativa(path, base_dir):
    """Calea față de rădăcina proiectului sau None dacă fișierul e într-un pachet extern."""
    try:
        return Path(path).resolve().relative_to(Path(base_dir).resolve()).as_posix()
    except (ValueError, TypeError):
        return None


class Colector(ast.NodeVisitor):
    """Strânge șiruri care arată a template, nume folosite și importuri locale."""

    def __init__(self):
        self.sabloane = {}      # nume → prima linie unde apare
        self.nume = set()
        self.importuri = {}     # alias → (modul, nume, nivel)
        self.atribute = set()   # (nume, atribut) pentru `modul.functie` (ex. csv_sigur.writer)

    def _adauga_sablon(self, text, linie):
        if e_nume_sablon(text):
            self.sabloane.setdefault(text, linie)

    def visit_Constant(self, node):
        if isinstance(node.value, str):
            self._adauga_sablon(node.value, node.lineno)

    def visit_JoinedStr(self, node):
        # f"modele/{x}" → "modele/{…}". Nu coborâm în valori: un fallback ca
        # f"{inv.sablon or 'a.html'}" nu e calea template-ului randat.
        text = "".join(
            str(v.value) if isinstance(v, ast.Constant) else "{…}" for v in node.values
        )
        self._adauga_sablon(text, node.lineno)
        for valoare in node.values:
            if isinstance(valoare, ast.FormattedValue):
                for sub in ast.walk(valoare.value):
                    if isinstance(sub, ast.Name):
                        self.nume.add(sub.id)

    def visit_Name(self, node):
        self.nume.add(node.id)

    def visit_Attribute(self, node):
        if isinstance(node.value, ast.Name):
            self.atribute.add((node.value.id, node.attr))
        self.generic_visit(node)

    def visit_ImportFrom(self, node):
        for alias in node.names:
            self.importuri[alias.asname or alias.name] = (node.module or "", alias.name, node.level)


def colecteaza(obj):
    """(Colector, linia `def`/`class` în fișier) pentru o funcție sau clasă."""
    linii, start = inspect.getsourcelines(obj)
    arbore = ast.parse(textwrap.dedent("".join(linii)))
    colector = Colector()
    colector.visit(arbore)
    return colector, start + arbore.body[0].lineno - 1


def _rezolva(nume, spatiu_global, importuri, pachet):
    if nume in importuri:
        modul, atribut, nivel = importuri[nume]
        try:
            mod = importlib.import_module("." * nivel + modul, pachet) if nivel else \
                importlib.import_module(modul)
            return getattr(mod, atribut, None)
        except Exception:  # noqa: BLE001 — importul unui modul arbitrar poate ridica orice; intrarea e sărită
            return None
    return spatiu_global.get(nume)


ADANCIME_SERVICII = 4  # cât de adânc urmărim apelurile între servicii


def _obiecte_folosite(colector, spatiu_global, pachet):
    """Obiectele la care se referă codul: nume simple și `modul.functie` când `modul` e un modul de servicii
    (ex. `from core.services import csv_sigur` + `csv_sigur.writer(...)`)."""
    for nume in colector.nume | set(colector.importuri):
        yield _rezolva(nume, spatiu_global, colector.importuri, pachet)
    for nume, atribut in sorted(colector.atribute):
        modul = _rezolva(nume, spatiu_global, colector.importuri, pachet)
        if inspect.ismodule(modul) and modul.__name__.startswith(MODULE_SERVICII):
            yield getattr(modul, atribut, None)


def _clasifica(info, colector, spatiu_global, pachet, *, directe=True, vizitate=None, adancime=0):
    """Modele, formulare și servicii folosite. Serviciile apelate sunt urmărite recursiv:
    template-urile și modelele lor se adaugă la view; coloana „Servicii” = doar apelurile directe."""
    vizitate = vizitate if vizitate is not None else set()
    for obj in _obiecte_folosite(colector, spatiu_global, pachet):
        if inspect.isclass(obj) and issubclass(obj, models.Model) and not obj._meta.abstract:
            info.modele.add(obj.__name__)
        elif inspect.isclass(obj) and issubclass(obj, BaseForm) and directe:
            info.formulare.add(obj.__name__)
        elif inspect.isfunction(obj) and obj.__module__.startswith(MODULE_SERVICII):
            if directe:
                info.servicii.add(f"{obj.__module__.removeprefix('core.')}.{obj.__name__}")
            if obj not in vizitate and adancime < ADANCIME_SERVICII:
                vizitate.add(obj)
                sub, _ = colecteaza(obj)
                info.sabloane.update(sub.sabloane)
                _clasifica(info, sub, obj.__globals__, obj.__module__.rpartition(".")[0],
                           directe=False, vizitate=vizitate, adancime=adancime + 1)


def _analizeaza_functie(func, base_dir):
    cale = cale_relativa(inspect.getsourcefile(func), base_dir)
    if cale is None:
        return InfoCod(locatie=f"pachet: `{func.__module__}.{func.__name__}`")
    colector, linie = colecteaza(func)
    info = InfoCod(locatie=f"{cale}:{linie}", sabloane=set(colector.sabloane))
    pachet = func.__module__.rpartition(".")[0]
    _clasifica(info, colector, func.__globals__, pachet)
    return info


def _sabloane_din_initkwargs(initkwargs):
    return {v for k, v in initkwargs.items() if k.endswith("template_name") and v}


def _analizeaza_clasa(cls, initkwargs, base_dir):
    sabloane = _sabloane_din_initkwargs(initkwargs)
    cale = cale_relativa(inspect.getsourcefile(cls), base_dir)
    if cale is None:
        if not sabloane and getattr(cls, "template_name", None):
            sabloane = {f"{cls.template_name} (implicit pachet)"}
        return InfoCod(locatie=f"pachet: `{cls.__module__}.{cls.__name__}`", sabloane=sabloane)
    colector, linie = colecteaza(cls)
    info = InfoCod(locatie=f"{cale}:{linie}", sabloane=set(colector.sabloane) | sabloane)
    pachet = cls.__module__.rpartition(".")[0]
    _clasifica(info, colector, vars(sys.modules[cls.__module__]), pachet)
    for atribut in ("model",):
        model = getattr(cls, atribut, None)
        if model is not None:
            info.modele.add(model.__name__)
    form_class = getattr(cls, "form_class", None)
    if form_class is not None:
        info.formulare.add(form_class.__name__)
    return info


def tinta_view(callback):
    """Funcția sau clasa reală din spatele unui callback de URL (trece prin decoratori)."""
    return getattr(callback, "view_class", None) or inspect.unwrap(callback)


def analizeaza_view(callback, base_dir) -> InfoCod:
    view_class = getattr(callback, "view_class", None)
    if view_class is not None:
        return _analizeaza_clasa(view_class, getattr(callback, "view_initkwargs", {}) or {}, base_dir)
    return _analizeaza_functie(inspect.unwrap(callback), base_dir)
