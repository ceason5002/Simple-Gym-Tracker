# Playbook: JSON API endpoint + front-end call

The NutrientAI API (`tracker/nutrition_views.py` + `static/nutrition.js`) is the reference.
Reuse its helpers and patterns instead of inventing new ones.

## Server side

```python
@login_required
@require_POST            # or @require_GET for reads
def api_thing_add(request):
    try:
        data = _body(request)                   # raises ValueError unless it is a JSON object
        cleaned = _clean_thing(data)            # raises ValueError with a user-safe message
    except ValueError as e:
        return _bad(str(e))                     # {"error": msg}, status 400
    obj = Thing.objects.create(user=request.user, **cleaned)
    return JsonResponse(_payload(request.user)) # return the fresh state the UI needs
```

Rules:

- `@login_required` + `@require_POST` / `@require_GET` on every endpoint.
- Parse with `_body(request)`. Never trust field types.
- Numbers go through a range-checked parser like `_dec(value, lo, hi)`. Strings are stripped and
  truncated to the model's `max_length`.
- Enum-like fields are checked against an allowlist (see how `source` and `meal` are handled).
- Errors: `{"error": "Plain sentence the user can act on."}` with 400 (bad input),
  404 (not found / not theirs), 429 or 502 (upstream service problems).
- Lookups of user-owned rows: `get_object_or_404(Model, id=..., user=request.user)`.
- Return the updated state (like `_day_payload`) so the front end re-renders from one source.
- Route: `path("<feature>/api/<thing>/", view, name="<feature>_api_<thing>")`.
  Deletes use `.../<int:id>/delete/` with POST, not DELETE.

## Front end

Use the same `api(url, body)` helper as `nutrition.js`:

- GET when `body` is undefined, otherwise POST JSON with `X-CSRFToken` read from the `csrftoken` cookie.
- `credentials: "same-origin"`.
- On non-2xx, throw an `Error` with `data.error` as the message.
- Show the result with the `toast(msg, isError)` pattern. Disable the button while in flight.
- Escape anything inserted into HTML with an `esc()` helper. Never inject raw server strings.
- Endpoint URLs come from `{% url %}` in the template config object, never hard-coded paths.

If a second feature needs these helpers, move `api`, `esc`, `toast`, `csrf` into a shared
`static/common.js` rather than copying them again, and note it in housekeeping.

## Tests

```python
def post(self, name, body, *args):
    return self.client.post(reverse(name, args=args), json.dumps(body), content_type="application/json")
```

Cover: happy path, each validation error, logged out (302), another user's object (404).
