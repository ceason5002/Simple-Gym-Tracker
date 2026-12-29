"""Weekly streak: weeks in a row with enough training days. Worked out from the log, never stored."""
import datetime as dt
from collections import Counter

from django.utils import timezone

from .models import LiftEntry

MIN_TARGET, MAX_TARGET = 1, 7


def week_start(day):
    return day - dt.timedelta(days=day.weekday())       # Monday


def training_days(user):
    """The dates with a logged lift, in the current time zone."""
    stamps = LiftEntry.objects.filter(user=user).order_by().values_list("logged_at", flat=True)
    return {timezone.localtime(t).date() for t in stamps}


def summary(days, target, today):
    """The current week joins the streak once it hits the target, and can't break it before it is over."""
    per_week = Counter(week_start(d) for d in days if d <= today)
    hit = {w for w, n in per_week.items() if n >= target}
    this_week, step = week_start(today), dt.timedelta(days=7)

    current, w = 0, this_week if this_week in hit else this_week - step
    while w in hit:
        current, w = current + 1, w - step

    best = run = 0
    previous = None
    for w in sorted(hit):
        run = run + 1 if previous == w - step else 1
        best, previous = max(best, run), w

    done = per_week[this_week]
    left = max(0, target - done)
    return {"current": current, "best": best, "done": done, "target": target, "left": left, "hit": not left,
            # the week can't be saved any more: more training days needed than days left (today counts if unused)
            "possible": left <= 7 - today.weekday() - (today in days),
            "dots": [i < done for i in range(max(target, done))]}


def for_user(user, today):
    return summary(training_days(user), user.profile.weekly_target, today)
