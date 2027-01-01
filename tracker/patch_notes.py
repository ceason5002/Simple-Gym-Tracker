"""What changed in each version. The newest is shown once to everyone after they log in, and again from the page footer.

To release: add a new entry at the top, one plain sentence per change. Its version is what the footer shows.
"""
import datetime

RELEASES = [
    {"version": "1.2", "date": datetime.date(2027, 1, 1), "notes": [
        ("Weekly streak", "Your dashboard now counts how many weeks in a row you've hit your training-day target, which you can change."),
        ("New programs", "Suggested workouts has four more programs: Push / Pull / Legs + Upper / Lower, Body-part split, Full Body 2x "
                         "and Dumbbells only."),
        ("Muscles worked", "Each workout can show a front and back body map of the muscles you trained that day."),
        ("Basics by goal", "NutrientAI has a new page on training and eating to lose weight, bulk, get stronger or maintain, with "
                           "the study behind each point."),
        ("Sample meal plans", "NutrientAI can show example days of eating sized to your own calorie and protein targets."),
        ("Smarter tips", "Get 8 or more reps at the same weight twice in a row and the coach tells you to add weight."),
        ("Lighter weeks", "After a lighter week, the coach now sends you back to your old weight instead of lower still."),
        ("Fixes", "Food search handles outages better, and double-tapping Create no longer causes an error."),
    ]},
]


def current():
    return RELEASES[0]


def is_news_for(user):
    """False for accounts made on or after the release day: nothing in it is a change to them."""
    return user.date_joined.date() < current()["date"]
