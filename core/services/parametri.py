"""
Validarea parametrilor veniți din URL / formular / JSON, înainte să ajungă în query-uri.

Un `filter(id="abc")` pe un câmp UUID ridică ValidationError (→ 500), deci orice
`?inv=` scris greșit trebuie tratat ca „invitație inexistentă”, nu ca eroare.
"""
from uuid import UUID


def uuid_valid(valoare) -> str:
    """UUID-ul în forma canonică sau "" dacă lipsește ori nu e un UUID valid."""
    if valoare is None:
        return ""
    try:
        return str(UUID(str(valoare).strip()))
    except (TypeError, ValueError, AttributeError):
        return ""
