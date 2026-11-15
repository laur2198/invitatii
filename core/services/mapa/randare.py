"""Randarea MAPA.md din datele colectate. Totul sortat → diff-uri curate."""
from collections import defaultdict

from .functionalitati import CHEI_REZUMATE, ordinea

ANTET = """# MAPA.md — harta proiectului fioriuniti

> **Generat automat** de `python manage.py genereaza_mapa`. Nu edita tabelele de mână:
> regenerează după orice schimbare de rute, view-uri, template-uri, modele sau statice.
> Doar secțiunea „📝 Note” de la final se scrie de mână și e păstrată la regenerare.
>
> Legendă rute: **View** = fișier:linia `def`/`class` (prin decoratori) · **Template-uri** și
> **Modele** = din codul view-ului și al serviciilor apelate (urmărite recursiv; `{…}` = parte dinamică) · **Servicii** = apelurile directe ale view-ului către funcții din
> `services/`, `notificari`, `emails`, `utils` · **CSS/JS** = din template-ul
> paginii și ce include (fără layout-ul părinte, vezi secțiunea Template-uri).
> Nu apar: admin-ul Django și rutele doar de dezvoltare (`/media/`, servit de Django cu DEBUG).
"""

MARCAJ_NOTE = "## 📝 Note"
NOTE_IMPLICITE = "_(scrise de mână — păstrate la regenerare)_\n"


def _cod(valori):
    return "<br>".join(f"`{v}`" for v in sorted(valori)) or "—"


def _celula(text):
    return str(text).replace("|", "\\|")


def _ancora(cheie):
    return f'<a id="f-{cheie}"></a>'


def _grupeaza(rute):
    grupuri = defaultdict(list)
    for ruta in rute:
        grupuri[ruta.cheie_functionalitate].append(ruta)
    return sorted(grupuri.items(), key=lambda kv: (ordinea(kv[0][0]), kv[0][0]))


def _cuprins(grupuri):
    linii = ["## Cuprins", "", "**Rute pe funcționalități**", ""]
    for (cheie, eticheta), rute in grupuri:
        linii.append(f"- [{eticheta}](#f-{cheie}) — {len(rute)} rute")
    linii += [
        "", "**Restul hărții**", "",
        "- [Template-uri](#sectiune-sabloane)",
        "- [Fișiere statice](#sectiune-statice)",
        "- [Modele și relații](#sectiune-modele)",
        "- [⚠️ Avertismente](#sectiune-avertismente)",
        "- [📝 Note](#sectiune-note)", "",
    ]
    return linii


def _tabel_rute(rute, harta):
    linii = [
        "| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rute:
        statice = sorted({s for t in r.info.sabloane for s in harta.statice_pagina(t)})
        linii.append("| " + " | ".join(_celula(c) for c in (
            f"`{r.url}`", f"`{r.nume}`" if r.nume else "⚠️ fără nume", r.info.locatie,
            _cod(r.info.sabloane), _cod(r.info.modele), _cod(r.info.formulare),
            _cod(r.info.servicii), _cod(statice),
        )) + " |")
    return linii


def _sectiune_rute(grupuri, harta):
    linii = ["## Rute pe funcționalități", ""]
    for (cheie, eticheta), rute in grupuri:
        linii += [_ancora(cheie), f"### {eticheta}", ""]
        if cheie in CHEI_REZUMATE:
            prefixe = sorted({"/".join(r.url.split("/")[:2]) + "/" for r in rute})
            linii += [f"{len(rute)} rute din pachet extern, sub {', '.join(f'`{p}`' for p in prefixe)}. "
                      "Doar URL și nume (view-urile nu sunt codul nostru).", "",
                      "| URL | Nume |", "|---|---|"]
            linii += [f"| `{_celula(r.url)}` | `{r.nume}` |" if r.nume else f"| `{_celula(r.url)}` | — |"
                      for r in rute]
            linii.append("")
            continue
        linii += _tabel_rute(rute, harta) + [""]
    return linii


def _sectiune_sabloane(harta):
    linii = [
        '<a id="sectiune-sabloane"></a>', "## Template-uri", "",
        "`modele/*.html` = **ales dinamic** din `Templates.template_url` (DB), nu dintr-o rută fixă.", "",
        "| Template | Linii | Extends | Include | CSS/JS | Note |", "|---|---|---|---|---|---|",
    ]
    for nume in sorted(harta.sabloane):
        s = harta.sabloane[nume]
        note = []
        if s.ales_din_db:
            note.append("ales dinamic (DB)")
        if s.dinamic:
            note.append("extends/include cu variabilă")
        if s.linii > 250:
            note.append("⚠️ peste 250 linii")
        if nume in harta.erori_sintaxa:
            note.append("⚠️ eroare de sintaxă")
        if nume in harta.nereferite:
            note.append("⚠️ nereferit")
        statice = [x for x in s.statice if x.endswith((".css", ".js"))]
        linii.append("| " + " | ".join(_celula(c) for c in (
            f"`{nume}`", s.linii, _cod(s.extends), _cod(s.include), _cod(statice),
            "<br>".join(note) or "—",
        )) + " |")
    return linii + [""]


def _sectiune_statice(statice):
    linii = [
        '<a id="sectiune-statice"></a>', "## Fișiere statice", "",
        "Toate fișierele din `core/static/`. „Referit din” = fișierele care conțin calea sau numele.", "",
        "| Fișier | KB | Referit din |", "|---|---|---|",
    ]
    for f in statice:
        referinte = "<br>".join(f"`{r}`" for r in f.referit_din) or "⚠️ nereferit"
        linii.append(f"| `{f.cale}` | {f.marime_kb} | {referinte} |")
    return linii + [""]


def _sectiune_modele(modele):
    linii = [
        '<a id="sectiune-modele"></a>', "## Modele și relații", "",
        "| Model | Definit în | Relații (câmp → țintă, tip, on_delete, related_name) |", "|---|---|---|",
    ]
    for m in modele:
        relatii = "<br>".join(
            f"`{r.camp}` → `{r.tinta}` ({r.tip}, {r.on_delete}"
            + (f", `{r.related_name}`" if r.related_name else "") + ")"
            for r in m.relatii
        ) or "—"
        linii.append(f"| `{m.nume}` | {m.locatie} | {relatii} |")
    return linii + [""]


def _lista(titlu, elemente, gol="nimic"):
    linii = [f"### {titlu} ({len(elemente)})", ""]
    linii += [f"- {e}" for e in elemente] or [f"_{gol}_"]
    return linii + [""]


def _sectiune_avertismente(av, harta):
    lipsa = [f"`{n}` — referit din {', '.join(loc)}" for n, loc in sorted(harta.lipsa.items())]
    sintaxa = [f"`{n}` — {e}" for n, e in sorted(harta.erori_sintaxa.items())]
    peste = [f"{cale} — {linii} linii (limită {lim})" for linii, cale, lim in av["peste_limita"]]
    return [
        '<a id="sectiune-avertismente"></a>', "## ⚠️ Avertismente", "",
        *_lista("Template-uri referite care nu există", lipsa),
        *_lista("Template-uri cu erori de sintaxă", sintaxa),
        *_lista("Rute fără nume", av["rute_fara_nume"]),
        *_lista("View-uri fără rută (candidați de cod mort → CREIER.md)", av["view_fara_ruta"]),
        *_lista("Template-uri nereferite (candidați de cod mort → CREIER.md)",
                [f"`{n}`" for n in harta.nereferite]),
        *_lista("Fișiere statice nereferite (candidați de cod mort → CREIER.md)",
                [f"`{c}`" for c in av["statice_nereferite"]]),
        *_lista("Fișiere peste limita de linii", peste),
    ]


def randeaza(rute, harta, modele, avertismente, note, statice):
    grupuri = _grupeaza(rute)
    linii = [ANTET]
    linii += _cuprins(grupuri)
    linii += _sectiune_rute(grupuri, harta)
    linii += _sectiune_sabloane(harta)
    linii += _sectiune_statice(statice)
    linii += _sectiune_modele(modele)
    linii += _sectiune_avertismente(avertismente, harta)
    linii += ['<a id="sectiune-note"></a>', MARCAJ_NOTE, "", note.strip("\n") + "\n"]
    return "\n".join(linii)
