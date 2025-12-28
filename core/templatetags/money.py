from django import template

register = template.Library()

@register.filter
def fcfa(value):
    try:
        v = int(value)
        return f"{v:,}".replace(",", " ") + " FCFA"
    except Exception:
        return value
