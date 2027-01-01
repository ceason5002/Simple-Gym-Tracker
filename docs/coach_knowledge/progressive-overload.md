> DRAFT - not yet reviewed by Chris. Do not treat as vetted.

# Progressive overload

## What it means

Progressive overload means asking a little more of your muscles over time: more weight, more reps
at the same weight, or more sets. Without it, the body has no reason to keep adapting. Most people
progress by adding reps first, then adding weight once the reps are there.

## How Vitality decides when to add weight

Vitality looks at your best set for each exercise on each day. If you did 8 or more reps at the
same weight in two sessions in a row, it suggests adding weight next time: 5 lb for upper-body lifts
and 10 lb for lower-body lifts such as squats and deadlifts.

## Building reps before adding weight (double progression)

If you just moved up in weight, stay at the new weight until you can do 8 reps. Otherwise, aim for
one more rep than last time at the same weight. This is called double progression: first reps go
up, then weight goes up and reps drop back, and the cycle repeats.

## When a lift stalls

If you got 8 or more reps at the same weight in both of your last two sessions, that isn't a stall:
it's time to add weight.

Vitality calls a lift stalled when your newest session is no better than the one three sessions
earlier: same weight and no extra reps. Two common fixes:

- Take a lighter week at about 90% of your working weight (the app rounds to the nearest 2.5 lb),
  then build back up.
- Swap in another exercise for the same muscle for a few weeks.

Also check the basics: enough sleep, enough food (especially protein), and not too much fatigue
from other training. A stall during a calorie deficit is common and not a sign you're doing
anything wrong.

## Sources to verify

- Rules match `tracker/coach.py` (TOP_OF_RANGE_REPS = 8, STALL_SESSIONS = 3, DELOAD = 0.9,
  increments 5 / 10 lb).
- General principle of progressive overload: candidate, not yet checked. A possible source is the
  American College of Sports Medicine position stand on progression models in resistance training
  (Med Sci Sports Exerc, 2009). Verify before citing.
