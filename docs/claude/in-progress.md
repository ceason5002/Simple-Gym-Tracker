# In progress: backend review and automatic tests

Paused 2026-12-31. Delete this file when the work is finished.

- **Branch:** `backend-review-and-tests`, cut from `phases-3-5` (not `main`, which has none of V2). Nothing is pushed.
- **Asked for:** (1) what is done and what isn't, (2) end-to-end and integration tests that run after every phase and before
  a PR is created or merged, (3) a scan of the backend for bugs and repetition, (4) use the `/software-developer` skill
  as the standard for good code from now on.

## Where the app stands

| Work | Built | Live |
|---|---|---|
| Phases 0 to 2 | yes | yes (`v2`, commit `6f89417`) |
| Phases 3 to 5: streak, programs, basics by goal, meal plans, muscle map | yes, on `phases-3-5` | no |
| Backend fixes | yes, on this branch | no |
| Integration tests, end-to-end tests, automatic runs | **no, not started** | no |
| Phase 7 sign-in decision, password reset | no | no |

What blocks going live is under "UNFINISHED" in `housekeeping.md`: `DATABASE_URL` in Vercel, then migration 0012.

## Done: bugs fixed, each with a test

209 tests pass on SQLite (1 is Postgres only). **Not yet run on Postgres.**

| File | What went wrong |
|---|---|
| `coach.py` | After a lighter week the coach said to go lighter again: 100, 90, 80. It now says to go back to 100. |
| `coach.py` | The YouTube key was written to the log when YouTube refused a request. |
| `database.py` | A badly formed `DATABASE_URL` could print part of the password in the build log. |
| `nutrition.py` | A food service sending an outage page crashed search and barcode lookup (500, now 502). |
| `nutrition_views.py` | Impossible ages, heights, weights and targets were accepted. |
| `forms.py` | Passwords nearly the same as the username or email were accepted. |
| `views.py` | Any error while creating a workout was reported as "name already exists". |
| `views.py` | Logging in ignored the page the user was trying to open. |
| `splits.py` | A double tap could clash on a workout name. |
| `coach.py` | Tips said "135.00 lb", and "a lighter week at 0 lb" for bodyweight lifts. |
| `nutrition_views.py`, `suggestions_views.py` | A null character in a search or video address is now removed (Postgres refuses them). |
| `assistant_views.py` | Deeply nested JSON sent to the coach crashed it. |
| several | `%-d` dates do not work on Windows. |

Repetition removed: `formatting.py` (weights, dates), `json_api.py` (request body, errors), `timezones.local_day`,
`splits.on_day`, `workout_library.muscle_shares`.

## Left to do

1. **Integration tests**, `tracker/test_integration.py`, using Django's test client across features. Ideas: sign up, log in,
   start a program day, log it, then check plan, streak, calendar, maxes, muscles and the coach's tip; the stall, lighter week,
   return cycle; copy a split; nutrition goal to food log to totals; two users never see each other's data.
2. **End-to-end tests**, a separate `e2e/` folder run with `manage.py test e2e`, so a missing browser can't look like a pass.
   - Playwright 1.66.1 is installed in `.venv` but is in no requirements file yet. Add `requirements-dev.txt`; keep it out of
     `requirements.txt`, which Vercel installs.
   - Use `StaticLiveServerTestCase`, the installed Chrome (`channel="chrome"`, no browser download),
     `DJANGO_ALLOW_ASYNC_UNSAFE=true`, plain static storage, blank API keys, and block outside requests.
   - Cover: sign up and log in, create a workout, quick lift, different sets, edit and delete, add water and a manual food,
     coach chat, log out. Fail on console errors and on sideways scrolling at 375px.
3. **One command**, for example `check.sh`: `manage.py check`, missing migrations, pyflakes, `test tracker --parallel`, `test e2e`.
4. **GitHub Actions** on `pull_request`, on SQLite and Postgres, no secrets. It does nothing until pushed. Blocking a merge on
   failure also needs a branch protection rule, which Chris sets in GitHub.
5. **Docs:** add the command to "Tests" and "Definition of done" in `housekeeping.md`.
6. Run everything, including Postgres, and look at the changed pages at 375px.

## Not checked yet

- The front-end JavaScript was not reviewed; this was a backend scan.
- A workout page lists only its newest 50 lifts and doesn't say so. Found by reading, not tested.

## Decisions for Chris

- Three sessions in a row at the same weight for 8 reps: the coach says "stalled, go lighter", but its other rule (8 reps twice)
  says "add weight". Suggested: add weight wins.
- The training frequency wording, already listed in `housekeeping.md`.

## Good to know

- The project folder moved, so `source .venv/bin/activate` and `.venv/bin/pip` still point at the old place. Use
  `.venv/bin/python -m pip` and `.venv/bin/python manage.py ...`, or rebuild `.venv`.
- `test tracker --parallel` takes about 20 seconds instead of 55.
