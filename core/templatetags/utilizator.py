"""Filtrul `nume_afisat`: numele complet sau emailul, niciodată username-ul generat (B18)."""
from django import template

from core.services.utilizator import nume_afisat as _nume_afisat

register = template.Library()


@register.filter
def nume_afisat(user) -> str:
    return _nume_afisat(user)
