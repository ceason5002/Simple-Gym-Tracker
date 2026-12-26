"""Copying every row between two databases and checking the result. Used by import_sqlite and backup_data."""
from contextlib import contextmanager

from django.apps import apps
from django.contrib.auth.models import User
from django.core.management.base import CommandError
from django.db import connections


def models():
    """Parents first, so every foreign key already exists when a row needs it."""
    return [User, *apps.get_app_config("tracker").get_models()]


def rows(model, alias):
    names = [f.attname for f in model._meta.concrete_fields]
    return list(model.objects.using(alias).order_by("pk").values_list(*names))


@contextmanager
def sqlite_connection(alias, path):
    """Open a SQLite file as an extra database for the length of a `with` block."""
    connections.settings[alias] = connections.configure_settings({
        "default": {}, alias: {"ENGINE": "django.db.backends.sqlite3", "NAME": path}})[alias]
    try:
        yield
    finally:
        connections[alias].close()
        del connections[alias], connections.settings[alias]


def copy_model(model, source, target):
    """Copy one table with its original ids and dates, then read it back. Returns the number of rows."""
    clocks = [(f, a) for f in model._meta.concrete_fields for a in ("auto_now", "auto_now_add") if getattr(f, a, False)]
    for f, a in clocks:
        setattr(f, a, False)         # keep the original dates instead of stamping "now"
    try:
        model.objects.using(target).bulk_create(list(model.objects.using(source).order_by("pk")), batch_size=500)
    finally:
        for f, a in clocks:
            setattr(f, a, True)
    old, new = rows(model, source), rows(model, target)
    if old != new:
        raise CommandError(f"{model.__name__}: the copy doesn't match ({len(old)} rows in, {len(new)} out). Nothing was kept.")
    return len(new)
