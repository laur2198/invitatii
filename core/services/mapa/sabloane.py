"""
Harta template-urilor: extends / include / static, cine le referă din Python,
care lipsesc, care au erori de sintaxă și care nu sunt referite de nimic.
"""
import ast
import re
from dataclasses import dataclass, field
from pathlib import Path

from django.template import TemplateSyntaxError, engines
from django.template.utils import get_app_template_dirs

from .analiza_cod import Colector, cale_relativa

RE_EXTENDS = re.compile(r"{%\s*extends\s+(['\"])(.+?)\1")
RE_INCLUDE = re.compile(r"{%\s*include\s+(['\"])(.+?)\1")
RE_STATIC = re.compile(r"{%\s*static\s+(['\"])(.+?)\1")
RE_DINAMIC = re.compile(r"{%\s*(?:extends|include)\s+[^'\"\s%]")

# Template-uri folosite implicit de Django / pachete, fără referință în codul nostru.
IMPLICITE = re.compile(r"^(40[034]|500)\.html$|^(account|socialaccount|allauth|registration)/")
DINAMIC_MODELE = re.compile(r"^modele/[^/_][^/]*\.html$")


@dataclass
class Sablon:
    nume: str
    cale: str
    linii: int
    extends: list = field(default_factory=list)
    include: list = field(default_factory=list)
    statice: list = field(default_factory=list)
    dinamic: bool = False          # extends/include cu variabilă
    ales_din_db: bool = False      # modele/*.html, ales prin Templates.template_url


@dataclass
class HartaSabloane:
    sabloane: dict                 # nume → Sablon (doar cele din proiect)
    disponibile: set               # toate numele găsite de loadere (inclusiv pachete)
    referinte_py: dict             # nume sau tipar → [fișier:linie]
    lipsa: dict = field(default_factory=dict)
    erori_sintaxa: dict = field(default_factory=dict)
    nereferite: list = field(default_factory=list)

    def statice_pagina(self, nume):
        """CSS/JS din template și din tot ce include (fără layout-urile părinte)."""
        vazute, de_vizitat, rezultat = set(), [nume], set()
        while de_vizitat:
            curent = de_vizitat.pop()
            if curent in vazute or curent not in self.sabloane:
                continue
            vazute.add(curent)
            sablon = self.sabloane[curent]
            rezultat.update(s for s in sablon.statice if s.endswith((".css", ".js")))
            de_vizitat.extend(sablon.include)
        return sorted(rezultat)


def _directoare():
    motor = engines["django"].engine
    return [Path(d) for d in list(motor.dirs) + list(get_app_template_dirs("templates"))]


def _citeste(nume, cale, base_dir):
    text = cale.read_text(encoding="utf-8", errors="replace")
    return Sablon(
        nume=nume,
        cale=cale_relativa(cale, base_dir),
        linii=len(text.splitlines()),
        extends=sorted({m.group(2) for m in RE_EXTENDS.finditer(text)}),
        include=sorted({m.group(2) for m in RE_INCLUDE.finditer(text)}),
        statice=sorted({m.group(2) for m in RE_STATIC.finditer(text)}),
        dinamic=bool(RE_DINAMIC.search(text)),
        ales_din_db=bool(DINAMIC_MODELE.match(nume)),
    )


def _inventar(base_dir):
    sabloane, disponibile = {}, set()
    for director in _directoare():
        if not director.is_dir():
            continue
        for cale in sorted(director.rglob("*")):
            if not cale.is_file() or cale.suffix not in (".html", ".txt", ".xml"):
                continue
            nume = cale.relative_to(director).as_posix()
            if nume in disponibile:
                continue  # primul loader câștigă, ca în Django
            disponibile.add(nume)
            if cale_relativa(cale, base_dir) is not None:
                sabloane[nume] = _citeste(nume, cale, base_dir)
    return sabloane, disponibile


def _referinte_python(base_dir):
    referinte = {}
    for radacina in ("core", "proiect"):
        for cale in sorted((Path(base_dir) / radacina).rglob("*.py")):
            if {"migrations", "tests", "mapa"} & set(cale.parts):
                continue
            colector = Colector()
            colector.visit(ast.parse(cale.read_text(encoding="utf-8")))
            rel = cale_relativa(cale, base_dir)
            for nume, linie in colector.sabloane.items():
                referinte.setdefault(nume, []).append(f"{rel}:{linie}")
    return referinte


def _tipar(text):
    return re.compile("^" + re.escape(text).replace(re.escape("{…}"), ".*") + "$")


def _referite(harta):
    tipare = [_tipar(n) for n in harta.referinte_py if "{…}" in n]
    radacini = {n for n in harta.referinte_py if "{…}" not in n}
    for nume, sablon in harta.sabloane.items():
        if IMPLICITE.match(nume) or sablon.ales_din_db or any(t.match(nume) for t in tipare):
            radacini.add(nume)
    vazute, de_vizitat = set(), list(radacini)
    while de_vizitat:
        curent = de_vizitat.pop()
        if curent in vazute:
            continue
        vazute.add(curent)
        sablon = harta.sabloane.get(curent)
        if sablon:
            de_vizitat.extend(sablon.extends + sablon.include)
    return vazute


def _verifica_sintaxa(sabloane):
    motor = engines["django"]
    erori = {}
    for nume in sorted(sabloane):
        if not nume.endswith(".html"):
            continue
        try:
            motor.get_template(nume)
        except TemplateSyntaxError as exc:
            erori[nume] = str(exc).splitlines()[0][:160]
    return erori


def construieste_harta(base_dir) -> HartaSabloane:
    sabloane, disponibile = _inventar(base_dir)
    harta = HartaSabloane(sabloane, disponibile, _referinte_python(base_dir))
    for nume, locuri in harta.referinte_py.items():
        # Un nume simplu care există sub modele/ e o valoare de `sablon` (Templates.template_url).
        if "{…}" not in nume and nume not in disponibile and f"modele/{nume}" not in disponibile:
            harta.lipsa[nume] = sorted(locuri)
    for sablon in sabloane.values():
        for tinta in sablon.extends + sablon.include:
            if tinta not in disponibile:
                harta.lipsa.setdefault(tinta, []).append(sablon.cale)
    harta.erori_sintaxa = _verifica_sintaxa(sabloane)
    referite = _referite(harta)
    harta.nereferite = sorted(n for n in sabloane if n not in referite)
    return harta
