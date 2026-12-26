"""One row per set.

The old columns are renamed to legacy_* and kept as a safety copy; a later migration removes them.
"""
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("tracker", "0008_profile_timezone"),
    ]

    operations = [
        migrations.RenameField("liftentry", "weight", "legacy_weight"),
        migrations.RenameField("liftentry", "reps", "legacy_reps"),
        migrations.RenameField("liftentry", "sets", "legacy_sets"),
        migrations.AlterField("liftentry", "legacy_weight",
                              models.DecimalField(decimal_places=2, max_digits=6, null=True, blank=True, editable=False)),
        migrations.AlterField("liftentry", "legacy_reps", models.PositiveIntegerField(null=True, blank=True, editable=False)),
        migrations.AlterField("liftentry", "legacy_sets", models.PositiveIntegerField(null=True, blank=True, editable=False)),
        migrations.CreateModel(
            name="LiftSet",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("order", models.PositiveSmallIntegerField()),
                ("weight", models.DecimalField(decimal_places=2, max_digits=6)),
                ("reps", models.PositiveIntegerField()),
                ("rir", models.PositiveSmallIntegerField(blank=True, null=True)),
                ("is_warmup", models.BooleanField(default=False)),
                ("entry", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="sets", to="tracker.liftentry")),
            ],
            options={
                "ordering": ["order"],
                "constraints": [models.UniqueConstraint(fields=("entry", "order"), name="uniq_liftset_entry_order")],
            },
        ),
    ]
