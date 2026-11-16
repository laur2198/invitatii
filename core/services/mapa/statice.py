"""Harta fișierelor statice din core/static: tip, mărime și cine le referă."""
import re
from dataclasses import dataclass
from pathlib import Path

EXTENSII_TEXT = {".py", ".html", ".txt", ".js", ".css", ".json", ".xml"}


@dataclass
class FisierStatic:
    cale: str           # relativ la core/static (cum apare în {% static %})
    marime_kb: float
    referit_din: list   # fișiere (relative la proiect) care îl referă


def _texte(base_dir):
    texte = {}
    for director in ("core", "proiect"):
        for cale in Path(base_dir, director).rglob("*"):
            if cale.is_file() and cale.suffix in EXTENSII_TEXT \
                    and not {"migrations", "mapa", "tests"} & set(cale.parts):
                texte[cale.relative_to(base_dir).as_posix()] = cale.read_text(encoding="utf-8", errors="replace")
    return texte


def colecteaza_statice(base_dir):
    """Toate fișierele din core/static, sortate; referințele după cale sau nume (cuvânt întreg)."""
    radacina = Path(base_dir, "core", "static")
    texte = _texte(base_dir)
    rezultat = []
    for fisier in sorted(c for c in radacina.rglob("*") if c.is_file()):
        relativ = fisier.relative_to(radacina).as_posix()
        dupa_nume = re.compile(r"(?<![\w-])" + re.escape(fisier.name))
        propriu = fisier.relative_to(base_dir).as_posix()
        referit = sorted(
            cale for cale, text in texte.items()
            if cale != propriu and (relativ in text or dupa_nume.search(text))
        )
        rezultat.append(FisierStatic(relativ, round(fisier.stat().st_size / 1024, 1), referit))
    return rezultat
