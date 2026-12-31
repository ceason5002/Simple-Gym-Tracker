from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import IntegrityError, transaction
from django.db.models import Max
from django.db.models.functions import Coalesce
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.contrib.auth import authenticate, login, logout
from django.views.decorators.http import require_POST

from .models import SPLITS, Workout, Exercise, LiftEntry
from .forms import ExerciseNameForm, LiftEntryForm, SetFormSet, SignUpForm, WorkoutForm
from . import evidence, lift_stats, splits, streaks, timezones
from .login_limit import is_blocked
from .workout_library import norm
from .theme import THEMES, CUSTOM_DEFAULT, CUSTOM_FIELDS, STARTERS, clean_custom

def home(request):
    return render(request, "home.html")


def signup_view(request):
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Account created. Please log in.")
            return redirect("login")
    else:
        form = SignUpForm()
    return render(request, "signup.html", {"form": form})


def _save_detected_timezone(user, name):
    """Use the browser's time zone the first time only; after that the user's own setting wins."""
    name = timezones.clean(name)
    if name and not user.profile.timezone:
        user.profile.timezone = name
        user.profile.save(update_fields=["timezone"])


def _page_wanted(request):
    """The page that sent someone here to log in (?next=), only if it is on this site."""
    url = request.GET.get("next", "")
    return url if url_has_allowed_host_and_scheme(url, {request.get_host()}, require_https=request.is_secure()) else ""


def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username", "").replace("\0", "")      # Postgres refuses null characters
        password = request.POST.get("password", "")
        if is_blocked(request, username):
            messages.error(request, "Too many login attempts. Wait 15 minutes, then try again.")
            return render(request, "login.html", status=429)
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            _save_detected_timezone(user, request.POST.get("timezone"))
            return redirect(_page_wanted(request) or "dashboard")
        messages.error(request, "Invalid username or password.")
    return render(request, "login.html")


@require_POST       # a plain link could be triggered by another site
def logout_view(request):
    logout(request)
    return redirect("home")


WEEKDAYS = [("Mo", "Monday"), ("Tu", "Tuesday"), ("We", "Wednesday"), ("Th", "Thursday"), ("Fr", "Friday"),
            ("Sa", "Saturday"), ("Su", "Sunday")]


def _dashboard_page(request, status=200):
    # Most recently used first: Copy from last time adds a workout per training day, so the list grows
    workouts = list(Workout.objects.filter(user=request.user)
                    .annotate(used=Coalesce(Max("entries__logged_at"), "created_at")).order_by("-used", "name"))
    lifts, today = LiftEntry.objects.filter(user=request.user), timezone.localdate()
    cal = lift_stats.month_grid(lifts, today, request.GET.get("month"), request.GET.get("day"))
    day_lifts = []
    if cal["chosen"]:
        day_lifts = splits.on_day(LiftEntry.objects.with_sets(user=request.user), cal["chosen"]).select_related("exercise", "workout")
    return render(request, "dashboard.html", {
        "workouts": workouts[:4], "older_workouts": workouts[4:], "cal": cal, "day_lifts": day_lifts,
        "weekdays": WEEKDAYS, "streak": streaks.for_user(request.user, today), "target_choices": range(streaks.MIN_TARGET, streaks.MAX_TARGET + 1),
        "day_workouts": {e.workout_id: e.workout for e in day_lifts}.values(), "last_days": splits.last_days(request.user, today), "has_lifts": lifts.exists()}, status=status)


@login_required
def dashboard(request):
    return _dashboard_page(request)


@login_required
def create_workout(request):
    if request.method == "POST":
        form = WorkoutForm(request.POST)
        if form.is_valid():
            w = form.save(commit=False)
            w.user = request.user
            w.split = w.split or splits.guess(w.name)
            try:
                with transaction.atomic():
                    w.save()
                return redirect("dashboard")
            except IntegrityError:           # only the "one name per user" rule; anything else is a real error
                messages.error(request, "Workout name already exists.")
    else:
        form = WorkoutForm()
    return render(request, "create_workout.html", {"form": form})


def _workout_page(request, workout, quick=None, name_form=None, formset=None, status=200):
    """The workout page. Pass the submitted forms to show it again with errors: quick, or name_form + formset."""
    quick = quick or LiftEntryForm()
    entries = LiftEntry.objects.with_sets(user=request.user, workout=workout)[:50]
    logged = {norm(e.exercise.name) for e in entries}
    plan = list(workout.plan.all())
    for p in plan:
        p.done = norm(p.name) in logged
        p.evidence = evidence.for_exercise(p.library_id)
    return render(request, "workout_detail.html", {
        "workout": workout, "entries": entries, "plan": plan,
        "quick": quick, "name_form": name_form or quick, "formset": formset or SetFormSet(prefix="set"),
        "mode": "each" if formset else "quick",
        "plan_done": sum(p.done for p in plan), "splits": SPLITS,
        "copy_from": splits.last_day(request.user, workout.split, timezone.localdate())
                     if workout.split and not plan and not entries else None,
    }, status=status)


@login_required
def workout_detail(request, workout_id):
    workout = get_object_or_404(Workout, id=workout_id, user=request.user)
    return _workout_page(request, workout)


@login_required
def add_entry(request):
    if request.method != "POST":
        return redirect("dashboard")

    try:
        workout_id = int(request.POST.get("workout_id", ""))
    except ValueError:
        messages.error(request, "Open a workout first, then add the lift from there.")
        return _dashboard_page(request, status=400)
    workout = get_object_or_404(Workout, id=workout_id, user=request.user)

    # On errors, show the same page again so nothing the user typed is lost
    if request.POST.get("mode") == "each":
        form, formset = ExerciseNameForm(request.POST), SetFormSet(request.POST, prefix="set")
        if not all([form.is_valid(), formset.is_valid()]):
            return _workout_page(request, workout, name_form=form, formset=formset, status=400)
        rows = formset.rows()
    else:
        form = LiftEntryForm(request.POST)
        if not form.is_valid():
            return _workout_page(request, workout, quick=form, status=400)
        rows = form.rows()

    LiftEntry.objects.log(user=request.user, workout=workout, sets=rows,
                          exercise=_exercise(request.user, form.cleaned_data["exercise_name"]))
    return redirect("workout_detail", workout_id=workout.id)


def _exercise(user, name):
    return Exercise.objects.get_or_create(user=user, name=name)[0]


@login_required
def edit_entry(request, entry_id):
    entry = get_object_or_404(LiftEntry, id=entry_id, user=request.user)
    if request.method == "POST":
        form, formset = ExerciseNameForm(request.POST), SetFormSet(request.POST, prefix="set")
        if all([form.is_valid(), formset.is_valid()]):
            with transaction.atomic():
                entry.exercise = _exercise(request.user, form.cleaned_data["exercise_name"])
                entry.save(update_fields=["exercise"])
                entry.replace_sets(formset.rows())
            messages.success(request, "Lift updated.")
            return redirect("workout_detail", workout_id=entry.workout_id)
    else:
        form = ExerciseNameForm(initial={"exercise_name": entry.exercise.name})
        formset = SetFormSet(prefix="set", initial=[
            {"weight": s.weight_text, "reps": s.reps, "rir": s.rir, "is_warmup": s.is_warmup} for s in entry.sets.all()])
    return render(request, "edit_lift.html", {"entry": entry, "name_form": form, "formset": formset},
                  status=400 if formset.is_bound else 200)


@login_required
def delete_entry(request, entry_id):
    entry = get_object_or_404(LiftEntry, id=entry_id, user=request.user)
    if request.method == "POST":
        entry.delete()
        messages.success(request, "Lift deleted.")
        return redirect("workout_detail", workout_id=entry.workout_id)
    return render(request, "delete_lift.html", {"entry": entry})


@login_required
@require_POST
def set_timezone(request):
    name = timezones.clean(request.POST.get("timezone"))
    if not name:
        messages.error(request, "Pick a time zone from the list.")
        return _settings_page(request, status=400)
    request.user.profile.timezone = name
    request.user.profile.save(update_fields=["timezone"])
    messages.success(request, "Time zone saved.")
    return redirect("theme_settings")


@login_required
@require_POST
def set_weekly_target(request):
    choice = request.POST.get("target", "")
    if choice not in [str(n) for n in range(streaks.MIN_TARGET, streaks.MAX_TARGET + 1)]:
        messages.error(request, "Pick between 1 and 7 training days.")
        return _dashboard_page(request, status=400)
    request.user.profile.weekly_target = int(choice)
    request.user.profile.save(update_fields=["weekly_target"])
    messages.success(request, "Weekly target saved.")
    return redirect("dashboard")


def _settings_page(request, status=200, **changes):
    profile = request.user.profile
    current = profile.timezone or settings.TIME_ZONE
    return render(request, "theme_settings.html", {
        "themes": THEMES, "custom": profile.custom_theme or dict(CUSTOM_DEFAULT), "starters": STARTERS,
        "tab": "custom" if profile.theme == "custom" else "presets",
        "current_timezone": current,
        # keep an older saved name (such as "US/Eastern") selectable
        "timezones": [(n, n.replace("_", " ")) for n in sorted({*timezones.CHOICES, current})],
        **changes,
    }, status=status)


@login_required
def theme_settings(request):
    profile = request.user.profile
    if request.method == "POST":
        theme = request.POST.get("theme", "dark_gray")
        if theme == "custom":
            try:
                custom = clean_custom({f: request.POST.get(f) for f in CUSTOM_FIELDS})
            except ValueError as e:
                messages.error(request, str(e))
                return _settings_page(request, status=400, tab="custom",
                                      custom={f: request.POST.get(f, "") for f in CUSTOM_FIELDS})
            profile.custom_theme = custom
            profile.theme = "custom"
            profile.save()
            messages.success(request, "Custom theme saved.")
        elif theme in THEMES:
            profile.theme = theme
            profile.save()
            messages.success(request, "Theme updated.")
        return redirect("theme_settings")
    return _settings_page(request)
