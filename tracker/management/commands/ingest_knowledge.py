from django.core.management.base import BaseCommand

from tracker import knowledge


class Command(BaseCommand):
    help = "Split docs/coach_knowledge/*.md into passages for the coach. Safe to run repeatedly."

    def add_arguments(self, parser):
        parser.add_argument("--path", help="Folder of .md files (default: docs/coach_knowledge).")

    def handle(self, *args, **opts):
        chunks = knowledge.load_dir(opts.get("path"))
        counts = knowledge.sync(chunks)
        drafts = sum(1 for c in chunks if c["draft"])
        self.stdout.write(self.style.SUCCESS(
            f"{counts['total']} passages ({drafts} from DRAFT files): "
            f"{counts['created']} new, {counts['updated']} changed, {counts['deleted']} removed."))
