"""Tools the AI coach can call (Groq / OpenAI-style function calling).

The model asks for a tool by name with JSON arguments; Django runs the query here and sends the result
back. Every handler validates its arguments, caps result sizes and returns plain JSON-safe dicts.

Guest tools only read the shared exercise library and food database. User tools read the signed-in
user's own lifts and are refused for anyone who is not logged in, whatever the request says.
"""
import json
import logging

from django.utils import timezone

from . import coach, evidence, nutrition
from .timezones import local_day
from .workout_library import EXERCISES, GROUPS, PROGRAMS, alternatives, match_exercise

log = logging.getLogger(__name__)

MAX_ROUNDS = 3
GUEST_TOOLS = ("find_exercises", "exercise_details", "food_macros")
USER_TOOLS = ("my_recent_lifts", "my_next_workout")

MUSCLE_ALIASES = {
    "pecs": "chest", "pec": "chest", "lats": "back", "lat": "back", "delts": "shoulders", "delt": "shoulders",
    "shoulder": "shoulders", "bicep": "biceps", "tricep": "triceps", "quad": "quads", "quadriceps": "quads",
    "hamstring": "hamstrings", "hammies": "hamstrings", "glute": "glutes", "butt": "glutes", "calf": "calves",
    "abs": "core", "ab": "core", "abdominals": "core",
}
EQUIPMENT = sorted({e["equipment"] for e in EXERCISES.values()})


class ToolError(ValueError):
    """Bad arguments from the model. The message is sent back to it so it can retry."""


def _text(args, key, max_len, required=True):
    v = args.get(key)
    if v is None or (isinstance(v, str) and not v.strip()):
        if required:
            raise ToolError(f"'{key}' is required.")
        return None
    if not isinstance(v, str):
        raise ToolError(f"'{key}' must be a string.")
    v = v.strip()
    if len(v) > max_len:
        raise ToolError(f"'{key}' must be at most {max_len} characters.")
    return v


def _limit(args, default, hi):
    v = args.get("limit", default)
    if v is None:
        return default
    if isinstance(v, bool) or not isinstance(v, (int, float)) or int(v) != v:
        raise ToolError("'limit' must be a whole number.")
    return max(1, min(int(v), hi))


def _num(v):
    return None if v is None else float(v)


# ---------------------------------------------------------------------------
# Guest tools
# ---------------------------------------------------------------------------

def find_exercises(args, user=None):
    raw = _text(args, "muscle", 30).lower()
    muscle = MUSCLE_ALIASES.get(raw, raw)
    if muscle not in GROUPS:
        muscle = next((k for k, label in GROUPS.items() if label.lower() == muscle), None)
    if not muscle:
        raise ToolError(f"Unknown muscle. Use one of: {', '.join(GROUPS)}.")
    equipment = _text(args, "equipment", 20, required=False)
    if equipment:
        equipment = equipment.lower()
        if equipment not in EQUIPMENT:
            raise ToolError(f"Unknown equipment. Use one of: {', '.join(EQUIPMENT)}.")
    limit = _limit(args, 8, 12)

    rows = []
    for role in ("primary", "secondary"):
        for e in EXERCISES.values():
            hit = e["primary"] == muscle if role == "primary" else muscle in e["secondary"]
            if hit and (not equipment or e["equipment"] == equipment):
                rows.append({"name": e["name"], "equipment": e["equipment"], "role": role})
    return {"muscle": GROUPS[muscle], "exercises": rows[:limit], "total": len(rows)}


def exercise_details(args, user=None):
    name = _text(args, "name", 80)
    ex_id = match_exercise(name)
    if not ex_id:
        return {"found": False, "message": f"'{name}' is not in the Vitality exercise library."}
    e = EXERCISES[ex_id]
    out = {
        "found": True, "name": e["name"], "equipment": e["equipment"],
        "primary_muscle": GROUPS[e["primary"]], "secondary_muscles": [GROUPS[g] for g in e["secondary"]],
        "also_called": e["aliases"][:6],
        "alternatives": [EXERCISES[a]["name"] for a in alternatives(ex_id, limit=4)],
        "weight_increment_lb": float(coach.increment_for(ex_id)),
        "programs": sorted({p["name"] for p in PROGRAMS.values() for d in p["days"]
                            for (x, _s, _r) in d["exercises"] if x == ex_id}),
    }
    research = evidence.for_exercise(ex_id)
    if research:
        out["research"] = {k: research[k] for k in ("cite", "kind", "finding", "how", "url")}
    return out


def food_macros(args, user=None):
    query = _text(args, "query", 80)
    if len(query) < 2:
        raise ToolError("'query' must be at least 2 characters.")
    limit = _limit(args, 5, 8)
    try:
        foods = nutrition.search_usda(query, limit=limit)
    except nutrition.FoodLookupError as exc:
        return {"error": f"Food search is unavailable right now ({exc})."}
    keep = ("name", "brand", "serving_desc", "calories", "protein", "carbs", "fat")
    return {"query": query, "source": "USDA FoodData Central", "foods": [{k: f[k] for k in keep} for f in foods]}


# ---------------------------------------------------------------------------
# User tools (always scoped to the signed-in user)
# ---------------------------------------------------------------------------

def _entries(user):
    from .models import LiftEntry
    return LiftEntry.objects.with_sets(user=user)


def _set_dict(s):
    out = {"weight_lb": float(s.weight), "reps": s.reps}
    if s.rir is not None:
        out["reps_in_reserve"] = s.rir
    if s.is_warmup:
        out["warmup"] = True
    return out


def my_recent_lifts(args, user):
    exercise = _text(args, "exercise", 80, required=False)
    limit = _limit(args, 10, 20)
    qs = _entries(user)
    target = None
    if exercise:
        target = match_exercise(exercise)
        if target:
            ids = [e.pk for e in qs.only("pk", "exercise__name") if match_exercise(e.exercise.name) == target]
            qs = qs.filter(pk__in=ids)
        else:
            qs = qs.filter(exercise__name__icontains=exercise)
    rows = list(qs.order_by("-logged_at")[:limit])
    out = {
        "lifts": [{"date": local_day(e.logged_at).isoformat(), "exercise": e.exercise.name,
                   "sets": [_set_dict(s) for s in e.sets.all()]} for e in rows],
    }
    if target and rows:
        hist = next(iter(coach.build_history(list(qs)).values()), None)
        tip = coach.tip_for(hist) if hist else None
        if tip:
            out["tip"] = {"title": tip["title"], "detail": tip["detail"], "next_weight_lb": _num(tip["next_weight"])}
    if not rows:
        out["message"] = "No matching lifts logged yet."
    return out


def my_next_workout(args, user):
    profile = getattr(user, "profile", None)
    program_id = getattr(profile, "active_program", "ppl")
    program_id = program_id if program_id in PROGRAMS else "ppl"
    histories = coach.build_history(list(_entries(user)))
    day, reason = coach.next_day(program_id, histories, timezone.localdate())
    plan = coach.plan_for_day(day, histories)
    return {
        "program": PROGRAMS[program_id]["name"], "day": day["name"], "reason": reason,
        "exercises": [{"name": r["name"], "sets": r["sets"], "reps": r["reps"],
                       "suggested_weight_lb": _num(r["suggested_weight"]), "note": r["note"]} for r in plan],
    }


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

def _schema(name, description, properties, required=()):
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": properties, "required": list(required),
                       "additionalProperties": False},
    }}


LIMIT = {"type": "integer", "minimum": 1, "maximum": 12}

TOOLS = {
    "find_exercises": (find_exercises, _schema(
        "find_exercises", "List exercises from the Vitality library that train a muscle group.",
        {"muscle": {"type": "string", "enum": list(GROUPS)},
         "equipment": {"type": "string", "enum": EQUIPMENT}, "limit": LIMIT}, ["muscle"])),
    "exercise_details": (exercise_details, _schema(
        "exercise_details", "Muscles, equipment, alternatives, programs and research for one exercise.",
        {"name": {"type": "string", "description": "Exercise name, e.g. 'incline bench'."}}, ["name"])),
    "food_macros": (food_macros, _schema(
        "food_macros", "Look up calories, protein, carbs and fat per serving in USDA FoodData Central.",
        {"query": {"type": "string", "description": "Food name, e.g. 'greek yogurt'."},
         "limit": {"type": "integer", "minimum": 1, "maximum": 8}}, ["query"])),
    "my_recent_lifts": (my_recent_lifts, _schema(
        "my_recent_lifts", "The signed-in user's most recent logged lifts, set by set, optionally for one exercise, "
        "with a progression tip for that exercise.",
        {"exercise": {"type": "string"}, "limit": {"type": "integer", "minimum": 1, "maximum": 20}})),
    "my_next_workout": (my_next_workout, _schema(
        "my_next_workout", "Which day of the user's program to train next, why, and suggested weights.", {})),
}


def allowed_tools(user):
    authed = bool(user is not None and getattr(user, "is_authenticated", False))
    return GUEST_TOOLS + USER_TOOLS if authed else GUEST_TOOLS


def specs(user):
    return [TOOLS[n][1] for n in allowed_tools(user)]


def run(name, arguments, user):
    """Run one tool call. Never raises: errors come back as {"error": ...} for the model to read."""
    if name not in TOOLS:
        return {"error": f"Unknown tool '{name}'."}
    if name not in allowed_tools(user):
        return {"error": "That tool needs a signed-in user."}
    try:
        args = json.loads(arguments or "{}") if isinstance(arguments, str) else (arguments or {})
    except ValueError:
        return {"error": "Arguments must be a JSON object."}
    if not isinstance(args, dict):
        return {"error": "Arguments must be a JSON object."}
    try:
        return TOOLS[name][0](args, user)
    except ToolError as exc:
        return {"error": str(exc)}
    except Exception:
        log.exception("coach tool %s failed", name)
        return {"error": "The tool failed. Answer without it."}
