from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.views.decorators.http import require_POST

from .models import Workout, Exercise, LiftEntry
from .forms import WorkoutForm, LiftEntryForm, SignUpForm
from . import evidence, timezones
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


def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username", "")
        password = request.POST.get("password", "")
        if is_blocked(request, username):
            messages.error(request, "Too many login attempts. Wait 15 minutes, then try again.")
            return render(request, "login.html", status=429)
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            _save_detected_timezone(user, request.POST.get("timezone"))
            return redirect("dashboard")
        messages.error(request, "Invalid username or password.")
    return render(request, "login.html")


@require_POST       # a plain link could be triggered by another site
def logout_view(request):
    logout(request)
    return redirect("home")


def _dashboard_page(request, status=200):
    workouts = Workout.objects.filter(user=request.user).order_by("name")
    recent = LiftEntry.objects.filter(user=request.user)[:10]
    return render(request, "dashboard.html", {"workouts": workouts, "recent": recent}, status=status)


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
            try:
                w.save()
                return redirect("dashboard")
            except:
                messages.error(request, "Workout name already exists.")
    else:
        form = WorkoutForm()
    return render(request, "create_workout.html", {"form": form})


def _workout_page(request, workout, form, status=200):
    entries = LiftEntry.objects.filter(user=request.user, workout=workout).select_related("exercise")[:50]
    logged = {norm(e.exercise.name) for e in entries}
    plan = list(workout.plan.all())
    for p in plan:
        p.done = norm(p.name) in logged
        p.evidence = evidence.for_exercise(p.library_id)
    return render(request, "workout_detail.html", {
        "workout": workout, "entries": entries, "form": form, "plan": plan,
        "plan_done": sum(p.done for p in plan),
    }, status=status)


@login_required
def workout_detail(request, workout_id):
    workout = get_object_or_404(Workout, id=workout_id, user=request.user)
    return _workout_page(request, workout, LiftEntryForm())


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

    form = LiftEntryForm(request.POST)
    if not form.is_valid():
        # Show the same page again, so nothing the user typed is lost
        return _workout_page(request, workout, form, status=400)

    ex_name = form.cleaned_data["exercise_name"].strip()
    exercise, _ = Exercise.objects.get_or_create(user=request.user, name=ex_name)

    LiftEntry.objects.create(
        user=request.user,
        workout=workout,
        exercise=exercise,
        weight=form.cleaned_data["weight"],
        reps=form.cleaned_data["reps"],
        sets=form.cleaned_data["sets"],
    )

    return redirect("workout_detail", workout_id=workout.id)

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
