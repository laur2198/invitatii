"""Zonele de stocare a fișierelor încărcate, alese pe fiecare câmp din model.

- PUBLIC (`storage=ZONA_PUBLICA`): pozele afișate pe invitație (copertă, miri, nași, părinți, locații),
  imaginea blogului și a șabloanelor. În prod: bucket R2 separat, servit pe `media.fioriuniti.ro` cu cache
  Cloudflare, URL stabil fără semnătură — previzualizarea pe WhatsApp/Facebook (og:image) are nevoie de el.
- PRIVAT (`storage=ZONA_PRIVATA`, și implicit pentru orice câmp nou): galeria (inclusiv uploadurile
  invitaților), chitanțele din buget, avatarele. În prod: alt bucket R2, fără domeniu public; URL-uri
  semnate care expiră după `R2_URL_EXPIRA` secunde (1h).

Două bucket-uri, nu prefixe: un domeniu public pe un bucket expune tot bucket-ul.
Configurarea: STORAGES["public"] / STORAGES["privat"] (base.py: disc local; prod.py: R2).

`ZonaStocare` rezolvă backend-ul la fiecare acces (ca `default_storage`), deci respectă
`override_settings(STORAGES=...)` în teste și se serializează în migrații ca referință, nu ca obiect.
"""
from django.core.files.storage import storages
from django.utils.deconstruct import deconstructible


@deconstructible(path="core.stocare.ZonaStocare")
class ZonaStocare:
    def __init__(self, alias: str):
        self.alias = alias

    def __getattr__(self, nume):
        return getattr(storages[self.alias], nume)

    def __eq__(self, other):
        return isinstance(other, ZonaStocare) and other.alias == self.alias

    def __hash__(self):
        return hash(self.alias)


ZONA_PUBLICA = ZonaStocare("public")
ZONA_PRIVATA = ZonaStocare("privat")
