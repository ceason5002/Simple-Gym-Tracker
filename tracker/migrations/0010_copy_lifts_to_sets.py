"""Copy every lift ("135 x 8, 3 sets") into that many identical sets. Reps in reserve stays blank: it was never asked."""
from django.db import migrations

MAX_SETS = 20      # older versions accepted any number, and one bad entry must not create a million rows


def copy_forward(apps, schema_editor):
    db = schema_editor.connection.alias        # not always "default": import_sqlite migrates a second database
    LiftEntry = apps.get_model("tracker", "LiftEntry").objects.using(db)
    LiftSet = apps.get_model("tracker", "LiftSet")
    batch = []
    for e in LiftEntry.filter(legacy_weight__isnull=False).order_by("pk").iterator():
        n = min(max(e.legacy_sets, 1), MAX_SETS)
        if n != e.legacy_sets:
            print(f"\n  Lift #{e.pk}: {e.legacy_sets} sets stored, copied as {n} (the original number is kept in legacy_sets)")
        batch += [LiftSet(entry_id=e.pk, order=i, weight=e.legacy_weight, reps=e.legacy_reps) for i in range(1, n + 1)]
        if len(batch) >= 500:
            LiftSet.objects.using(db).bulk_create(batch)
            batch = []
    LiftSet.objects.using(db).bulk_create(batch)


def copy_back(apps, schema_editor):
    """Undo: lifts logged or edited since then have no legacy values, so fill them from the best set."""
    db = schema_editor.connection.alias        # not always "default": import_sqlite migrates a second database
    LiftEntry = apps.get_model("tracker", "LiftEntry").objects.using(db)
    LiftSet = apps.get_model("tracker", "LiftSet")
    for e in LiftEntry.filter(legacy_weight__isnull=True):
        rows = list(LiftSet.objects.using(db).filter(entry_id=e.pk))
        rows = [s for s in rows if not s.is_warmup] or rows
        if not rows:
            e.delete()
            continue
        top = max(rows, key=lambda s: (s.weight, s.reps))
        e.legacy_weight, e.legacy_reps, e.legacy_sets = top.weight, top.reps, len(rows)
        e.save()


class Migration(migrations.Migration):

    dependencies = [
        ("tracker", "0009_lift_sets"),
    ]

    operations = [migrations.RunPython(copy_forward, copy_back)]
