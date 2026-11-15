"""
Generatorul pentru MAPA.md (harta proiectului). Punct de intrare: `genereaza()`.
Folosit de `python manage.py genereaza_mapa`.
"""
from .functionalitati import CHEI_REZUMATE
from .avertismente import fisiere_peste_limita, statice_nereferite, view_uri_fara_ruta
from .modele import colecteaza_modele
from .randare import MARCAJ_NOTE, NOTE_IMPLICITE, randeaza
from .rute import colecteaza_rute
from .sabloane import construieste_harta
from .statice import colecteaza_statice


def extrage_note(text_existent: str) -> str:
    """Secțiunea „Note” scrisă de mână dintr-un MAPA.md existent."""
    if MARCAJ_NOTE not in text_existent:
        return NOTE_IMPLICITE
    return text_existent.split(MARCAJ_NOTE, 1)[1].lstrip("\n") or NOTE_IMPLICITE


def genereaza(base_dir, text_existent=""):
    """Întoarce (conținut MAPA.md, dicționar cu numărul de avertismente pe tip)."""
    rute = colecteaza_rute(base_dir)
    harta = construieste_harta(base_dir)
    avertismente = {
        "rute_fara_nume": sorted(
            f"`{r.url}` — {r.info.locatie}" for r in rute
            if not r.nume and r.cheie_functionalitate[0] not in CHEI_REZUMATE
        ),
        "view_fara_ruta": view_uri_fara_ruta(rute, base_dir),
        "peste_limita": fisiere_peste_limita(base_dir),
        "statice_nereferite": statice_nereferite(base_dir),
    }
    continut = randeaza(rute, harta, colecteaza_modele(base_dir), avertismente,
                        extrage_note(text_existent), colecteaza_statice(base_dir))
    sumar = {
        "rute": len(rute),
        "template-uri lipsă": len(harta.lipsa),
        "template-uri cu erori de sintaxă": len(harta.erori_sintaxa),
        "rute fără nume": len(avertismente["rute_fara_nume"]),
        "view-uri fără rută": len(avertismente["view_fara_ruta"]),
        "template-uri nereferite": len(harta.nereferite),
        "fișiere statice nereferite": len(avertismente["statice_nereferite"]),
        "fișiere peste limită": len(avertismente["peste_limita"]),
    }
    return continut, sumar
