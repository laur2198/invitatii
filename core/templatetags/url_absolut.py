"""Filtrul `url_absolut`: URL complet pentru og:image și emailuri.

Zona publică R2 dă deja URL-uri absolute (https://media.fioriuniti.ro/...); pe disc local (dev) URL-ul
e relativ (/media/...) și primește SITE_URL în față. Fără filtru, `{{ site_url }}{{ x.url }}` producea
„https://fioriuniti.rohttps://media...” în prod.
"""
from django import template
from django.conf import settings

register = template.Library()


@register.filter
def url_absolut(url) -> str:
    url = str(url or "")
    if not url or url.startswith(("http://", "https://")):
        return url
    return settings.SITE_URL.rstrip("/") + "/" + url.lstrip("/")
