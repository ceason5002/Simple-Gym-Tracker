"""Integration tests: several features working together through real requests. One feature at a time is in tests.py.

Each test follows a person over some days. Time is set with self.now(...); nothing reaches the network.
"""
import datetime as dt
import json
from decimal import Decimal
from unittest import mock
from zoneinfo import ZoneInfo

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from . import nutrition
from .models import Exercise, LiftEntry, ManualMax, NutritionProfile, Workout
from .workout_library import PROGRAMS

PASSWORD = "correct-horse-7"
NEW_YORK = ZoneInfo("America/New_York")


@override_settings(STORAGES={"staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}},
                   GROQ_API_KEY="", YOUTUBE_API_KEY="")
class JourneyCase(TestCase):
    def setUp(self):
        cache.clear()
        self.now("2026-12-07 09:00")           # a Monday
        outside = mock.patch("httpx.Client", side_effect=AssertionError("a test tried to use the network"))
        outside.start()
        self.addCleanup(outside.stop)

    def now(self, text):
        """Set the clock, in New York time."""
        if hasattr(self, "clock"):
            self.clock.stop()
        self.clock = mock.patch("django.utils.timezone.now",
                                return_value=dt.datetime.fromisoformat(text).replace(tzinfo=NEW_YORK).astimezone(dt.timezone.utc))
        self.clock.start()
        self.addCleanup(self.clock.stop)

    def join(self, name):
        """Sign up and log in the way a person does, browser time zone included."""
        self.client.logout()
        form = {"username": name, "email": f"{name}@example.com", "password1": PASSWORD, "password2": PASSWORD}
        self.assertRedirects(self.client.post(reverse("signup"), form), reverse("login"))
        self.login(name)
        return User.objects.get(username=name)

    def login(self, name):
        r = self.client.post(reverse("login"), {"username": name, "password": PASSWORD, "timezone": "America/New_York"})
        self.assertRedirects(r, reverse("dashboard"))

    def post(self, name, data=None, args=()):
        """Submit a form and return the page it leads to."""
        r = self.client.post(reverse(name, args=args), data or {}, follow=True)
        self.assertEqual(r.status_code, 200)
        return r

    def api(self, name, body, args=()):
        r = self.client.post(reverse(name, args=args), json.dumps(body), content_type="application/json")
        self.assertEqual(r.status_code, 200, r.content)
        return r.json()

    def page(self, name, args=(), **query):
        r = self.client.get(reverse(name, args=args), query)
        self.assertEqual(r.status_code, 200)
        return r

    def log(self, workout, exercise, weight, reps, sets=3, rir=""):
        return self.post("add_entry", {"workout_id": workout.id, "exercise_name": exercise, "weight": weight, "reps": reps,
                                       "sets": sets, "rir": rir})


class TrainingJourneyTests(JourneyCase):
    def test_from_sign_up_to_a_finished_program_day(self):
        user = self.join("newlifter")
        self.assertContains(self.page("dashboard"), "No workouts yet")
        self.post("follow_program", {"program": "ppl"})
        day = self.page("suggestions").context["up_next"]["day"]
        r = self.post("start_workout", {"program": "ppl", "day": day["id"]})
        workout = Workout.objects.get(user=user)
        self.assertRedirects(r, reverse("workout_detail", args=[workout.id]))

        plan = r.context["plan"]
        self.assertEqual(len(plan), len(day["exercises"]))
        self.assertEqual(r.context["plan_done"], 0)
        for i, planned in enumerate(plan, 1):
            r = self.log(workout, planned.name, "50", "8")
            self.assertEqual(r.context["plan_done"], i)

        # Everything worked out from the log agrees with it
        home = self.page("dashboard").context
        self.assertEqual((home["streak"]["done"], home["cal"]["days_trained"]), (1, 1))
        self.assertEqual(len(self.page("maxes").context["stats"]), len(plan))
        rows = self.page("muscles", args=[workout.id]).context["rows"]
        self.assertTrue(rows)
        volume = self.page("suggestions").context["volume"]
        self.assertEqual({r["key"]: r["sets"] for r in rows}, {k: v["sets"] for k, v in volume.items() if v["sets"]})

    def test_the_coach_through_a_stall_a_lighter_week_and_back(self):
        user = self.join("staller")
        workout = Workout.objects.create(user=user, name="Upper", split="upper")

        def day(date, weight, reps):
            self.now(f"{date} 18:00")
            self.login("staller")
            self.log(workout, "Bench Press", weight, reps)
            return next(t for t in self.page("suggestions").context["tips"] if "Bench Press" in t["title"])

        day("2026-12-07", "100", "5")
        day("2026-12-09", "100", "5")
        self.assertEqual(day("2026-12-11", "100", "5")["next_weight"], 90)
        self.assertEqual(day("2026-12-14", "90", "5")["next_weight"], 100)
        self.assertEqual(day("2026-12-16", "100", "6")["kind"], "up")
        day("2026-12-18", "100", "8")
        self.assertEqual(day("2026-12-21", "100", "8")["next_weight"], 105)

        # The same suggestion reaches the workout that gets started
        bench_day = next((p, d["id"]) for p, prog in PROGRAMS.items() for d in prog["days"]
                         if any(x == "bench_press" for x, _, _ in d["exercises"]))
        r = self.post("start_workout", dict(zip(("program", "day"), bench_day)))
        self.assertEqual(next(p.suggested_weight for p in r.context["plan"] if p.library_id == "bench_press"), 105)

    def test_correcting_a_lift_corrects_everything_built_on_it(self):
        user = self.join("typo")
        workout = Workout.objects.create(user=user, name="Push", split="push")
        self.log(workout, "Bench Press", "1350", "5")                # meant 135
        entry = LiftEntry.objects.get(user=user)
        best = lambda: self.page("maxes").context["stats"][0].heaviest.weight  # noqa: E731
        self.assertEqual(best(), 1350)
        self.post("edit_entry", {"exercise_name": "Bench Press", "set-TOTAL_FORMS": 1, "set-INITIAL_FORMS": 0,
                                 "set-0-weight": "135", "set-0-reps": "5"}, args=[entry.id])
        self.assertEqual(best(), 135)
        self.post("delete_entry", args=[entry.id])
        self.assertEqual(self.page("maxes").context["stats"], [])
        home = self.page("dashboard").context
        self.assertEqual((home["streak"]["done"], home["cal"]["days_trained"]), (0, 0))

    def test_copying_a_split_a_week_later(self):
        user = self.join("copier")
        first = Workout.objects.create(user=user, name="Push Monday", split="push")
        self.log(first, "Bench Press", "135", "8")
        self.log(first, "Dips", "0", "10")
        self.now("2026-12-14 09:00")
        self.login("copier")
        r = self.post("copy_split", {"split": "push"})
        self.assertEqual([(p.name, p.suggested_weight) for p in r.context["plan"]], [("Bench Press", 135), ("Dips", 0)])
        self.log(r.context["workout"], "Bench Press", "140", "8")
        self.assertEqual(first.entries.count(), 2)                     # the earlier day stays as it was
        bench = Exercise.objects.get(user=user, name="Bench Press")
        self.assertEqual([s.top.weight for s in self.page("exercise_progress", args=[bench.id]).context["sessions"]], [140, 135])

    def test_streak_over_two_weeks(self):
        user = self.join("steady")
        self.post("set_weekly_target", {"target": 2})
        workout = Workout.objects.create(user=user, name="Full body", split="full_body")
        for date in ("2026-12-07", "2026-12-13", "2026-12-14"):        # Monday, Sunday, then the next Monday
            self.now(f"{date} 23:30")                                  # already tomorrow in UTC
            self.login("steady")
            self.log(workout, "Squat", "200", "5")
        streak = self.page("dashboard").context["streak"]
        self.assertEqual((streak["current"], streak["done"], streak["left"]), (1, 1, 1))


class NutritionJourneyTests(JourneyCase):
    def test_goal_to_food_log_to_meal_plan(self):
        user = self.join("eater")
        self.assertFalse(self.page("nutrition").context["day"]["targets"]["complete"])
        self.post("nutrition_settings", {"goal": "lose", "sex": "female", "age": 28, "height_in": 65, "weight_lb": 150,
                                         "activity": "light"})
        targets = self.page("nutrition").context["day"]["targets"]
        expected = nutrition.compute_targets(NutritionProfile.objects.get(user=user))
        self.assertEqual(targets["calories"], expected.calories)
        self.assertEqual(self.page("nutrition_meal_plan").context["targets"].calories, expected.calories)

        food = {"name": "Chili", "serving_desc": "1 bowl", "calories": 300, "protein": 20.5, "carbs": 30, "fat": 10}
        saved = self.api("nutrition_api_saved_add", {"food": food})["food"]
        day = self.api("nutrition_api_log_add", {"food": saved, "servings": 1.5, "meal": "lunch"})
        self.assertEqual(day["totals"], {"calories": 450.0, "protein": 30.8, "carbs": 45.0, "fat": 15.0})
        self.assertEqual(self.api("nutrition_api_water_add", {"oz": 16})["water_oz"], 16)

        # Deleting the saved food leaves the log alone, and tomorrow starts empty
        self.api("nutrition_api_saved_delete", {}, args=[saved["id"]])
        self.assertEqual(self.page("nutrition").context["day"]["totals"]["calories"], 450)
        self.now("2026-12-08 00:30")
        self.assertEqual(self.page("nutrition").context["day"]["entries"], [])
        self.assertEqual(self.page("nutrition", d="2026-12-07").context["day"]["label"], "Yesterday")
        self.api("nutrition_api_log_delete", {}, args=[day["entries"][0]["id"]])
        self.assertEqual(self.page("nutrition", d="2026-12-07").context["day"]["totals"]["calories"], 0)


class PrivacyJourneyTests(JourneyCase):
    def test_two_people_never_see_or_change_each_others_data(self):
        owner = self.join("owner")
        workout = Workout.objects.create(user=owner, name="Secret Push", split="push")
        self.log(workout, "Secretlift", "135", "8")
        self.post("maxes", {"max-TOTAL_FORMS": 1, "max-INITIAL_FORMS": 0, "max-0-exercise_name": "Secretlift", "max-0-weight": "200",
                            "max-0-reps": "1", "date": "2026-12-01"})
        day = self.api("nutrition_api_log_add", {"food": {"name": "Secretfood", "calories": 100}})
        saved = self.api("nutrition_api_saved_add", {"food": {"name": "Secretfood", "calories": 100}})["food"]
        entry, top = LiftEntry.objects.get(user=owner), ManualMax.objects.get(user=owner)
        objects = [("workout_detail", workout.id), ("muscles", workout.id), ("copy_into", workout.id), ("set_split", workout.id),
                   ("exercise_progress", entry.exercise_id), ("edit_entry", entry.id), ("delete_entry", entry.id),
                   ("delete_max", top.id), ("nutrition_api_log_delete", day["entries"][0]["id"]),
                   ("nutrition_api_saved_delete", saved["id"])]
        pages = ["dashboard", "maxes", "suggestions", "nutrition", "nutrition_meal_plan", "theme_settings"]

        self.join("stranger")
        for name, pk in objects:
            with self.subTest(name):
                self.assertIn(self.client.get(reverse(name, args=[pk])).status_code, (404, 405))
                self.assertEqual(self.client.post(reverse(name, args=[pk]), {}).status_code, 404)
        for name in pages:
            with self.subTest(name):
                self.assertNotContains(self.page(name), "Secret")
        self.assertEqual(self.client.get(reverse("nutrition_api_search"), {"q": "s"}).json()["saved"], [])

        self.client.logout()
        for name in pages:
            self.assertRedirects(self.client.get(reverse(name)), f"{reverse('login')}?next={reverse(name)}")
        self.login("owner")                                             # nothing was lost along the way
        self.assertEqual(self.page("maxes").context["stats"][0].heaviest.weight, Decimal(200))
        self.assertEqual(self.page("nutrition").context["day"]["totals"]["calories"], 100)
