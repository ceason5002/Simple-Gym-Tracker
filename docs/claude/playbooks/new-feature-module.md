# Playbook: add a new feature area

Use this for anything the size of NutrientAI or Suggested Workouts: new models, pages, an API,
and front-end behavior. Those two features are the reference implementations. Read them first.

## Shape to follow

| Piece | Location | Reference |
|---|---|---|
| Business logic (pure functions, no request objects) | `tracker/<feature>.py` | `nutrition.py`, `coach.py` |
| Static data (catalogs, constants) | `tracker/<feature>_library.py` or inside the logic module | `workout_library.py`, `evidence.py` |
| Views (pages + JSON API) | `tracker/<feature>_views.py` | `nutrition_views.py`, `suggestions_views.py` |
| Routes | `tracker/urls.py`, grouped under a comment, prefixed `<feature>/` | NutrientAI block |
| Templates | `templates/<feature>/...` or `templates/<feature>.html` + `_partials.html` | `templates/nutrition/` |
| CSS / JS | `static/<feature>.css`, `static/<feature>.js` | `nutrition.css`, `nutrition.js` |
| Models + migration | `tracker/models.py`, `python manage.py makemigrations tracker` | `0004_nutrition.py` |
| Tests | `tracker/tests.py`, one `TestCase` class per area | `ApiTests`, `SuggestionViewTests` |

## Steps

1. **Discovery (read-only).** Read the reference feature end to end. List the models, routes,
   templates, and static files you plan to add. Stop and confirm with Chris.
2. **Models + migration.** Every user-owned model has `user = ForeignKey(User, on_delete=CASCADE,
   related_name=...)`. Add sensible `ordering` and `unique_together` where duplicates would be a bug.
   Per-user settings go on `Profile` (or a `get_or_create` profile model, like `NutritionProfile`).
3. **Logic module.** Pure functions that take plain values or model instances and return dicts.
   This is what most tests target.
4. **Views.** `@login_required` on every page and endpoint unless deliberately public.
   Use `get_object_or_404(Model, id=..., user=request.user)` for anything user-owned.
   JSON endpoints follow `json-api-endpoint.md`.
5. **Routes.** Add a commented block in `tracker/urls.py`. Every path has a `name=`.
6. **Templates.** Extend `base.html`, load CSS in `{% block head %}`, follow `ui-page-conventions.md`.
   Pass server data to JS with `{{ data|json_script:"id" }}` and URLs via `{% url %}` in a small
   `window.<FEATURE> = {...}` config object (see bottom of `nutrition/dashboard.html`).
7. **Nav.** If the feature needs a nav link, add it to `base.html` inside the
   `{% if user.is_authenticated %}` branch with the `is-active` check.
8. **Tests.** Logic unit tests + view tests: renders, login required, bad input, other user gets 404.
9. **Docs.** Update the project map in `housekeeping.md`. Add env vars if any.

## Checklist before reporting done

- [ ] Migration created and applied locally
- [ ] Tests pass
- [ ] Works logged out (redirects to login) and logged in
- [ ] Mobile width (about 375px) checked
- [ ] Housekeeping map updated
