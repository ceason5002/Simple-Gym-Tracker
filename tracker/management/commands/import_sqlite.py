"""Copy everything from a SQLite file into the (empty) database this app is configured to use.

    DATABASE_URL=... python manage.py import_sqlite path/to/db.sqlite3

The SQLite file is never changed: a temporary copy is brought up to the current migrations and read from there.
It is all or nothing. Every copied row is read back and compared before the import is kept.
Not copied: login sessions (people log in again), the admin's change history, and per-user admin permissions.
"""
import shutil
import tempfile
from pathlib import Path

from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.core.management.color import no_style
from django.db import connection, transaction

from tracker import dbcopy
from tracker.database import enable_rls
from tracker.models import LiftEntry

SOURCE = "sqlite_source"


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
            with dbcopy.sqlite_connection(SOURCE, copy):
                call_command("migrate", database=SOURCE, verbosity=0)
                self.copy_all()

    @transaction.atomic
    def copy_all(self):
        for model in dbcopy.models():
            n = dbcopy.copy_model(model, SOURCE, "default")
            self.stdout.write(f"  {model.__name__:<18} {n:>6} rows, all match")
        if LiftEntry.objects.filter(sets=None).exists():
            raise CommandError("Some lifts have no sets. Nothing was kept.")
        with connection.cursor() as c:       # new rows must continue after the copied ids
            for sql in connection.ops.sequence_reset_sql(no_style(), dbcopy.models()):
                c.execute(sql)
        self.stdout.write(self.style.SUCCESS("Import complete."))
