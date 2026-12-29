"""Muscles worked in one workout, and an estimate of how much strength each exercise used up.

Works on plain data so it can be tested without the web layer. Nothing is stored.
"""
from . import lift_stats
from .workout_library import EXERCISES, GROUPS, exact_key, match_exercise

SECONDARY_SHARE = 0.5        # the same convention as coach.weekly_volume


def muscles(entries):
    """(rows, unmatched names). Rows have sets per muscle, most first; level is "primary" or "secondary"."""
    sets, primary, names, unmatched = dict.fromkeys(GROUPS, 0.0), set(), {g: [] for g in GROUPS}, []
    for e in entries:
        n, name = len(e.working_sets()), e.exercise.name
        if not n:
            continue
        ex_id = match_exercise(name)
        if not ex_id:
            if name not in unmatched:
                unmatched.append(name)
            continue
        ex = EXERCISES[ex_id]
        primary.add(ex["primary"])
        for g, share in [(ex["primary"], 1), *((g, SECONDARY_SHARE) for g in ex["secondary"])]:
            sets[g] += n * share
            if name not in names[g]:
                names[g].append(name)
    rows = [{"key": g, "label": GROUPS[g], "sets": sets[g], "level": "primary" if g in primary else "secondary",
             "exercises": names[g]} for g in GROUPS if sets[g]]
    return sorted(rows, key=lambda r: (r["level"] != "primary", -r["sets"])), unmatched


def fatigue(entries, before):
    """One row per exercise. entries: this workout, in the order done. before: lift_stats.build() of everything earlier.

    percent = max(0, (pre - post) / pre x 100), where pre is the best earlier estimated one-rep max and post is the
    estimate from the last working set. When either is missing, percent is None and `why` says what is missing."""
    groups = {}
    for e in entries:
        if e.working_sets():
            groups.setdefault(exact_key(e.exercise.name), []).append(e)
    rows = []
    for key, group in groups.items():
        last = [s for e in group for s in e.working_sets()][-1]
        pre = before[key].best_e1rm if key in before else None
        post = lift_stats.e1rm(last.weight, last.reps, last.rir)
        why = ""
        if last.weight <= 0:
            why = "no added weight, so there is no one-rep max to compare"
        elif last.rir is None:
            why = "add reps in reserve (RIR) to your last set"
        elif post is None:
            why = f"the last set was too long to estimate from (over {lift_stats.E1RM_MAX_REPS} reps, counting RIR)"
        elif pre is None:
            why = "no earlier max for this exercise yet"
        rows.append({"name": group[-1].exercise.name, "last": last, "pre": pre, "post": post, "why": why,
                     "percent": None if why else round(max(0, (pre - post) / pre * 100))})
    return rows
