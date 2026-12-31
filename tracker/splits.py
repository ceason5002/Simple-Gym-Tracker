"""Splits (Upper, Push, Chest...): naming a workout's split, finding the last such day, and copying it as a plan."""
import datetime as dt
import re

from django.utils import timezone

from . import coach
from .models import SPLITS, LiftEntry, PlannedExercise, Workout
from .timezones import local_day
from .workout_library import exact_key, library_id_for

SPLIT_NAMES = dict(SPLITS)
_WORDS = {
    "upper": "upper", "lower": "lower", "push": "push", "pull": "pull", "leg": "legs", "legs": "legs",
    "chest": "chest", "back": "back", "shoulder": "shoulders", "shoulders": "shoulders", "arm": "arms", "arms": "arms",
}


def guess(name):
    """The split a workout name clearly states, or "" when it names none or several ("Back + Chest")."""
    text = (name or "").lower()
    found = {_WORDS[w] for w in re.findall(r"[a-z]+", text) if w in _WORDS}
    if re.search(r"\b(full|whole|total)[\s-]*body\b", text):
        found.add("full_body")
    return found.pop() if len(found) == 1 else ""


def day_start(day):
    """Midnight at the start of a date, in the user's time zone."""
    return timezone.make_aware(dt.datetime.combine(day, dt.time.min))


def on_day(lifts, day):
    """Only the lifts logged on this date, in the order done."""
    return (lifts.filter(logged_at__gte=day_start(day), logged_at__lt=day_start(day + dt.timedelta(days=1)))
            .order_by("logged_at", "id"))


def last_day(user, split, before):
    """(date, lifts in the order done) of the latest day before `before` with lifts in this split, or None."""
    lifts = LiftEntry.objects.with_sets(user=user, workout__split=split)
    newest = lifts.filter(logged_at__lt=day_start(before)).order_by("-logged_at").first()
    if not newest:
        return None
    day = local_day(newest.logged_at)
    return day, list(on_day(lifts, day))


def last_days(user, today):
    """The latest earlier day of every split the user has trained, newest first."""
    used = LiftEntry.objects.filter(user=user).exclude(workout__split="").order_by().values_list("workout__split", flat=True).distinct()
    found = [(split, last_day(user, split, today)) for split in used]
    rows = [{"split": s, "name": SPLIT_NAMES.get(s, s), "day": d[0], "exercises": exercise_names(d[1])} for s, d in found if d]
    return sorted(rows, key=lambda r: r["day"], reverse=True)


def exercise_names(lifts):
    names = {}
    for e in lifts:
        names.setdefault(exact_key(e.exercise.name), e.exercise.name)
    return list(names.values())


def copy_plan(workout, lifts, histories):
    """Add a checklist to `workout` from earlier lifts. These are new rows, so the earlier day can't change."""
    groups = {}
    for e in lifts:                      # the same exercise logged twice in a day becomes one line
        groups.setdefault(exact_key(e.exercise.name), []).append(e)
    plan = []
    for i, entries in enumerate(groups.values()):
        name = entries[0].exercise.name
        sets = [s for e in entries for s in e.working_sets()] or [s for e in entries for s in e.sets.all()]
        if not sets:
            continue
        reps = [s.reps for s in sets]
        library_id = library_id_for(name)
        note = "Last: " + " · ".join(e.sets_text for e in entries)
        history = histories.get(coach.history_key(name))
        tip = coach.tip_for(history) if history else None
        if tip and tip["kind"] in ("add", "stalled"):
            note = f"{tip['title']} · {note}"
        plan.append(PlannedExercise(
            workout=workout, library_id=library_id, name=name, order=i, sets=min(len(sets), 20),
            reps=str(reps[0]) if len(set(reps)) == 1 else f"{min(reps)}-{max(reps)}",
            suggested_weight=max(s.weight for s in sets), note=note if len(note) <= 140 else note[:139] + "…"))
    PlannedExercise.objects.bulk_create(plan)
    return len(plan)


def new_workout(user, base, split):
    """Create a workout called `base`, or "base (2)" and so on when that name is taken."""
    name, n = base[:80], 2
    while True:
        # get_or_create, not "check then create": a double tap can take the name in between
        workout, created = Workout.objects.get_or_create(user=user, name=name, defaults={"split": split})
        if created:
            return workout
        name, n = f"{base[:74]} ({n})", n + 1
