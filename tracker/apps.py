from importlib import import_module

from django.apps import AppConfig


class TrackerConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'tracker'

    def ready(self):
        for receivers in ("signals", "login_limit"):        # importing them connects their signal handlers
            import_module(f"tracker.{receivers}")
