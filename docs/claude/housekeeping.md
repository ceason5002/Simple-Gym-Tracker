# Housekeeping

Standing rules for working in this repo. Follow these without being asked. If something here is
out of date with the code, trust the code, tell Chris, and update this file in the same change.

## What this app is

Vitality (formerly "Simple Gym Tracker"): a Django web app for logging lifts, getting suggested workouts backed by
published research, and tracking food, macros, and water (the "NutrientAI" section). An AI coach
chatbox (the "Vitality coach") uses Groq's free tier with BM25 retrieval and tool calling. It is on
`main` (merged in PR #1).

Naming: the user-facing name is **Vitality**. The repo, the server folder (`Simple-Gym-Tracker`),
and the Django names (`config`, `tracker`) keep their old names on purpose. Don't rename them
unless Chris asks (see `playbooks/rename-to-vitality.md`).

## Stack

- Python 3.10+ (Django 5.2 needs it), Django 5.2.8
- SQLite (`db.sqlite3`, git-ignored) for local work; Postgres when `DATABASE_URL` is set (Supabase). Code must run on
  both, so no Postgres-only features (no pgvector, no ArrayField).
- `httpx` for outbound HTTP. The `openai` SDK, pointed at Groq's OpenAI-compatible API, for the coach.
- `whitenoise` for static files, `python-dotenv` for `.env`. `gunicorn` is for Render only;
  PythonAnywhere serves the app through its own WSGI file.
- Plain HTML templates + vanilla JS + hand-written CSS. No front-end framework, no build step.

## Project map

```
config/              settings.py, test_settings.py (used by check.py), urls.py (includes tracker.urls), wsgi.py
e2e/                 end-to-end tests: a real Chrome clicking through the app at phone size
check.py             every check in one command; .github/workflows/checks.yml runs it on each pull request
tracker/
  models.py          Workout, Exercise, LiftEntry + LiftSet, Profile, nutrition models, PlannedExercise, VideoCache,
                     ManualMax
  views.py           auth, lifts dashboard, workouts, theme settings
  forms.py           sign-up, workout and lift forms (the nutrition form lives in nutrition_views.py)
  signals.py         creates a Profile for each new user
  admin.py           admin registrations
  database.py        reads DATABASE_URL; turns on row-level security so Supabase's public API sees nothing
  login_limit.py     login rate limit: auth backend + signals, covers the login page and /admin/
  timezones.py       middleware that switches to the user's saved time zone; list of valid names
  formatting.py      weights and dates as text (plain_weight, short_date)
  json_api.py        reads a JSON body and returns errors, for every JSON endpoint
  theme.py           preset themes, custom-theme validation (hex + contrast), token building
  nutrition.py       NutrientAI logic: targets (TDEE), USDA + Open Food Facts lookups
  nutrition_views.py NutrientAI pages + JSON API
  coach.py           progression logic, next-day picking, weekly volume, YouTube video fetch
  workout_library.py EXERCISES, GROUPS, PROGRAMS, alias matching
  splits.py          split names, finding the last day of a split, Copy from last time
  lift_stats.py      records, estimated one-rep max, progress charts, month calendar (all computed, never stored)
  lifts_views.py     copy, maxes, exercise progress and muscles worked pages
  streaks.py         weekly training streak against Profile.weekly_target (computed, never stored)
  muscle_map.py      sets per muscle and estimated fatigue for one day of a workout
  drafts.py          REVIEWED switches: content shown only on a development computer until Chris approves it
  patch_notes.py     RELEASES: the version in the footer and its "What's new" pop-up
  education.py       basics by goal; every point names a study in evidence.py
  meal_plans.py      sample days sized to the user's targets, from USDA food values
  learn_views.py     basics by goal and sample meal plan pages
  evidence.py        STUDIES + EXERCISE_EVIDENCE (verified research citations)
  suggestions_views.py  Suggested workouts pages + API
  assistant.py       coach chat: knowledge passages, BM25 search, Groq call with the tool loop
  assistant_views.py coach chat JSON endpoint (POST /coach/api/ask/), open to guests; hourly limits per
                     user, per guest IP, per guest session and for all guests together
  coach_tools.py     tools the coach can call: schemas, argument checks, guest/user allowlist
  knowledge.py       splits docs/coach_knowledge/*.md into passages and syncs KnowledgeChunk rows
  management/commands/ingest_knowledge.py   runs knowledge.load_dir() + sync()
  dbcopy.py          copies tables between databases and verifies every row (import_sqlite, backup_data)
  templatetags/lifts.py  `lb` weight filter
  management/commands/backup_data.py        saves the live database as a dated, verified SQLite file on the Mac
  management/commands/import_sqlite.py      copies a SQLite file into an empty Postgres and verifies every row
  context_processors.py theme_vars (injects theme CSS tokens), show (which reviewed sections to link to)
  tests.py           unit tests, one feature at a time
  test_integration.py  several features together, following a person over some days
  urls.py            every route
templates/           base.html + page templates + partials (_exercise_row.html, _video_sheet.html, _coach_chat.html,
                     _set_rows.html, _set_row.html, _lift_rows.html, _lift_errors.html, _calendar.html, _trend_chart.html, _record_facts.html,
                     _workout_tile.html, _one_rep_max_note.html, _streak.html, _body_map.html, _draft_note.html, _patch_notes.html), 404.html
  nutrition/         dashboard.html, settings.html, meal_plan.html
static/              styles.css, per-feature css/js (nutrition.*, nutrition-settings.css,
                     suggestions.*, theme.*, coach.*, landing.css, dumbbell.js,
                     stepper.js, set-rows.js, patch-notes.js, lifts.css, trend.js, learn.css, muscles.css), favicon.svg + favicon.png
docs/coach_knowledge/  coach knowledge docs (markdown, split by "## " heading)
DEPLOY_PYTHONANYWHERE.md   fallback hosting guide
DEPLOY_VERCEL.md     guide for the live site (Vercel + Supabase); vercel.json picks the region next to the database
build.sh             Render build script (secondary host; free tier wipes SQLite)
```

Update this map when you add a module, template folder, or static bundle.

## Environment variables (`.env`, never committed)

| Name | Needed for | Behavior when missing |
|---|---|---|
| `DJANGO_SECRET_KEY` | production | dev default; settings refuse to start with it when `DJANGO_DEBUG=0` |
| `DJANGO_DEBUG` | all | defaults to `1` (debug on), or `0` on Vercel |
| `DATABASE_URL` | Postgres hosting | uses SQLite; on Vercel the app refuses to start |
| `DJANGO_HSTS_SECONDS` | production | `3600` |
| `GROQ_API_KEY` | AI coach chatbox | returns the top matching passages without an AI answer |
| `USDA_API_KEY` | food search | falls back to `DEMO_KEY` (very low rate limit) |
| `YOUTUBE_API_KEY` | "Watch how" videos | returns a YouTube search link instead of videos |

The coach also reads an optional `GROQ_MODEL` setting (via `getattr`, with a default);
it is not wired to an env var yet.

Any new key: add it to `config/settings.py` with `os.getenv(..., "")`, give it a graceful fallback,
add it to this table, and add it to `DEPLOY_PYTHONANYWHERE.md`.

## Everyday commands

Local dev happens on both Windows and macOS. Use the matching form.

```bash
# activate venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS/Linux/PythonAnywhere

pip install -r requirements.txt
python manage.py makemigrations tracker
python manage.py migrate
python manage.py runserver
python manage.py test tracker
python -m pip install -r requirements-dev.txt   # once, for check.py
python check.py                     # every check: lint, migrations, unit, integration and end-to-end tests
python manage.py createcachetable   # once per database (rate limits use the database cache)
python manage.py backup_data        # verified copy of the live database; run weekly and before each release
python manage.py ingest_knowledge   # after editing docs/coach_knowledge or on deploy
```

## Conventions

- **One app.** Everything lives in `tracker/`. Large features get their own logic module
  (`nutrition.py`, `coach.py`) and their own views module (`*_views.py`). Keep views thin.
- **Every user-owned query filters by `request.user`.** Another user's object returns 404, not 403.
  There is a test for this pattern; copy it for new models.
- **Pages** use `@login_required` unless they are deliberately public (home, login, signup, and the
  coach chat endpoint, which limits guests to the shared tools and tighter rate limits).
- **JSON endpoints** return `{"error": "..."}` with a 4xx status on failure. See the
  json-api-endpoint playbook.
- **"Today" is the user's day.** Use `timezone.localdate()` / `timezone.localtime()`; the middleware in
  `timezones.py` has already switched to the user's zone. Never use `date.today()` or `datetime.now()`.
- **Lifts are stored per set.** A `LiftEntry` is one exercise in one workout; its weights and reps are `LiftSet`
  rows (`entry.sets`). Create with `LiftEntry.objects.log(...)`, change with `entry.replace_sets(...)`, and loop over
  `LiftEntry.objects.with_sets(user=...)`. Progress and volume use `entry.working_sets()`, which skips warm-ups.
- **Records are worked out from the log, not stored.** Only maxes the user types in are saved (`ManualMax`).
  Group exercises for records with `workout_library.exact_key()`; `match_exercise()` is looser and is for suggestions.
- **New advice waits for review.** Programs, education and meal plans sit behind `drafts.REVIEWED`. Only Chris approves
  them; approving is changing that section to `True`, or moving one program from `DRAFT_PROGRAMS` to `PROGRAMS`.
- **In the coach's tips, "add weight" beats "stalled"** (Chris, 2026-12-31): 8 reps at the same weight twice in a row means add
  weight, however many sessions it was repeated. Going back up after a lighter week comes before both.
- **Every release to the live site gets a version.** Add it to the top of `patch_notes.RELEASES` with one plain sentence per
  change, and show Chris the wording before pushing (Chris, 2027-01-01). The pop-up opens once per person per version on each device.
- **Weeks start on Monday** everywhere the app counts training days.
- **Changes only happen on POST.** That includes logging out.
- **Validate on the server** with explicit ranges and max lengths, even when the front end validates too.
- **No hard-coded colors in CSS.** Use the theme tokens (`--bg`, `--card`, `--text`, `--muted`,
  `--accent`, `--border` and the derived ones). Respect `prefers-reduced-motion`.
- **Research claims** in the UI or the coach must trace to an entry in `evidence.py` or to a
  vetted knowledge doc. Do not invent studies, numbers, or URLs.
- **Health copy** keeps the "general guidance, not medical advice" disclaimer wherever advice appears.
- **Secrets** only from `.env` / settings. Never print, log, or commit them.

## Tests

- **Run `python check.py` at the end of every phase, and before a pull request is opened or merged.** About 20 seconds. Don't
  call a phase done, or open or merge a PR, while it fails. GitHub runs it on every PR too, on SQLite and Postgres.
- Unit tests go in `tracker/tests.py`. A feature that touches others also gets a step in `tracker/test_integration.py`, and a
  new page or a new kind of click gets one in `e2e/test_browser.py`.
- The end-to-end tests need Google Chrome. `E2E_SHOW=1` shows the browser. They don't cover the 3D dumbbell or the camera
  barcode scanner. They fail on JavaScript errors, failed requests and sideways scrolling.
- `check.py` refuses to run against a remote database. For Postgres, point `DATABASE_URL` at one on this computer.
- Tests that render pages use
  `@override_settings(STORAGES={"staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}})`
  so they don't need `collectstatic`.
- Tests never hit the network. Blank the key (`YOUTUBE_API_KEY=""`) or `mock.patch("httpx.Client")`.
- Every new feature ships with tests for: the happy path, bad input, login required, and
  "other users can't see it".

## How to work with Chris

- Use the `/software-developer` skill as the standard for good code when building, reviewing or debugging (Chris, 2026-12-31).
- Work in phases. After each phase: stop, summarize what changed (files + why), list decisions
  that need him, and wait for a go-ahead.
- Do discovery (read-only) before changing anything non-trivial.
- If the request conflicts with what the code does, say so before working around it.
- Small, focused commits with clear messages. Do not push unless asked.
- Don't restyle or refactor unrelated code while doing a task.
- Plain-language explanation alongside technical detail. No emoji in code, commits, or docs.

## Definition of done

- [ ] `python check.py` passes
- [ ] New migrations created and included
- [ ] No secrets in code; new env vars documented (table above + deploy guide)
- [ ] New routes are in `tracker/urls.py` with a `name=`
- [ ] Ownership check + login check covered by tests
- [ ] This file and the relevant playbook updated if structure or conventions changed
- [ ] Short summary to Chris: what changed, how to try it, anything left open

## Known gaps / open items

Keep this list current. Remove items when resolved.

- A workout page lists only its newest 50 lifts and doesn't say so.
- The GitHub checks start working once the workflow is pushed. Blocking a merge on failure also needs a branch protection rule.
- On Chris's Mac the project folder moved, so `.venv/bin/activate` and `.venv/bin/pip` point at the old place. Use `.venv/bin/python` and
  `.venv/bin/python -m pip`, or rebuild `.venv`.
- The remote branch `origin/claude/project-thread-nqag38` (commit `e53c962`, the original chat) is now
  merged via `vitality` (PR #1) and can be deleted.
- The coach was verified live on 2026-12-18 (guest question answered by Groq). The fuller manual test
  questions from the Phase 5 summary have not all been run yet.
- `check --deploy` warns about SECURE_SSL_REDIRECT and HSTS subdomains/preload. These are
  intentional: PythonAnywhere's Force HTTPS does the redirect, and the site is a subdomain of
  pythonanywhere.com.
- All coach knowledge docs are DRAFT. Draft passages are only retrieved when `DJANGO_DEBUG=1`, so on
  the live site the coach uses only app data and `evidence.py` studies until Chris reviews the docs.
- The logo is the dumbbell mark (Chris confirmed on 2026-12-26): inline SVG in the nav, `static/favicon.*` for
  the browser tab. The older `vitality_logo.png` / `vitality_wordmark.png` files are not in the repo.
- `LiftEntry.legacy_weight/legacy_reps/legacy_sets` are an unused safety copy from migration 0010. Remove them in a
  new migration once the per-set version has run well on the live site.
- Live since 2026-12-26 on Vercel (`vitality-lifts.vercel.app`; `simple-gym-tracker-pearl.vercel.app` also works) with
  Supabase. Vercel publishes the `v2` branch, so pushing `v2` updates the live site. PythonAnywhere is a fallback copy.
- The Vercel variables also apply to Preview, so don't push other branches until Chris unticks Preview.
- UNFINISHED (2027-01-01): the live database is backed up, has migration 0012, and login works again. The live site still runs the old
  code (`6f89417`), so new sign-ups fail until `backend-review-and-tests` is pushed to `v2` (a fast-forward). That publishes V.1.2.
  Chris wants to approve the patch notes wording first. Then check the build is Ready, `/learn/` loads, and sign-up works.
- The "add weight beats stalled" change (`442f1b9`) passed every check on SQLite. It was not rerun on Postgres, because it doesn't touch the database.
- Backups are in `~/ACTIVE/Vitality backups` since the folders moved; `backup_data` still defaults to `~/Vitality backups`, so pass `--folder`.
- Chris approved all four new programs, the basics-by-goal page and the sample meal plans on 2026-12-29. Nothing waits for review.
- `STUDIES["frequency"]` (2016) says training a muscle twice a week beats once. The same authors' 2019 update
  (PubMed 30558493, 25 studies) found no meaningful difference when total sets are equal. Chris to decide on the wording.
- The 3D muscle map is skipped for now (Chris, 2026-12-29). The drawn front and back map stays. Z-Anatomy (CC BY-SA 4.0) was the candidate model.
- There is no password reset yet. It waits for the V2 Phase 7 sign-in decision.
