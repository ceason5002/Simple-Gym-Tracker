from itertools import groupby

from django.db import models, transaction
from django.contrib.auth.models import User

SPLITS = [
    ("upper", "Upper"), ("lower", "Lower"), ("push", "Push"), ("pull", "Pull"), ("legs", "Legs"), ("chest", "Chest"),
    ("back", "Back"), ("shoulders", "Shoulders"), ("arms", "Arms"), ("full_body", "Full body"),
]


class Workout(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="workouts")
    name = models.CharField(max_length=80)
    split = models.CharField(max_length=12, choices=SPLITS, blank=True)     # blank = none; see splits.py
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "name")

    def __str__(self):
        return f"{self.user.username} - {self.name}"

class Exercise(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="exercises")
    name = models.CharField(max_length=80)

    class Meta:
        unique_together = ("user", "name")

    def __str__(self):
        return f"{self.user.username} - {self.name}"

class LiftEntryManager(models.Manager):
    def with_sets(self, **filters):
        """Lifts with their exercise and sets loaded, so looping over them makes no extra queries."""
        return self.filter(**filters).select_related("exercise").prefetch_related("sets")

    def log(self, *, user, workout, exercise, sets):
        """Save one lift and its sets. sets: list of {weight, reps, rir?, is_warmup?} in the order performed."""
        with transaction.atomic():
            entry = self.create(user=user, workout=workout, exercise=exercise)
            entry.replace_sets(sets)
        return entry


class LiftEntry(models.Model):
    """One exercise performed in one workout. The weights and reps are in its LiftSet rows (entry.sets)."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="lift_entries")
    workout = models.ForeignKey(Workout, on_delete=models.CASCADE, related_name="entries")
    exercise = models.ForeignKey(Exercise, on_delete=models.CASCADE, related_name="entries")
    logged_at = models.DateTimeField(auto_now_add=True)

    # Safety copy from before sets had their own rows (migration 0010). Not read by the app; to be removed.
    legacy_weight = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, editable=False)
    legacy_reps = models.PositiveIntegerField(null=True, blank=True, editable=False)
    legacy_sets = models.PositiveIntegerField(null=True, blank=True, editable=False)

    objects = LiftEntryManager()

    class Meta:
        ordering = ["-logged_at"]

    def replace_sets(self, rows):
        """Swap in a new list of sets. The safety copy no longer describes an edited lift, so it is cleared."""
        with transaction.atomic():
            self.sets.all().delete()
            LiftSet.objects.bulk_create([LiftSet(
                entry=self, order=i, weight=r["weight"], reps=r["reps"], rir=r.get("rir"),
                is_warmup=bool(r.get("is_warmup")),
            ) for i, r in enumerate(rows, 1)])
            self.legacy_weight = self.legacy_reps = self.legacy_sets = None
            self.save(update_fields=["legacy_weight", "legacy_reps", "legacy_sets"])

    def working_sets(self):
        return [s for s in self.sets.all() if not s.is_warmup]

    @property
    def sets_text(self):
        """Sets grouped by weight: "135 × 8, 8, 6 · 145 × 5"."""
        return " · ".join(
            f"{'warm-up ' if warmup else ''}{weight} × " + ", ".join(str(s.reps) for s in group)
            for (warmup, weight), group in groupby(self.sets.all(), key=lambda s: (s.is_warmup, s.weight_text)))

    @property
    def rir_text(self):
        """Reps in reserve of each working set, e.g. "2, 1, 0" ("-" where not given). Empty if none were given."""
        rirs = [s.rir for s in self.working_sets()]
        return ", ".join("-" if r is None else str(r) for r in rirs) if any(r is not None for r in rirs) else ""


class LiftSet(models.Model):
    """One set. Its owner is entry.user, so always reach sets through an entry filtered by user."""
    entry = models.ForeignKey(LiftEntry, on_delete=models.CASCADE, related_name="sets")
    order = models.PositiveSmallIntegerField()                       # 1, 2, 3...
    weight = models.DecimalField(max_digits=6, decimal_places=2)
    reps = models.PositiveIntegerField()
    rir = models.PositiveSmallIntegerField(null=True, blank=True)    # reps in reserve: how many more were possible
    is_warmup = models.BooleanField(default=False)

    class Meta:
        ordering = ["order"]
        constraints = [models.UniqueConstraint(fields=["entry", "order"], name="uniq_liftset_entry_order")]

    @property
    def weight_text(self):
        """Weight without padding zeros: 450.00 -> "450", 132.50 -> "132.5"."""
        return f"{self.weight.normalize():f}"

class ManualMax(models.Model):
    """A best lift the user typed in, for example from before they used the app. Logged lifts are never stored here."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="manual_maxes")
    exercise = models.ForeignKey(Exercise, on_delete=models.CASCADE, related_name="manual_maxes")
    weight = models.DecimalField(max_digits=6, decimal_places=2)
    reps = models.PositiveIntegerField()
    date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-id"]


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    theme = models.CharField(max_length=30, default="dark_gray")
    custom_theme = models.JSONField(default=dict, blank=True)   # {bg, card, text, accent}, see theme.clean_custom
    timezone = models.CharField(max_length=64, blank=True)   # e.g. "America/New_York"; blank = settings.TIME_ZONE
    active_program = models.CharField(max_length=30, default="ppl")   # key in workout_library.PROGRAMS
    weekly_target = models.PositiveSmallIntegerField(default=3)       # training days a week for the streak (streaks.py)

    def __str__(self):
        return self.user.username

# ---------------------------------------------------------------------------
# NutrientAI
# ---------------------------------------------------------------------------

class NutritionProfile(models.Model):
    SEX_CHOICES = [("male", "Male"), ("female", "Female")]
    ACTIVITY_CHOICES = [
        ("sedentary", "Sedentary (little exercise)"),
        ("light", "Light (1-3 days/week)"),
        ("moderate", "Moderate (3-5 days/week)"),
        ("active", "Active (6-7 days/week)"),
        ("very_active", "Very active (hard training or physical job)"),
    ]
    GOAL_CHOICES = [("lose", "Lose weight"), ("maintain", "Maintain weight"), ("gain", "Gain weight")]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="nutrition")
    sex = models.CharField(max_length=6, choices=SEX_CHOICES, blank=True)
    age = models.PositiveSmallIntegerField(null=True, blank=True)
    height_in = models.DecimalField("Height (inches)", max_digits=5, decimal_places=1, null=True, blank=True)
    weight_lb = models.DecimalField("Weight (lb)", max_digits=5, decimal_places=1, null=True, blank=True)
    activity = models.CharField(max_length=12, choices=ACTIVITY_CHOICES, default="moderate")
    goal = models.CharField(max_length=8, choices=GOAL_CHOICES, default="maintain")

    # Optional manual overrides; blank means "use the calculated value"
    calorie_override = models.PositiveIntegerField(null=True, blank=True)
    protein_override = models.PositiveIntegerField(null=True, blank=True)
    carbs_override = models.PositiveIntegerField(null=True, blank=True)
    fat_override = models.PositiveIntegerField(null=True, blank=True)
    water_override_oz = models.PositiveIntegerField(null=True, blank=True)

    def __str__(self):
        return f"{self.user.username} nutrition"


class SavedFood(models.Model):
    SOURCE_CHOICES = [("usda", "USDA"), ("off", "Open Food Facts"), ("manual", "Manual")]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="saved_foods")
    name = models.CharField(max_length=120)
    brand = models.CharField(max_length=120, blank=True)
    barcode = models.CharField(max_length=32, blank=True)
    serving_desc = models.CharField(max_length=80, default="1 serving")
    calories = models.DecimalField(max_digits=7, decimal_places=1)
    protein = models.DecimalField(max_digits=6, decimal_places=1)
    carbs = models.DecimalField(max_digits=6, decimal_places=1)
    fat = models.DecimalField(max_digits=6, decimal_places=1)
    source = models.CharField(max_length=8, choices=SOURCE_CHOICES, default="manual")
    source_id = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.user.username} - {self.name}"


class FoodLogEntry(models.Model):
    """A logged food. Macros are copied in (per serving) so later edits to a saved food don't rewrite history."""
    MEAL_CHOICES = [("breakfast", "Breakfast"), ("lunch", "Lunch"), ("dinner", "Dinner"), ("snack", "Snacks")]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="food_log")
    date = models.DateField(db_index=True)
    meal = models.CharField(max_length=10, choices=MEAL_CHOICES, default="snack")
    name = models.CharField(max_length=120)
    brand = models.CharField(max_length=120, blank=True)
    serving_desc = models.CharField(max_length=80, default="1 serving")
    servings = models.DecimalField(max_digits=6, decimal_places=2, default=1)
    calories = models.DecimalField(max_digits=7, decimal_places=1)
    protein = models.DecimalField(max_digits=6, decimal_places=1)
    carbs = models.DecimalField(max_digits=6, decimal_places=1)
    fat = models.DecimalField(max_digits=6, decimal_places=1)
    source = models.CharField(max_length=8, default="manual")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]


class WaterLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="water_log")
    date = models.DateField(db_index=True)
    amount_oz = models.DecimalField(max_digits=5, decimal_places=1)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]


# ---------------------------------------------------------------------------
# Suggested workouts
# ---------------------------------------------------------------------------

class PlannedExercise(models.Model):
    """An exercise suggested for a workout started from a program (a checklist on the workout page)."""
    workout = models.ForeignKey(Workout, on_delete=models.CASCADE, related_name="plan")
    library_id = models.CharField(max_length=40, blank=True)
    name = models.CharField(max_length=80)
    sets = models.PositiveSmallIntegerField(default=3)
    reps = models.CharField(max_length=12, default="8-12")
    suggested_weight = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    note = models.CharField(max_length=140, blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order"]


class VideoCache(models.Model):
    """YouTube search results, cached so the free API quota (about 100 searches/day) goes a long way."""
    query = models.CharField(max_length=120, unique=True)
    results = models.JSONField(default=list)
    fetched_at = models.DateTimeField(auto_now=True)


class KnowledgeChunk(models.Model):
    """One passage of a coach knowledge doc (docs/coach_knowledge/*.md), written by `manage.py ingest_knowledge`.

    Retrieval is BM25 keyword search, so `embedding` stays empty for now. It is here so vector search can be
    added later without another schema change.
    """
    source = models.CharField(max_length=120)          # file name, e.g. "training-splits.md"
    position = models.PositiveSmallIntegerField()      # order within the file
    title = models.CharField(max_length=200)           # doc title from the "# " line
    heading = models.CharField(max_length=200)         # section from the "## " line
    content = models.TextField()
    draft = models.BooleanField(default=True)          # file still starts with a DRAFT line
    embedding = models.JSONField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["source", "position"]
        constraints = [models.UniqueConstraint(fields=["source", "position"], name="uniq_chunk_source_position")]

    def __str__(self):
        return f"{self.source} #{self.position}: {self.heading}"
