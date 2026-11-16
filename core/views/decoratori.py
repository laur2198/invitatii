"""Decoratori comuni pentru view-uri."""
from functools import wraps

ROBOTS = "noindex, nofollow, noarchive"


def noindex(view):
    """B80 (GDPR, CLAUDE.md): paginile publice de invitație, RSVP și galerie nu se indexează — header
    `X-Robots-Tag` pe orice răspuns al view-ului, indiferent de șablon (șabloanele vechi nu aveau meta)."""
    @wraps(view)
    def _view(request, *args, **kwargs):
        raspuns = view(request, *args, **kwargs)
        raspuns["X-Robots-Tag"] = ROBOTS
        return raspuns
    return _view
