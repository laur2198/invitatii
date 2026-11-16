"""
Fiecare import relativ din proiect (inclusiv cele din interiorul funcțiilor, executate
abia la runtime) trebuie să ducă la un modul existent. Prinde categoria B51: la mutarea
unui fișier într-un pachet, `from ._log import ...` dintr-o funcție rămânea greșit.
"""
import ast
import importlib.util
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase


def _modul(cale: Path) -> str:
    parti = cale.relative_to(settings.BASE_DIR).with_suffix("").parts
    return ".".join(parti[:-1] if parti[-1] == "__init__" else parti)


class ImporturiRelativeTest(SimpleTestCase):
    def test_toate_importurile_relative_se_rezolva(self):
        gresite = []
        for cale in sorted(Path(settings.BASE_DIR, "core").rglob("*.py")):
            if "migrations" in cale.parts:
                continue
            modul = _modul(cale)
            pachet = modul if cale.name == "__init__.py" else modul.rpartition(".")[0]
            for nod in ast.walk(ast.parse(cale.read_text(encoding="utf-8"))):
                if isinstance(nod, ast.ImportFrom) and nod.level:
                    tinta = importlib.util.resolve_name("." * nod.level + (nod.module or ""), pachet)
                    if importlib.util.find_spec(tinta) is None:
                        gresite.append(f"{cale.relative_to(settings.BASE_DIR)}:{nod.lineno} → {tinta}")
        self.assertFalse(gresite, "\nImporturi relative spre module inexistente:\n  " + "\n  ".join(gresite))
