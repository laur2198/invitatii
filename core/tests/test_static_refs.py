"""
Fiecare `{% static '...' %}` din fiecare template trebuie să refere un fișier care există.

Cu manifestul whitenoise (producție), o referință spre un fișier lipsă dă 500 pe toată
pagina (B04, B35). Testul acoperă și paginile la care smoke test-ul nu ajunge.
"""
import re
from pathlib import Path

from django.conf import settings
from django.contrib.staticfiles import finders
from django.test import SimpleTestCase

DIRECTOR_TEMPLATES = Path(settings.BASE_DIR) / "core" / "templates"

RE_STATIC_CONSTANT = re.compile(r"{%\s*static\s+(['\"])(.+?)\1")
RE_STATIC_DINAMIC = re.compile(r"{%\s*static\s+(?!['\"])([^\s%]+)")

# Căi dinamice ({% static variabila %}) — nu pot fi verificate static, deci sunt listate
# explicit: (template, expresie). O cale dinamică nouă face testul să pice până e adăugată aici.
DINAMICE_PERMISE = set()


def _template_uri():
    return sorted(DIRECTOR_TEMPLATES.rglob("*.html"))


class ReferinteStaticeTest(SimpleTestCase):
    def test_fiecare_static_refera_un_fisier_existent(self):
        lipsa = []
        for cale in _template_uri():
            text = cale.read_text(encoding="utf-8")
            for potrivire in RE_STATIC_CONSTANT.finditer(text):
                fisier = potrivire.group(2)
                if not finders.find(fisier):
                    linie = text.count("\n", 0, potrivire.start()) + 1
                    lipsa.append(f"{cale.relative_to(DIRECTOR_TEMPLATES)}:{linie} → {fisier}")
        self.assertFalse(lipsa, "\nFișiere statice lipsă:\n  " + "\n  ".join(lipsa))

    def test_caile_dinamice_sunt_listate_explicit(self):
        gasite = set()
        for cale in _template_uri():
            for potrivire in RE_STATIC_DINAMIC.finditer(cale.read_text(encoding="utf-8")):
                gasite.add((str(cale.relative_to(DIRECTOR_TEMPLATES)), potrivire.group(1)))
        noi = sorted(gasite - DINAMICE_PERMISE)
        self.assertFalse(
            noi,
            "\n{% static %} cu cale dinamică nelistată în DINAMICE_PERMISE "
            "(verifică manual că fișierele există, apoi adaug-o):\n  "
            + "\n  ".join(f"{t}: {e}" for t, e in noi),
        )
