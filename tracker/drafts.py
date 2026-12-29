"""Content that waits for Chris's review. It shows on a development computer (DJANGO_DEBUG=1), never on the live site.

To approve a section, change its value to True. Nothing else needs to change.
"""
from django.conf import settings

REVIEWED = {
    "programs": False,       # workout_library.DRAFT_PROGRAMS
    "education": False,      # education.GOALS and evidence.DRAFT_STUDIES
    "meal_plans": False,     # meal_plans.MENUS
}


def shown(section):
    return REVIEWED[section] or settings.SHOW_DRAFTS


def waiting(section):
    """Shown here only because this is a development computer: pages say so."""
    return shown(section) and not REVIEWED[section]
