"""Per-user time zone, so "today" is the user's own day.

The database stores moments in UTC. The middleware switches Django's current time zone for each request, so
timezone.localdate(), timezone.localtime() and template dates all follow the signed-in user.
"""
import zoneinfo

from django.utils import timezone

NAMES = zoneinfo.available_timezones()
CHOICES = sorted(n for n in NAMES if ("/" in n and not n.startswith(("Etc/", "SystemV/"))) or n == "UTC")


def clean(name):
    """Return a valid time zone name, or "" for anything else."""
    return name if isinstance(name, str) and name in NAMES else ""


def local_day(moment):
    """The date of a moment in the current user's time zone. A moment with no time zone is already local."""
    return timezone.localtime(moment).date() if timezone.is_aware(moment) else moment.date()


class TimezoneMiddleware:
    """Must come after AuthenticationMiddleware. No zone saved: settings.TIME_ZONE is used."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        profile = getattr(request.user, "profile", None) if request.user.is_authenticated else None
        name = clean(profile.timezone) if profile else ""
        if not name:
            return self.get_response(request)
        with timezone.override(zoneinfo.ZoneInfo(name)):
            return self.get_response(request)
