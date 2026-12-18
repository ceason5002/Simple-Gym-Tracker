# Playbook: AI coach chatbox with RAG + tool calling

Goal: the Groq-backed coach answers from the app's own data and from vetted training knowledge
instead of guessing, and a limited version is available to visitors who aren't logged in.

## Architecture

| Question type | Mechanism | Data |
|---|---|---|
| Exercise -> muscles/equipment, the user's lifts, food macros | **Tool calling.** The model asks for a tool, Django runs the query, results go back to the model. | `workout_library.EXERCISES`, `LiftEntry`, `coach.py`, `nutrition.search_usda` |
| Splits, hypertrophy principles, volume, frequency, "why" questions | **RAG.** Retrieve the most relevant chunks of vetted docs and inject them into the prompt. | `docs/coach_knowledge/*.md` + `evidence.STUDIES` |

Constraints that shape the choices:

- **SQLite, not Postgres.** No pgvector. The knowledge base is small (dozens to low hundreds of
  chunks), so store embeddings in a model field (JSON or binary) and compute cosine similarity in
  Python. That is fast enough at this size. `sqlite-vec` is an option only if it grows a lot.
- **PythonAnywhere free plan.** Limited CPU/disk and an outbound allowlist. Running a local
  embedding model there may be impractical, and Groq or any embedding API host must be reachable.
  Consider keyword/BM25 retrieval as a no-embedding fallback for a corpus this small.
- **Groq free tier limits.** Guests must be rate-limited so they can't use up the quota.

Prerequisite: run `rename-to-vitality.md` first. The coach introduces itself as the Vitality
coach, and new templates, prompts, and User-Agent strings use "Vitality".

## Phases (stop after each, summarize, wait for go-ahead)

### Phase 0 - Discovery (read only)
- Locate the existing chatbox: view, template, JS, route, how it calls Groq, how it's login-gated.
- Confirm which Groq models support tool calling and whether Groq offers embeddings (check docs).
- Check what hosts are reachable from PythonAnywhere free for the options being considered.
- Recommend a retrieval approach (API embeddings, local embeddings computed offline, or BM25)
  with tradeoffs for this hosting setup. Wait for Chris to pick.

### Phase 1 - Tool calling
- `tracker/coach_tools.py` with JSON schemas + handlers:
  - `find_exercises(muscle, equipment=None, limit=8)` from `EXERCISES` / `GROUPS`
  - `exercise_details(name)` via `match_exercise()`, includes `evidence.for_exercise()`
  - `food_macros(query, limit=5)` via `nutrition.search_usda` (handle `FoodLookupError`)
  - logged-in only: `my_recent_lifts(exercise=None, limit=10)` and `my_next_workout()` using
    `coach.build_history` / `coach.next_day`, always scoped to `request.user`
- Validate params, cap result sizes, return plain dicts. Max 3 tool rounds per message.

### Phase 2 - Knowledge base
- `docs/coach_knowledge/` with 5 starter docs: training splits, hypertrophy basics, frequency,
  progressive overload, rest and recovery. Written in plain words, consistent with `evidence.py`,
  each ending with "Sources to verify". Mark every file DRAFT until Chris reviews it.
- Also index each `evidence.STUDIES` entry as its own chunk (cite + kind + finding).

### Phase 3 - Retrieval
- Model `KnowledgeChunk(source, heading, content, embedding, updated_at)` + migration.
- Management command `python manage.py ingest_knowledge`: split by heading (about 300-500
  tokens, small overlap), embed, upsert, delete chunks for removed docs. Idempotent.
- `retrieve(question, k=4)` with a similarity threshold. Below threshold, inject nothing.
- System prompt: answer from tool results and retrieved context first; say when unsure;
  never invent numbers or studies; keep the not-medical-advice line.

### Phase 4 - Public chatbox
- Add the chatbox to the logged-out home page, reusing the same component.
- Guests: RAG + `find_exercises` / `exercise_details` / `food_macros` only. Enforce the tool
  allowlist on the server based on `request.user.is_authenticated`.
- Rate limit guests per IP and per session (Django cache-based counter is enough; no new
  dependency needed). On limit, reply with a "sign up to keep chatting" message.
- Cap message length and history length sent to Groq. CSRF stays on. Key stays server-side.

### Phase 5 - Tests
- Tools: valid, invalid, limits, user scoping. Retriever: threshold behavior with fake embeddings.
- Guest cannot trigger user tools even with a crafted request. Rate limit returns the right message.
- Mock Groq and embeddings; no network in tests.
- Give Chris 8-10 manual test questions covering RAG only, tool only, both, and off-topic.

## Data sources noted for later

- free-exercise-db (github.com/yuhonas/free-exercise-db), public domain, 800+ exercises with
  primary/secondary muscles. Could expand `EXERCISES` or back the `find_exercises` tool.
  Note: current `library_id` keys must stay stable for saved plans.
- wger REST API: public read-only exercise data, muscles and equipment filters.
- PubMed Central open-access reviews for knowledge docs. Summarize in your own words; do not
  copy copyrighted text from fitness sites.

## Decisions taken (2026-12-17)

- Retrieval is BM25 keyword search (`assistant.retrieve`), not embeddings: no second provider or key,
  works offline and in tests. `KnowledgeChunk.embedding` is left empty so vectors can be added later.
- Cutoffs: a passage must score at least `MIN_SCORE` (2.0) and at least `REL_SCORE` (40%) of the best hit.
- DRAFT knowledge passages are retrieved only when `DEBUG` is on.
- Model: `openai/gpt-oss-120b` (tool calling, no parallel calls; fine with `MAX_ROUNDS = 3`).
- Guest limits: 10/hour per IP, 10/hour per session, 200/hour for all guests; users 60/hour.
  Counters live in the database cache (`createcachetable`).
