"""Copy everything from a SQLite file into the (empty) database this app is configured to use.

    DATABASE_URL=... python manage.py import_sqlite path/to/db.sqlite3

The SQLite file is never changed: a temporary copy is brought up to the current migrations and read from there.
It is all or nothing. Every copied row is read back and compared before the import is kept.
Not copied: login sessions (people log in again), the admin's change history, and per-user admin permissions.
"""
import shutil
import tempfile
from pathlib import Path

from django.apps import apps
from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.core.management.color import no_style
from django.db import connection, connections, transaction

from tracker.database import enable_rls
from tracker.models import LiftEntry

SOURCE = "sqlite_source"


def rows(model, alias):
    names = [f.attname for f in model._meta.concrete_fields]
    return list(model.objects.using(alias).order_by("pk").values_list(*names))


class Command(BaseCommand):
    help = "Copy a SQLite database into the configured database, then verify every row."

    def add_arguments(self, parser):
        parser.add_argument("path")

    def handle(self, *args, path, **options):
        if not Path(path).is_file():
            raise CommandError(f"No such file: {path}")
        call_command("migrate", verbosity=0)
        call_command("createcachetable", verbosity=0)
        enable_rls(connection)
        if User.objects.exists():
            raise CommandError("The target database already has users. Import only into an empty one.")
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder) / "source.sqlite3"
            shutil.copyfile(path, copy)
            connections.settings[SOURCE] = connections.configure_settings({
                "default": {}, SOURCE: {"ENGINE": "django.db.backends.sqlite3", "NAME": copy}})[SOURCE]
            try:
                call_command("migrate", database=SOURCE, verbosity=0)
                self.copy_all()
            finally:
                connections[SOURCE].close()
                del connections[SOURCE], connections.settings[SOURCE]

    @transaction.atomic
    def copy_all(self):
        # Models are listed parents first, so every foreign key already exists when a row needs it
        models = [User, *apps.get_app_config("tracker").get_models()]
        for model in models:
            clocks = [(f, a) for f in model._meta.concrete_fields for a in ("auto_now", "auto_now_add") if getattr(f, a, False)]
            for f, a in clocks:
                setattr(f, a, False)         # keep the original dates instead of stamping "now"
            try:
                model.objects.bulk_create(list(model.objects.using(SOURCE).order_by("pk")), batch_size=500)
            finally:
                for f, a in clocks:
                    setattr(f, a, True)
            old, new = rows(model, SOURCE), rows(model, "default")
            if old != new:
                raise CommandError(f"{model.__name__}: the copy doesn't match ({len(old)} rows in, {len(new)} out). Nothing was kept.")
            self.stdout.write(f"  {model.__name__:<18} {len(new):>6} rows, all match")
        if LiftEntry.objects.filter(sets=None).exists():
            raise CommandError("Some lifts have no sets. Nothing was kept.")
        with connection.cursor() as c:       # new rows must continue after the copied ids
            for sql in connection.ops.sequence_reset_sql(no_style(), models):
                c.execute(sql)
        self.stdout.write(self.style.SUCCESS("Import complete."))
