from django import template

register = template.Library()


@register.filter
def lb(weight):
    """Weight without padding zeros: 450.00 -> "450", 132.50 -> "132.5"."""
    return f"{weight.normalize():f}"
