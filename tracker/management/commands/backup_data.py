"""Save a verified copy of the live data as a dated SQLite file on this computer.

    python manage.py backup_data

Asks for the Supabase address in a hidden prompt (or uses DATABASE_URL if it is already set). The live database is only
read, in one read-only transaction, so the copy is a single moment in time. Restore a backup into an empty database
with import_sqlite. Backups hold every account: they are written outside the project, readable only by you.
"""
import getpass
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import quote

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import OperationalError, connections, transaction
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone

from tracker import database, dbcopy

TARGET, LIVE = "backup_target", "backup_live"
PLACEHOLDER = "[YOUR-PASSWORD]"
DEFAULT_FOLDER = Path.home() / "Vitality backups"


@contextmanager
def live_connection(url):
    connections.settings[LIVE] = connections.configure_settings({"default": {}, LIVE: database.from_url(url)})[LIVE]
    try:
        yield LIVE
    finally:
        connections[LIVE].close()
        del connections[LIVE], connections.settings[LIVE]


def ask_for_address():
    """Supabase shows the address with [YOUR-PASSWORD] in it, so it can be pasted as is and the password typed after."""
    url = os.environ.get("DATABASE_URL") or getpass.getpass("Supabase transaction pooler address (hidden, then Enter): ").strip()
    if PLACEHOLDER in url:
        url = url.replace(PLACEHOLDER, quote(getpass.getpass("Database password (hidden, then Enter): "), safe=""))
    return url


class Command(BaseCommand):
    help = "Copy the live database into a dated SQLite file, then verify every row."

    def add_arguments(self, parser):
        parser.add_argument("--folder", type=Path, default=DEFAULT_FOLDER, help='default: "Vitality backups" in your home folder')
        parser.add_argument("--local", action="store_true", help="back up the database this app is using now, without asking")

    def handle(self, *args, folder, local, **options):
        if local:
            return self.save("default", folder)
        url = ask_for_address()
        try:
            with live_connection(url) as source:
                self.save(source, folder)
        except ValueError as e:              # its message never repeats the address
            raise CommandError(str(e)) from None
        except OperationalError as e:
            reason = "the password was rejected" if "password authentication failed" in str(e) else "no answer from the server"
            raise CommandError(f"Couldn't connect: {reason}. Nothing was saved.") from None

    def save(self, source, folder):
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        name = folder / f"vitality-{timezone.localtime():%Y-%m-%d-%H%M%S}.sqlite3"
        if name.exists():
            raise CommandError(f"{name} already exists. Nothing was saved.")
        with tempfile.TemporaryDirectory(dir=folder) as work:      # a failed backup never looks like a finished one
            part = Path(work) / "part.sqlite3"
            with dbcopy.sqlite_connection(TARGET, part):
                self.copy_all(source)
            os.chmod(part, 0o600)
            os.link(part, name)              # unlike a rename, this can't replace an existing file
        self.stdout.write(self.style.SUCCESS(f"Backup complete: {name}"))

    def copy_all(self, source):
        with transaction.atomic(using=source):
            if connections[source].vendor == "postgresql":
                with connections[source].cursor() as c:
                    c.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            models = self.make_tables_like(source)
            with transaction.atomic(using=TARGET):
                for model in models:                     # migrations may add starter rows; keep only live ones
                    model.objects.using(TARGET).all().delete()
                for model in models:
                    n = dbcopy.copy_model(model, source, TARGET)
                    self.stdout.write(f"  {model.__name__:<18} {n:>6} rows, all match")

    def make_tables_like(self, source):
        """Build the backup's tables at the live database's version, so a backup also works just before an update.
        Returns the models as they were at that version."""
        loader = MigrationExecutor(connections[source]).loader
        applied = set(loader.applied_migrations)
        if applied - set(loader.disk_migrations):
            raise CommandError("That database is newer than this code. Switch to the branch that is live, then try again.")
        others = [node for node in loader.graph.leaf_nodes() if node[0] != "tracker"]
        ours = [node for node in loader.graph.forwards_plan(loader.graph.leaf_nodes("tracker")[0])
                if node[0] == "tracker" and node in applied]
        if not ours or not applied.issuperset(others):
            raise CommandError("That doesn't look like a Vitality database. Nothing was saved.")
        for app, name in [*others, ours[-1]]:
            call_command("migrate", app, name, database=TARGET, verbosity=0)
        apps = loader.project_state([*others, ours[-1]]).apps
        return [apps.get_model("auth", "User"), *apps.get_app_config("tracker").get_models()]
