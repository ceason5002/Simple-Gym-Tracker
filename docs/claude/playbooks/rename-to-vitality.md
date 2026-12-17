# Playbook: rename the app from "Simple Gym Tracker" to "Vitality"

This changes the **user-facing name** only. Run it before the RAG work so new code and prompts use
the new name from the start. Stop after each phase, summarize, and wait for a go-ahead.

## Scope

Change:
- Visible text: page `<title>`, nav brand (`brand-text` in `templates/base.html`), headings,
  landing page copy, footer, email/notification text, the AI coach's system prompt and greeting
- Identifiers that describe the app to outside services, such as `USER_AGENT` in
  `tracker/nutrition.py` (`"SimpleGymTracker/1.0 ..."` -> `"Vitality/1.0 ..."`) and any other
  User-Agent strings
- Docs: `README` (if present), `DEPLOY_PYTHONANYWHERE.md` prose, `CLAUDE.md`, `docs/claude/*`
- Settings or exception messages that name the app

Do NOT change (without asking first):
- Django project/app names and imports: `config`, `tracker`, `tracker.apps.TrackerConfig`
- Migration files or database table names
- The GitHub repo name or the folder name `Simple-Gym-Tracker`. The PythonAnywhere setup
  (source path, virtualenv path, WSGI file, static files mapping) points at that folder, so
  renaming it means redoing those settings. If Chris wants that, write the exact server steps
  as a separate checklist and leave the paths in the deploy guide alone until then.
- Third-party attribution text (USDA, Open Food Facts)

## Phases

### Phase 1 - Inventory (read only)
- Search case-insensitively for every variant: `Simple Gym Tracker`, `SimpleGymTracker`,
  `simple-gym-tracker`, `Simple-Gym-Tracker`, `simple_gym_tracker`, `Gym Tracker`.
- Report a table: file, line, current text, proposed change, and whether it is in or out of scope.
- Wait for approval.

### Phase 2 - Rename
- Apply the approved changes.
- Branding: Chris has `vitality_logo.png` (shield mark) and `vitality_wordmark.png` (Anton font
  wordmark), both transparent PNGs. Ask where they are before using them. If provided, put them in
  `static/brand/`, use the mark in the nav (replacing the inline dumbbell SVG) and as the favicon,
  and keep the text "Vitality" next to it for accessibility (or `alt="Vitality"` if image-only).
  Don't add a web font for the wordmark unless asked; the PNG covers it.
- Keep `aria-label`s and alt text in step with the new name.

### Phase 3 - Verify
- Update any test that asserts the old name, then run `python manage.py test tracker`.
- Re-run the search: the only remaining hits should be the out-of-scope items listed in Phase 1.
- Tell Chris what to check by eye: home page, logged-in nav, browser tab title, mobile nav.

## Done when

- [ ] No user-facing "Simple Gym Tracker" left
- [ ] Tests pass
- [ ] `housekeeping.md` "What this app is" uses the new name, and the folder/repo note is still accurate
