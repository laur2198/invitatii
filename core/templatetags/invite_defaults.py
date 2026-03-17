from django import template

register = template.Library()

DEFAULT_COPY = {
    "intro_miri": "Cu drag, al\u0103turi de familiile noastre",
    "gand_miri": "Abia a\u0219tept\u0103m s\u0103 s\u0103rb\u0103torim \u00eempreun\u0103 cu voi.",
    "gallery_thanks": "Mul\u021bumim c\u0103 ai confirmat prezen\u021ba! Galeria foto este gata pentru tine.",
    "gallery_cta": "Deschide galeria foto",
}


@register.filter
def invite_default(value, key):
    """
    Return `value` if it has content, otherwise fall back to a shared copy block referenced by `key`.
    """
    if isinstance(value, str) and value.strip():
        return value
    fallback = DEFAULT_COPY.get(key, "")
    return fallback
