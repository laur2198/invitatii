"""
Harta template-urilor: extends / include / static, cine le referă din Python,
care lipsesc, care au erori de sintaxă și care nu sunt referite de nimic.
"""
import ast
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from django.template import TemplateSyntaxError, engines
from django.template.utils import get_app_template_dirs

from .analiza_cod import cale_relativa, e_nume_sablon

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
    referinte_py: dict             # nume sau tipar → [fișier:linie] (contexte de randare, inclusiv cod mort)
    referinte_vii: dict = field(default_factory=dict)  # doar din cod la care ajunge ceva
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


class ColectorSabloane(ast.NodeVisitor):
    """Referințe la template-uri doar din contexte de randare (nu orice șir care arată a template):
    argument la render/render_to_string/get_template/…, cuvânt-cheie `template` / `*template_name`,
    atribuire `template_name = …`. Reține funcția de nivel modul în care apare fiecare referință,
    plus toate numele folosite în fișier (ca să știm dacă funcția e apelată de undeva)."""

    def __init__(self):
        self.referinte = []          # (nume, linie, funcție de nivel modul sau None)
        self.nume_folosite = Counter()
        self.folosite_in = {}        # funcție → Counter cu numele folosite în corpul ei
        self.decorate = set()        # funcții înregistrate prin decorator (apelate de framework)
        self._functie = None
        self._adancime = 0

    def _adauga(self, nod):
        for text, linie in _siruri_sablon(nod):
            self.referinte.append((text, linie, self._functie))

    def _numeste(self, nume):
        self.nume_folosite[nume] += 1
        if self._functie:
            self.folosite_in[self._functie][nume] += 1

    def visit_FunctionDef(self, node):
        if self._adancime or self._functie:
            self._adancime += 1
            self.generic_visit(node)
            self._adancime -= 1
            return
        self._functie = node.name
        self.folosite_in[node.name] = Counter()
        if any(_nume_apel(d) in DECORATORI_FRAMEWORK for d in node.decorator_list):
            self.decorate.add(node.name)
        self.generic_visit(node)
        self._functie = None

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node):
        self._adancime += 1  # metodele: clasa e referită (URL, admin), nu metoda
        self.generic_visit(node)
        self._adancime -= 1

    def visit_Call(self, node):
        if _nume_apel(node.func) in FUNCTII_RANDARE:
            for argument in node.args:
                self._adauga(argument)
        for cuvant in node.keywords:
            if cuvant.arg and (cuvant.arg == "template" or cuvant.arg.endswith("template_name")):
                self._adauga(cuvant.value)
        self.generic_visit(node)

    def visit_Assign(self, node):
        if any(_nume_apel(t).endswith("template_name") for t in node.targets):
            self._adauga(node.value)
        self.generic_visit(node)

    def visit_Name(self, node):
        self._numeste(node.id)

    def visit_Attribute(self, node):
        self._numeste(node.attr)
        self.generic_visit(node)

    def visit_ImportFrom(self, node):
        for alias in node.names:
            self._numeste(alias.name)

    def visit_Constant(self, node):
        # Referințe prin șir: "core.context_processors.sidebar_invitations" (settings), nume de task-uri.
        if isinstance(node.value, str) and "." in node.value and " " not in node.value:
            self._numeste(node.value.rsplit(".", 1)[-1])


FUNCTII_RANDARE = {"render", "render_to_string", "get_template", "select_template",
                   "TemplateResponse", "SimpleTemplateResponse", "render_to_response"}
DECORATORI_FRAMEWORK = {"receiver", "register", "shared_task", "task", "periodic_task", "simple_tag",
                        "inclusion_tag", "filter"}


def _nume_apel(nod) -> str:
    if isinstance(nod, ast.Call):
        nod = nod.func
    if isinstance(nod, ast.Name):
        return nod.id
    if isinstance(nod, ast.Attribute):
        return nod.attr
    return ""


def _siruri_sablon(nod):
    """Șirurile (și f-string-urile, cu {…} pentru părțile dinamice) care arată a template, din `nod`."""
    if isinstance(nod, ast.Constant) and isinstance(nod.value, str):
        if e_nume_sablon(nod.value):
            yield nod.value, nod.lineno
    elif isinstance(nod, ast.JoinedStr):
        text = "".join(str(v.value) if isinstance(v, ast.Constant) else "{…}" for v in nod.values)
        if e_nume_sablon(text):
            yield text, nod.lineno
    else:
        for copil in ast.iter_child_nodes(nod):
            yield from _siruri_sablon(copil)


def _referinte_python(base_dir):
    """(toate referințele, doar cele vii). „Vie” = la nivel de modul/clasă sau într-o funcție
    folosită în altă parte (apelată, importată, rutată, înregistrată prin decorator)."""
    colectoare = []
    for radacina in ("core", "proiect"):
        for cale in sorted((Path(base_dir) / radacina).rglob("*.py")):
            if {"migrations", "tests", "mapa"} & set(cale.parts):
                continue
            colector = ColectorSabloane()
            colector.visit(ast.parse(cale.read_text(encoding="utf-8")))
            colectoare.append((cale_relativa(cale, base_dir), colector))
    folosite = sum((c.nume_folosite for _, c in colectoare), Counter())
    toate, vii = {}, {}
    for rel, colector in colectoare:
        for nume, linie, functie in colector.referinte:
            toate.setdefault(nume, []).append(f"{rel}:{linie}")
            moarta = functie and functie not in colector.decorate and \
                folosite[functie] - colector.folosite_in[functie][functie] <= 0
            if not moarta:
                vii.setdefault(nume, []).append(f"{rel}:{linie}")
    return toate, vii


def _tipar(text):
    return re.compile("^" + re.escape(text).replace(re.escape("{…}"), ".*") + "$")


def _referite(harta):
    tipare = [_tipar(n) for n in harta.referinte_vii if "{…}" in n]
    radacini = {n for n in harta.referinte_vii if "{…}" not in n}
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
    toate, vii = _referinte_python(base_dir)
    harta = HartaSabloane(sabloane, disponibile, toate, referinte_vii=vii)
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
