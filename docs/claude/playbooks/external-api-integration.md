# Playbook: integrate an outside service

References: `tracker/nutrition.py` (USDA FoodData Central, Open Food Facts) and the YouTube
video lookup in `tracker/coach.py` with the `VideoCache` model.

## Pattern

1. **Settings.** `NEW_SERVICE_API_KEY = os.getenv("NEW_SERVICE_API_KEY", "")` in `config/settings.py`.
   Read it with `getattr(settings, "NEW_SERVICE_API_KEY", "")`.
2. **Client.** One `_client()` factory using `httpx.Client` with:
   - an explicit timeout (existing: `httpx.Timeout(8.0, connect=4.0)`)
   - a `User-Agent` identifying the app
   - default `trust_env=True` so PythonAnywhere's outbound proxy applies
3. **Errors.** Define a domain exception (like `FoodLookupError`). Wrap `httpx.HTTPError` in it.
   Map status codes to readable messages: 404 means "not found" (return `None`), 429 means rate
   limited (mention the key), anything else is "service returned N".
4. **Normalize.** Convert the provider's response into the app's own dict shape in a
   `normalize_<provider>()` function. Views and templates never see raw provider JSON.
5. **Graceful fallback when the key is missing.** The feature should still work in a reduced way
   (USDA uses `DEMO_KEY`; YouTube returns a search link). Never crash a page because a key is blank.
6. **Cache when calls are expensive or rate-limited.** Use a small model keyed by the query, like
   `VideoCache(query unique, results JSON, fetched_at)`. Check the cache before calling out.
7. **Attribution.** If the data license requires it (Open Food Facts is ODbL), show a source note
   in the UI, as the food search panel does.

## Hosting check

Free PythonAnywhere accounts can only reach allowlisted hosts. For every new host:

- check whether it's reachable from PythonAnywhere free, and tell Chris if it isn't
- add it to the "Known gaps" list in `housekeeping.md` until confirmed

## Tests

- Unit test `normalize_*()` with a recorded sample payload (no network).
- View tests with the key blanked via `override_settings(..._API_KEY="")` to cover the fallback.
- Cache tests: seed the cache model, `mock.patch("httpx.Client")`, assert it was not called.
- Error tests: mock a 429 / 500 and assert the user gets the readable error.

## Done when

- [ ] Works with the key, without the key, and when the service is down
- [ ] Env var documented (housekeeping table + deploy guide)
- [ ] No test touches the network
