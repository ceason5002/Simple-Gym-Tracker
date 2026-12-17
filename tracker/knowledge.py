"""Coach knowledge docs: split markdown files into passages and sync them into KnowledgeChunk.

Each "## " section becomes one passage. Sections longer than MAX_WORDS are split on paragraph breaks, and
each extra piece repeats the previous paragraph for context (a small overlap). A file whose first line
contains "DRAFT" is marked draft; draft passages are only used when DEBUG is on (see assistant.retrieve).
"""
import re
from pathlib import Path

from django.conf import settings
from django.db import transaction

MAX_WORDS = 380
SKIP_HEADINGS = {"sources to verify"}
SKIP_FILES = {"readme.md"}


def knowledge_dir():
    return Path(getattr(settings, "COACH_KNOWLEDGE_DIR", settings.BASE_DIR / "docs" / "coach_knowledge"))


def _words(text):
    return len(text.split())


def _split_long(body):
    paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    pieces, cur = [], []
    for p in paras:
        if cur and _words("\n\n".join(cur + [p])) > MAX_WORDS:
            pieces.append("\n\n".join(cur))
            cur = [cur[-1]]          # overlap: carry the last paragraph into the next piece
        cur.append(p)
    if cur:
        pieces.append("\n\n".join(cur))
    return pieces


def _unwrap(body):
    """Join hard-wrapped lines inside a paragraph; keep "- " bullets on their own lines."""
    out = []
    for para in re.split(r"\n\s*\n", body):
        lines = []
        for line in para.splitlines():
            line = line.strip()
            if not line:
                continue
            if lines and not line.startswith("- "):
                lines[-1] += " " + line
            else:
                lines.append(line)
        if lines:
            out.append("\n".join(lines))
    return "\n\n".join(out)


def parse(text, source):
    """Returns a list of {source, position, title, heading, content, draft}."""
    lines = text.splitlines()
    draft = bool(lines) and "DRAFT" in lines[0]
    title = next((l[2:].strip() for l in lines if l.startswith("# ")), Path(source).stem.replace("-", " ").title())

    sections, heading, buf = [], None, []
    for line in lines:
        if line.startswith("## "):
            if heading is not None:
                sections.append((heading, "\n".join(buf)))
            heading, buf = line[3:].strip(), []
        elif heading is not None:
            buf.append(line)
    if heading is not None:
        sections.append((heading, "\n".join(buf)))

    chunks = []
    for heading, body in sections:
        if heading.lower() in SKIP_HEADINGS or not body.strip():
            continue
        for piece in _split_long(_unwrap(body)):
            chunks.append({"source": source, "position": len(chunks), "title": title[:200],
                           "heading": heading[:200], "content": piece, "draft": draft})
    return chunks


def load_dir(path=None):
    path = Path(path or knowledge_dir())
    out = []
    for f in sorted(path.glob("*.md")):
        if f.name.lower() not in SKIP_FILES:
            out.extend(parse(f.read_text(encoding="utf-8"), f.name))
    return out


@transaction.atomic
def sync(chunks):
    """Upsert chunks and delete ones that no longer exist. Returns counts. Safe to run repeatedly."""
    from .models import KnowledgeChunk

    fields = ("title", "heading", "content", "draft")
    existing = {(c.source, c.position): c for c in KnowledgeChunk.objects.all()}
    created = updated = 0
    seen = set()
    for c in chunks:
        key = (c["source"], c["position"])
        seen.add(key)
        row = existing.get(key)
        if row is None:
            KnowledgeChunk.objects.create(**c)
            created += 1
        elif any(getattr(row, f) != c[f] for f in fields):
            for f in fields:
                setattr(row, f, c[f])
            row.embedding = None      # content changed, so any stored vector is stale
            row.save()
            updated += 1
    stale = [row.pk for key, row in existing.items() if key not in seen]
    KnowledgeChunk.objects.filter(pk__in=stale).delete()
    return {"created": created, "updated": updated, "deleted": len(stale), "total": len(chunks)}
