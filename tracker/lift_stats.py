"""Records, progress over time and the training calendar, all worked out from logged sets.

Nothing here is stored, so correcting or deleting a lift corrects every record too."""
import calendar
import datetime as dt
from dataclasses import dataclass, field
from decimal import Decimal

from .formatting import short_date
from .splits import day_start
from .timezones import local_day
from .workout_library import exact_key

E1RM_MAX_REPS = 10      # evidence.STUDIES["one_rep_max"]: don't estimate from longer sets


def e1rm(weight, reps, rir=None):
    """Estimated one-rep max (Epley), or None for bodyweight and long sets. A true single is its own max."""
    total = reps + (rir or 0)
    if weight <= 0 or total > E1RM_MAX_REPS:
        return None
    return Decimal(weight) if total == 1 else Decimal(weight) * (30 + total) / 30


@dataclass
class Record:
    weight: Decimal
    reps: int
    date: dt.date
    manual: bool = False


@dataclass
class Session:
    """One exercise on one day."""
    date: dt.date
    sets: list = field(default_factory=list)

    @property
    def top(self):
        return max(self.sets, key=lambda s: (s.weight, s.reps))

    @property
    def e1rm(self):
        return max((v for v in (e1rm(s.weight, s.reps, s.rir) for s in self.sets) if v is not None), default=None)

    @property
    def volume(self):
        return sum(s.weight * s.reps for s in self.sets)

    @property
    def reps(self):
        return sum(s.reps for s in self.sets)


@dataclass
class ExerciseStats:
    exercise_id: int
    name: str
    sessions: list = field(default_factory=list)     # oldest first
    heaviest: Record | None = None
    most_reps: Record | None = None
    best_e1rm: Decimal | None = None

    @property
    def bodyweight(self):
        return not any(s.top.weight for s in self.sessions)

    def offer(self, weight, reps, date, rir=None, manual=False):
        r = Record(weight, reps, date, manual)
        if self.heaviest is None or (weight, reps) > (self.heaviest.weight, self.heaviest.reps):
            self.heaviest = r
        if self.most_reps is None or (reps, weight) > (self.most_reps.reps, self.most_reps.weight):
            self.most_reps = r
        est = e1rm(weight, reps, rir)
        if est is not None and (self.best_e1rm is None or est > self.best_e1rm):
            self.best_e1rm = est


def build(entries, manual=()):
    """{key: ExerciseStats} from logged lifts plus typed-in maxes. Warm-ups never count."""
    out = {}

    def stats(exercise):
        s = out.setdefault(exact_key(exercise.name), ExerciseStats(exercise.id, exercise.name))
        s.exercise_id, s.name = exercise.id, exercise.name       # the most recent spelling
        return s

    for m in sorted(manual, key=lambda m: m.date):
        stats(m.exercise).offer(m.weight, m.reps, m.date, manual=True)
    for e in sorted(entries, key=lambda e: (e.logged_at, e.id)):
        work = e.working_sets()
        if not work:
            continue
        day, st = local_day(e.logged_at), stats(e.exercise)
        if not st.sessions or st.sessions[-1].date != day:
            st.sessions.append(Session(day))
        st.sessions[-1].sets.extend(work)
        for s in work:
            st.offer(s.weight, s.reps, day, s.rir)
    return out


# ---------------------------------------------------------------------------
# Charts: plain coordinates for templates/_trend_chart.html
# ---------------------------------------------------------------------------

W, H, LEFT, RIGHT, TOP, BOTTOM = 320, 130, 10, 10, 22, 20


def chart(title, points, unit, bars=False):
    """points: [(date, value)] oldest first. Lines zoom to the data; bars always start at zero."""
    points = [(d, float(v)) for d, v in points if v is not None]
    if not points:
        return None
    values = [v for _, v in points]
    lo, hi = (0 if bars else min(values)), max(values)
    if hi == lo:
        lo, hi = lo - 1, hi + 1
    first, span = points[0][0], (points[-1][0] - points[0][0]).days
    n, slot = len(points), (W - LEFT - RIGHT) / len(points)
    marks = []
    for i, (day, v) in enumerate(points):
        x = LEFT + slot * (i + .5) if bars else LEFT + (W - LEFT - RIGHT) * ((day - first).days / span if span else .5)
        y = TOP + (H - TOP - BOTTOM) * (1 - (v - lo) / (hi - lo))
        marks.append({"x": round(x, 1), "y": round(y, 1), "date": day, "text": f"{v:,.0f} {unit}",
                      "h": round(H - BOTTOM - y, 1), "left": round(x - min(slot - 2, 24) / 2, 1)})
    return {"title": title, "marks": marks, "bars": bars, "w": W, "h": H, "base": H - BOTTOM, "last": marks[-1],
            "bar_w": round(max(1, min(slot - 2, 24)), 1), "line": " ".join(f"{m['x']},{m['y']}" for m in marks),
            "first_date": first, "last_date": points[-1][0], "many": n > 1,
            "summary": f"{title}: {marks[0]['text']} on {short_date(first, year=True)}"
                       + (f", {marks[-1]['text']} on {short_date(points[-1][0], year=True)}" if n > 1 else "")}


# ---------------------------------------------------------------------------
# Month calendar
# ---------------------------------------------------------------------------

def month_grid(entries_qs, today, month=None, day=None):
    """The month page for the dashboard. `month` is "2026-12" and `day` "2026-12-18"; anything invalid is ignored."""
    chosen = _parse(day)
    first = _parse(f"{month}-01") or (chosen or today).replace(day=1)
    if not 2000 <= first.year or first > today:
        first = today.replace(day=1)
    if chosen and (chosen > today or chosen.replace(day=1) != first):
        chosen = None
    weeks = calendar.Calendar(firstweekday=0).monthdatescalendar(first.year, first.month)     # Monday first
    start, end = weeks[0][0], weeks[-1][-1] + dt.timedelta(days=1)
    stamps = entries_qs.filter(logged_at__gte=day_start(start), logged_at__lt=day_start(end)).order_by().values_list("logged_at", flat=True)
    trained = {local_day(t) for t in stamps}
    in_month = [d for d in trained if d.replace(day=1) == first]
    chosen = chosen or max(in_month, default=None)
    following = (first + dt.timedelta(days=31)).replace(day=1)
    return {
        "first": first, "chosen": chosen, "days_trained": len(in_month),
        "prev": first - dt.timedelta(days=1) if first.year > 2000 or first.month > 1 else None,
        "next": following if following <= today else None,
        "weeks": [{"count": sum(d in trained for d in week), "days": [
            {"date": d, "trained": d in trained, "outside": d.month != first.month, "today": d == today, "chosen": d == chosen}
            for d in week]} for week in weeks],
    }


def _parse(text):
    try:
        return dt.date.fromisoformat(text or "")
    except ValueError:
        return None
