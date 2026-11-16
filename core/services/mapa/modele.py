"""Harta modelelor aplicației `core`: unde sunt definite și relațiile lor (cu on_delete)."""
import inspect
from dataclasses import dataclass

from django.apps import apps

from .analiza_cod import cale_relativa, colecteaza

TIPURI = {"ForeignKey": "FK", "OneToOneField": "O2O", "ManyToManyField": "M2M"}


@dataclass
class Relatie:
    camp: str
    tip: str
    tinta: str
    on_delete: str
    related_name: str


@dataclass
class Model:
    nume: str
    locatie: str
    relatii: list


def _relatie(camp):
    on_delete = getattr(camp.remote_field, "on_delete", None)
    return Relatie(
        camp=camp.name,
        tip=TIPURI.get(type(camp).__name__, type(camp).__name__),
        tinta=camp.related_model.__name__ if camp.related_model else "?",
        on_delete=on_delete.__name__ if on_delete else "—",
        related_name=camp.remote_field.related_name or "",
    )


def colecteaza_modele(base_dir):
    rezultat = []
    for model in apps.get_app_config("core").get_models():
        cale = cale_relativa(inspect.getsourcefile(model), base_dir)
        _, linie = colecteaza(model)
        relatii = [
            _relatie(camp) for camp in model._meta.get_fields()
            if camp.is_relation and not camp.auto_created and camp.concrete
            or (camp.many_to_many and not camp.auto_created)
        ]
        rezultat.append(Model(
            nume=model.__name__,
            locatie=f"{cale}:{linie}",
            relatii=sorted(relatii, key=lambda r: r.camp),
        ))
    return sorted(rezultat, key=lambda m: m.nume)
