from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()


@register.filter
def money(value, currency_code="RON"):
    try:
        amount = Decimal(value or 0)
    except (InvalidOperation, TypeError, ValueError):
        amount = Decimal("0.00")
    formatted = f"{amount:,.2f}"
    return f"{currency_code} {formatted}"
