from django import template

from tracker.formatting import plain_weight

register = template.Library()


register.filter("lb", plain_weight)
