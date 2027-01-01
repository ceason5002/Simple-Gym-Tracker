"""End-to-end tests: a real browser clicking through the running app at phone size.

    python manage.py test e2e --settings=config.test_settings        (or just: python check.py)

Uses the Google Chrome already on this computer. Set E2E_SHOW=1 to watch it. Every test also fails on a JavaScript error,
on a failed request to the app, and on a page that scrolls sideways.
"""
import datetime
import os
import re

from django.contrib.auth.models import User
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.cache import cache
from django.test import override_settings
from playwright.sync_api import expect, sync_playwright

from tracker.models import LiftEntry, WaterLog, Workout

PASSWORD = "correct-horse-7"
# Reported as a console error, which fails the test
WIDTH_CHECK = """
window.checkWidth = () => {
  const extra = document.documentElement.scrollWidth - document.documentElement.clientWidth;
  if (extra > 0) console.error(`${location.pathname} scrolls sideways by ${extra}px`);
};
addEventListener("load", checkWidth);
"""


@override_settings(GROQ_API_KEY="", USDA_API_KEY="", YOUTUBE_API_KEY="")
class BrowserCase(StaticLiveServerTestCase):
    @classmethod
    def setUpClass(cls):
        # Playwright runs an event loop, which makes Django refuse database calls from the test unless told it is fine
        os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"
        cls.addClassCleanup(os.environ.pop, "DJANGO_ALLOW_ASYNC_UNSAFE", None)
        super().setUpClass()
        playwright = sync_playwright().start()
        cls.addClassCleanup(playwright.stop)
        cls.browser = playwright.chromium.launch(channel="chrome", headless=not os.environ.get("E2E_SHOW"))
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        cache.clear()
        self.problems = []
        context = self.browser.new_context(base_url=self.live_server_url, viewport={"width": 375, "height": 812},
                                           timezone_id="America/New_York", reduced_motion="reduce")
        self.addCleanup(context.close)
        context.set_default_timeout(10_000)
        context.route(re.compile(f"^(?!{re.escape(self.live_server_url)})"), self.stay_offline)
        # The 3D dumbbell on the home page needs a library from the internet, so it is the one thing not covered here
        context.route("**/static/dumbbell.js", lambda r: r.fulfill(content_type="text/javascript", body=""))
        context.add_init_script(WIDTH_CHECK)
        self.page = context.new_page()
        self.page.on("pageerror", lambda e: self.problems.append(f"JavaScript error: {e}"))
        self.page.on("console", lambda m: m.type == "error" and self.problems.append(f"Console: {m.text}"))
        self.page.on("response", lambda r: r.status >= 400 and self.problems.append(f"{r.status} {r.url}"))

    def tearDown(self):
        self.page.evaluate("checkWidth()")               # again at the end: the page may have changed since it loaded
        self.assertEqual(self.problems, [])

    @staticmethod
    def stay_offline(route):
        script = route.request.resource_type == "script"
        route.fulfill(status=200, content_type="text/javascript" if script else "text/css", body="")

    def log_in(self, name="e2e"):
        user = User.objects.create_user(name, password=PASSWORD)
        self.page.goto("/login/")
        self.page.get_by_label("Username").fill(name)
        self.page.get_by_label("Password").fill(PASSWORD)
        self.page.get_by_role("button", name="Login").click()
        expect(self.page.get_by_role("heading", name="Your Workouts")).to_be_visible()
        return user

    def open_workout(self, user, name="Push Day"):
        self.page.goto(f"/workouts/{Workout.objects.create(user=user, name=name, split='push').id}/")


class AccountTests(BrowserCase):
    def test_sign_up_log_in_and_log_out(self):
        p = self.page
        p.goto("/")
        p.get_by_role("link", name="Sign Up").first.click()
        p.get_by_label("Username").fill("newperson")
        p.get_by_label("Email").fill("new@example.com")
        p.locator("#id_password1").fill(PASSWORD)
        p.get_by_label("Confirm password").fill(PASSWORD)
        p.get_by_role("button", name="Create account").click()
        expect(p.get_by_text("Account created")).to_be_visible()
        p.get_by_label("Username").fill("newperson")
        p.get_by_label("Password").fill(PASSWORD)
        p.get_by_role("button", name="Login").click()
        expect(p.get_by_role("heading", name="Your Workouts")).to_be_visible()
        self.assertEqual(User.objects.get().profile.timezone, "America/New_York")       # from the browser
        p.get_by_role("button", name="Logout").click()
        expect(p.get_by_role("link", name="Login").first).to_be_visible()
        p.goto("/dashboard/")
        expect(p).to_have_url(re.compile(r"/login/\?next=/dashboard/"))

    def test_patch_notes_open_once_then_only_from_the_footer(self):
        p = self.page
        user = self.log_in()
        expect(p.get_by_role("dialog", name="What's new")).to_be_hidden()        # a new account has nothing to catch up on
        User.objects.filter(id=user.id).update(date_joined=datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc))
        p.goto("/dashboard/")
        notes = p.get_by_role("dialog", name="What's new")
        expect(notes).to_be_visible()
        notes.get_by_role("button", name="Got it").click()
        expect(notes).to_be_hidden()
        p.goto("/nutrition/")
        expect(p.get_by_role("heading").first).to_be_visible()
        expect(notes).to_be_hidden()
        p.get_by_role("button", name="What's new").click()
        expect(notes).to_be_visible()
        p.keyboard.press("Escape")
        expect(notes).to_be_hidden()

    def test_every_page_loads_cleanly(self):
        user = self.log_in()
        self.open_workout(user)
        for path in ("/dashboard/", "/workouts/create/", "/suggestions/", "/lifts/maxes/", "/learn/", "/nutrition/",
                     "/nutrition/settings/", "/nutrition/meal-plan/", "/settings/theme/"):
            self.page.goto(path)
            expect(self.page.locator("h1").first).to_be_visible()


class LiftTests(BrowserCase):
    def test_create_a_workout_then_log_edit_and_delete_a_lift(self):
        p = self.page
        self.log_in()
        p.get_by_role("link", name="+ Create Workout").click()
        p.get_by_label("Name").fill("Push Day")
        p.get_by_role("button", name="Create Workout").click()
        p.get_by_role("link", name="Push Day").first.click()

        form = p.locator("#log-form")
        form.get_by_label("Exercise").fill("Bench Press")
        form.get_by_label("Weight (lb)").first.fill("130")
        form.get_by_role("button", name="Increase weight by 5 pounds").click()
        form.get_by_label("Reps", exact=True).first.fill("8")
        form.get_by_role("button", name="Add Lift").click()
        expect(p.locator(".lift-sets")).to_have_text("135 × 8, 8, 8")

        p.get_by_role("link", name=re.compile("^Edit Bench Press")).click()
        p.get_by_label("Weight (lb)").nth(2).fill("140")
        p.get_by_role("button", name="Remove set 1").click()
        p.get_by_role("button", name="Save changes").click()
        expect(p.locator(".lift-sets")).to_have_text("135 × 8 · 140 × 8")

        p.get_by_role("link", name=re.compile("^Delete Bench Press")).click()
        p.get_by_role("button", name="Delete lift").click()
        expect(p.get_by_text("No lifts logged yet.")).to_be_visible()
        self.assertFalse(LiftEntry.objects.exists())

    def test_different_sets(self):
        p = self.page
        self.open_workout(self.log_in())
        p.locator("#f_ex").fill("Squat")
        p.locator("#f_w").fill("200")
        p.locator("#f_r").fill("5")
        p.get_by_role("button", name="Different sets").click()
        rows = p.locator("[data-row]")
        expect(rows).to_have_count(3)                                   # starts from the quick form
        rows.nth(0).get_by_label("Warm-up").check()
        rows.nth(0).get_by_label("Weight (lb)").fill("95")
        p.get_by_role("button", name="+ Add set").click()
        rows.nth(3).get_by_label("Reps").fill("4")
        p.get_by_role("button", name="Add Lift").click()
        expect(p.locator(".lift-sets")).to_have_text("warm-up 95 × 5 · 200 × 5, 5, 4")

    def test_follow_a_suggested_workout(self):
        p = self.page
        self.log_in()
        p.goto("/suggestions/")
        p.get_by_role("button", name="Start this workout").click()
        expect(p.locator(".plan-progress")).to_contain_text("0 /")
        first = p.locator(".plan-fill").first
        name = first.locator(".plan-name").inner_text()
        first.click()
        expect(p.locator("#f_ex")).to_have_value(name)                  # tapping fills in the form
        p.locator("#f_w").fill("50")
        p.get_by_role("button", name="Add Lift").click()
        expect(p.locator(".plan-progress")).to_contain_text("1 /")


class NutritionTests(BrowserCase):
    def test_water_and_a_food_typed_in(self):
        p = self.page
        self.log_in()
        p.get_by_role("link", name="NutrientAI").click()
        water = p.locator("[data-metric=water] [data-value]")
        p.get_by_role("button", name="+16 oz").click()
        expect(water).to_have_text("16")
        p.get_by_role("button", name="Undo last water").click()
        expect(water).to_have_text("0")
        self.assertFalse(WaterLog.objects.exists())

        p.get_by_role("button", name="Add", exact=True).click()
        p.get_by_role("tab", name="Manual").click()
        p.get_by_label("Food name").fill("Chili")
        p.locator("#m-cal").fill("300")
        p.get_by_role("button", name="Continue").click()
        p.locator("#d-amount").fill("2")
        p.get_by_role("button", name="Add to log").click()
        calories = p.locator("[data-metric=calories] [data-value]")
        expect(calories).to_have_text("600")
        p.reload()                                                      # it was saved, not only drawn
        expect(calories).to_have_text("600")
        p.get_by_role("button", name="Remove Chili").click()
        expect(calories).to_have_text("0")


class CoachTests(BrowserCase):
    def test_ask_a_question(self):
        p = self.page
        self.log_in()
        p.get_by_role("button", name="Open coach chat").click()
        p.get_by_role("button", name="How do I break a plateau?").click()
        expect(p.locator(".coach-msg.bot").last).to_contain_text("lighter week")
        p.get_by_role("button", name="Close chat").click()
        expect(p.locator("#coach-panel")).to_be_hidden()
