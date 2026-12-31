"""Copy from last time, maxes and per-exercise progress pages."""
import datetime as dt

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import coach, evidence, lift_stats, muscle_map, splits
from .forms import MAX_SETS, MaxDateForm, MaxFormSet
from .formatting import short_date
from .models import Exercise, LiftEntry, ManualMax, Workout
from .timezones import local_day

RECENT_DAYS = 60        # how far back "exercises from my recent splits" looks


# ---------- splits ----------

def _copy(request, split, workout=None):
    """Copy the last day of `split` into `workout`, or into a new one."""
    found = splits.last_day(request.user, split, timezone.localdate()) if split in splits.SPLIT_NAMES else None
    if not found:
        messages.error(request, "There's no earlier day to copy yet. Log a workout with that split first.")
        return redirect("workout_detail", workout_id=workout.id) if workout else redirect("dashboard")
    day, lifts = found
    histories = coach.build_history(LiftEntry.objects.with_sets(user=request.user))
    with transaction.atomic():
        workout = workout or splits.new_workout(
            request.user, f"{splits.SPLIT_NAMES[split]} · {short_date(timezone.localdate())}", split)
        splits.copy_plan(workout, lifts, histories)
    messages.success(request, f"Copied from {short_date(day)}. Tap an exercise to log it.")
    return redirect("workout_detail", workout_id=workout.id)


@login_required
@require_POST
def copy_new(request):
    return _copy(request, request.POST.get("split", ""))


@login_required
@require_POST
def copy_into(request, workout_id):
    workout = get_object_or_404(Workout, id=workout_id, user=request.user)
    if workout.plan.exists() or workout.entries.exists():
        messages.error(request, "This workout already has exercises. Copy into a new one instead.")
        return redirect("workout_detail", workout_id=workout.id)
    return _copy(request, workout.split, workout)


@login_required
@require_POST
def set_split(request, workout_id):
    workout = get_object_or_404(Workout, id=workout_id, user=request.user)
    split = request.POST.get("split", "")
    if split and split not in splits.SPLIT_NAMES:
        messages.error(request, "Pick a split from the list.")
    else:
        workout.split = split
        workout.save(update_fields=["split"])
        messages.success(request, "Split saved.")
    return redirect("workout_detail", workout_id=workout.id)


# ---------- maxes ----------

def _stats(user):
    return lift_stats.build(LiftEntry.objects.with_sets(user=user), ManualMax.objects.filter(user=user).select_related("exercise"))


def _recent_exercises(user, split):
    since = splits.day_start(timezone.localdate() - dt.timedelta(days=RECENT_DAYS))
    return splits.exercise_names(LiftEntry.objects.filter(user=user, workout__split=split, logged_at__gte=since)
                                 .select_related("exercise").order_by("logged_at", "id"))[:MAX_SETS]


@login_required
def maxes(request):
    if request.method == "POST":
        formset, date_form = MaxFormSet(request.POST, prefix="max"), MaxDateForm(request.POST)
        if all([formset.is_valid(), date_form.is_valid()]):
            rows = formset.rows()
            with transaction.atomic():
                for r in rows:
                    exercise = Exercise.objects.get_or_create(user=request.user, name=r["exercise_name"])[0]
                    ManualMax.objects.create(user=request.user, exercise=exercise, weight=r["weight"], reps=r["reps"],
                                             date=date_form.cleaned_data["date"])
            messages.success(request, f"Saved {len(rows)} max{'es' if len(rows) != 1 else ''}.")
            return redirect("maxes")
        template, status = "", 400
    else:
        template = request.GET.get("split", "")
        names = _recent_exercises(request.user, template) if template in splits.SPLIT_NAMES else []
        formset = MaxFormSet(prefix="max", initial=[{"exercise_name": n} for n in names])
        date_form, status = MaxDateForm(initial={"date": timezone.localdate()}), 200
    since = splits.day_start(timezone.localdate() - dt.timedelta(days=RECENT_DAYS))
    used = set(LiftEntry.objects.filter(user=request.user, logged_at__gte=since).order_by().values_list("workout__split", flat=True))
    return render(request, "maxes.html", {
        "stats": sorted(_stats(request.user).values(), key=lambda s: s.name.lower()),
        "manual": ManualMax.objects.filter(user=request.user).select_related("exercise"),
        "formset": formset, "date_form": date_form, "template": template,
        "templates": [(k, n) for k, n in splits.SPLIT_NAMES.items() if k in used],
        "study": evidence.STUDIES["one_rep_max"], "max_reps": lift_stats.E1RM_MAX_REPS,
    }, status=status)


@login_required
@require_POST
def delete_max(request, max_id):
    get_object_or_404(ManualMax, id=max_id, user=request.user).delete()
    messages.success(request, "Max removed.")
    return redirect("maxes")


# ---------- progress ----------

@login_required
def progress(request, exercise_id):
    exercise = get_object_or_404(Exercise, id=exercise_id, user=request.user)
    stats = _stats(request.user).get(lift_stats.exact_key(exercise.name)) or lift_stats.ExerciseStats(exercise.id, exercise.name)
    shown = stats.sessions[-30:]
    if stats.bodyweight:
        charts = [lift_stats.chart("Most reps in a set", [(s.date, s.top.reps) for s in shown], "reps"),
                  lift_stats.chart("Total reps", [(s.date, s.reps) for s in shown], "reps", bars=True)]
    else:
        charts = [lift_stats.chart("Top set", [(s.date, s.top.weight) for s in shown], "lb"),
                  lift_stats.chart("Estimated one-rep max", [(s.date, s.e1rm) for s in shown], "lb"),
                  lift_stats.chart("Volume (weight × reps)", [(s.date, s.volume) for s in shown], "lb", bars=True)]
    return render(request, "exercise_progress.html", {
        "stats": stats, "charts": [c for c in charts if c], "sessions": shown[::-1], "more": len(stats.sessions) - len(shown),
        "study": evidence.STUDIES["one_rep_max"], "max_reps": lift_stats.E1RM_MAX_REPS,
    })


# ---------- muscles worked ----------

@login_required
def muscles(request, workout_id):
    """One day of a workout, because the same workout can be logged on several days. ?day=2026-12-18, else the latest."""
    workout = get_object_or_404(Workout, id=workout_id, user=request.user)
    lifts = LiftEntry.objects.with_sets(user=request.user, workout=workout).order_by("logged_at", "id")
    days = sorted({local_day(e.logged_at) for e in lifts}, reverse=True)
    try:
        day = dt.date.fromisoformat(request.GET.get("day", ""))
    except ValueError:
        day = None
    day = day if day in days else (days[0] if days else None)
    shown = [e for e in lifts if local_day(e.logged_at) == day]
    rows, unmatched = muscle_map.muscles(shown)
    fatigue = []
    if shown:
        earlier = LiftEntry.objects.with_sets(user=request.user, logged_at__lt=shown[0].logged_at)
        typed_in = ManualMax.objects.filter(user=request.user, date__lt=day).select_related("exercise")
        fatigue = muscle_map.fatigue(shown, lift_stats.build(earlier, typed_in))
    return render(request, "muscles.html", {
        "workout": workout, "day": day, "days": days[:5], "rows": rows, "unmatched": unmatched, "fatigue": fatigue,
        "level": {r["key"]: r["level"] for r in rows}, "study": evidence.STUDIES["one_rep_max"],
    })
