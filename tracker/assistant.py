"""Coach chat: answers questions from the app's own fitness data (retrieval-augmented generation).

The knowledge base is built from the exercise library, the research studies, the progression rules and the
nutrition formulas, plus the signed-in user's recent lifts. A small BM25 keyword index picks the passages
for each question, and Groq (OpenAI-compatible API) writes the answer from those passages only.
"""
import json
import logging
import math
import re
from collections import Counter
from functools import lru_cache

from django.conf import settings

from . import coach, coach_tools, evidence, nutrition
from .workout_library import EXERCISES, GROUPS, PROGRAMS, alternatives

log = logging.getLogger(__name__)

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_MODEL = "openai/gpt-oss-120b"
MAX_QUESTION = 500
TOP_K = 6
MIN_SCORE = 2.0      # BM25 score below which a passage is treated as unrelated (see tests)
REL_SCORE = 0.4      # also drop passages scoring under 40% of the best one (keeps the context on topic)

SYSTEM = """You are the Vitality coach, the assistant in Vitality, a progressive-overload lifting and nutrition app.
How to answer:
- Answer from tool results and the context passages first. Use a tool when the question needs exact facts: an
  exercise's muscles, exercises for a muscle, food macros, or the user's own lifts and next workout.
- Never invent numbers, studies, foods or links. Only mention a study if it appears in the passages or tool results.
- Passages marked [unreviewed draft] are not yet checked: you may use their general advice, but say "generally" and
  do not quote their numbers as research.
- If the passages and tools don't cover the question, say you're not sure and suggest what the user could ask
  instead. Politely decline questions unrelated to training, nutrition or this app.
- Keep answers short: two to five sentences, or a short bulleted list. Plain text with at most **bold** and "- "
  bullets. No tables, no headings, no citation markers.
- This is general guidance, not medical advice. For pain, injury or a medical condition, tell the user to see a
  professional."""


# ---------------------------------------------------------------------------
# Knowledge base
# ---------------------------------------------------------------------------

def _doc(title, text):
    return {"title": title, "text": text}


@lru_cache(maxsize=1)
def library_docs():
    docs = []
    for ex_id, e in EXERCISES.items():
        sec = ", ".join(GROUPS[g] for g in e["secondary"]) or "none"
        alts = [EXERCISES[a]["name"] for a in alternatives(ex_id, limit=4)]
        progs = sorted({f'{p["name"]} ({d["name"]}: {s} sets of {r})'
                        for p in PROGRAMS.values() for d in p["days"] for (x, s, r) in d["exercises"] if x == ex_id})
        inc = coach.increment_for(ex_id)
        text = (f'{e["name"]} is a {e["equipment"]} exercise. Primary muscle: {GROUPS[e["primary"]]}. '
                f'Secondary muscles: {sec}. Also called: {", ".join(e["aliases"]) or "none"}. '
                f'When it is time to progress, the app adds {inc:g} lb. ')
        if alts:
            text += f'Alternatives for the same muscle: {", ".join(alts)}. '
        if progs:
            text += f'Used in: {"; ".join(progs)}. '
        research = evidence.for_exercise(ex_id)
        if research:
            text += f'Research: {research["how"]} {research["finding"]} ({research["cite"]}).'
        docs.append(_doc(e["name"], text))

    for g, label in GROUPS.items():
        prim = [e["name"] for e in EXERCISES.values() if e["primary"] == g]
        secd = [e["name"] for e in EXERCISES.values() if g in e["secondary"]]
        text = f'Best exercises for {label.lower()} (primary): {", ".join(prim) or "none"}. '
        if secd:
            text += f'Also trained as a secondary muscle by: {", ".join(secd)}.'
        docs.append(_doc(f"{label} exercises", text))

    for p in PROGRAMS.values():
        docs.append(_doc(p["name"], f'{p["name"]} program. {p["blurb"]} Level: {p["level"]}. Days per week: '
                                    f'{p["days_per_week"]}. Training days: {", ".join(d["name"] for d in p["days"])}.'))
        for d in p["days"]:
            rows = "; ".join(f'{EXERCISES[x]["name"]} {s} sets x {r} reps' for (x, s, r) in d["exercises"])
            docs.append(_doc(f'{p["name"]}: {d["name"]} day',
                             f'{d["name"]} day of the {p["name"]} program. Focus: '
                             f'{", ".join(GROUPS[f] for f in d["focus"])}. Workout: {rows}.'))

    for s in evidence.STUDIES.values():
        docs.append(_doc(s["cite"], f'{s["kind"]}. {s["finding"]} Source: {s["cite"]}.'))
    docs.append(_doc("Weekly sets and frequency targets",
                     f"Aim for at least {evidence.WEEKLY_SET_TARGET} hard sets per muscle per week and train each "
                     f"muscle at least {evidence.WEEKLY_FREQ_TARGET} times a week (Schoenfeld volume and frequency "
                     "meta-analyses). A set counts fully for the primary muscle and half for each secondary muscle."))

    top, stall, deload = coach.TOP_OF_RANGE_REPS, coach.STALL_SESSIONS, coach.DELOAD
    docs += [
        _doc("When to add weight (progressive overload)",
             f"If you hit {top} or more reps at the same weight in two sessions in a row, add weight next time: "
             "5 lb for upper-body lifts, 10 lb for lower-body lifts like squats and deadlifts."),
        _doc("Building reps before adding weight",
             f"If you just moved up in weight, stay there until you can do {top} reps. Otherwise try for one more "
             "rep at the same weight as last time (double progression)."),
        _doc("What to do when a lift stalls (plateau, deload)",
             f"A lift is stalled when your newest session is no better than the one {stall} sessions ago (same "
             f"weight, no extra reps). If you got {top} or more reps in both of your last two sessions, it isn't a stall: "
             f"add weight. Fix for a stall: a lighter week at about {float(deload) * 100:g}% of your working weight, "
             "rounded to the nearest 2.5 lb, or swap in another exercise for the same muscle for a few weeks."),
        _doc("Which workout day to do next",
             "The Suggested page picks the program day whose main muscle group has rested the longest. Muscles you "
             "have never logged count as most rested."),
    ]

    act = ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in nutrition.ACTIVITY_FACTORS.items())
    goals = ", ".join(f"{k} {v:+d} calories" for k, v in nutrition.GOAL_CALORIE_DELTA.items())
    prot = ", ".join(f"{v} g per lb of body weight to {k}" for k, v in nutrition.PROTEIN_G_PER_LB.items())
    d = nutrition.DEFAULT_TARGETS
    docs += [
        _doc("How daily calories are calculated (TDEE, maintenance)",
             "Maintenance calories use Mifflin-St Jeor: BMR = 10 x weight(kg) + 6.25 x height(cm) - 5 x age, plus 5 "
             f"for men or minus 161 for women, times an activity factor ({act}). Goal adjustment: {goals} (about "
             f"1 lb a week loss when cutting). Calories never go below {nutrition.MIN_CALORIES}."),
        _doc("Protein, fat and carb targets",
             f"Protein: {prot} (higher when cutting to keep muscle). Fat: {nutrition.FAT_SHARE * 100:g}% of "
             "calories. Carbs fill the remaining calories (protein and carbs 4 calories per gram, fat 9)."),
        _doc("How much water to drink",
             f"Daily water target: {nutrition.WATER_OZ_PER_LB} oz per lb of body weight. Without a profile the "
             f"app uses {d['water_oz']} oz."),
        _doc("Default nutrition targets",
             f"With an incomplete NutrientAI profile the app uses {d['calories']} calories, {d['protein']} g protein, "
             f"{d['carbs']} g carbs, {d['fat']} g fat and {d['water_oz']} oz water. Manual overrides always win."),
    ]
    return tuple(docs)


def user_docs(user):
    # Lifts and next workout come from the my_recent_lifts / my_next_workout tools, only when asked.
    if not getattr(user, "is_authenticated", False):
        return []
    from .models import NutritionProfile

    docs = []
    prog = PROGRAMS.get(getattr(getattr(user, "profile", None), "active_program", ""), None)
    facts = [f"Active program: {prog['name']}."] if prog else []
    np = NutritionProfile.objects.filter(user=user).first()
    if np and nutrition.profile_is_complete(np):
        t = nutrition.compute_targets(np)
        facts.append(f"Body weight {float(np.weight_lb):g} lb, goal: {np.goal}. Daily targets: {t.calories} calories, "
                     f"{t.protein} g protein, {t.carbs} g carbs, {t.fat} g fat, {t.water_oz} oz water.")
    if facts:
        docs.append(_doc("Your profile", " ".join(facts)))
    return docs


# ---------------------------------------------------------------------------
# Retrieval (BM25, no downloads)
# ---------------------------------------------------------------------------

STOP = set("a an and are as at be by can do does for from how i if in is it its me my of on or should so much many need "
           "that the this to what when which with you your".split())
SYNONYMS = {
    "pecs": "chest", "lats": "back", "delts": "shoulders", "abs": "core", "hammies": "hamstrings",
    "glute": "glutes", "bicep": "biceps", "tricep": "triceps", "plateau": "stalled", "stuck": "stalled",
    "cut": "lose", "cutting": "lose", "bulk": "gain", "bulking": "gain", "hydration": "water",
}


def tokens(text):
    out = []
    for w in re.findall(r"[a-z0-9]+", text.lower()):
        if w in STOP:
            continue
        w = SYNONYMS.get(w, w)
        out.append(w[:-1] if len(w) > 4 and w.endswith("s") else w)
    return out


def search(docs, query, k=TOP_K, k1=1.5, b=0.75):
    return [d for _, d in scored_search(docs, query, k, k1, b)]


def scored_search(docs, query, k=TOP_K, k1=1.5, b=0.75):
    """BM25 over title + text. Returns [(score, doc)] best first, only docs that share a word with the query."""
    tfs = [Counter(tokens(d["title"] + " " + d["title"] + " " + d["text"])) for d in docs]
    lens = [sum(t.values()) for t in tfs]
    avg = sum(lens) / max(1, len(lens))
    df = Counter(w for t in tfs for w in t)
    n = len(docs)
    scored = []
    for i, tf in enumerate(tfs):
        s = 0.0
        for w in tokens(query):
            f = tf.get(w)
            if f:
                idf = math.log(1 + (n - df[w] + 0.5) / (df[w] + 0.5))
                s += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * lens[i] / avg))
        if s > 0:
            scored.append((s, docs[i]))
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:k]


def knowledge_docs():
    """Passages from docs/coach_knowledge (via ingest_knowledge). DRAFT files are only used in DEBUG."""
    from .models import KnowledgeChunk

    qs = KnowledgeChunk.objects.all()
    if not settings.DEBUG:
        qs = qs.filter(draft=False)
    return [{"title": f"{c.title}: {c.heading}", "text": c.content, "draft": c.draft} for c in qs]


def retrieve(question, k=TOP_K):
    """Best passages from the app data and the knowledge docs. Passages scoring under MIN_SCORE are dropped,
    so an off-topic question gets no context at all instead of loosely related noise."""
    hits = scored_search(list(library_docs()) + knowledge_docs(), question, k=k)
    if not hits:
        return []
    floor = max(MIN_SCORE, hits[0][0] * REL_SCORE)
    return [d for s, d in hits if s >= floor]


# ---------------------------------------------------------------------------
# Answering
# ---------------------------------------------------------------------------

def _clean_history(history, guest=False):
    """Keep only well-formed user/assistant turns, capped in count and length (tighter for guests)."""
    turns, size = (4, 600) if guest else (6, 1500)
    out = []
    for m in (history if isinstance(history, list) else [])[-turns:]:
        if isinstance(m, dict) and m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str):
            out.append({"role": m["role"], "content": m["content"][:size]})
    return out


def ask(user, question, history=None):
    """Returns {"answer": str, "sources": [titles]}."""
    question = (question or "").strip()[:MAX_QUESTION]
    found = retrieve(question)
    hits = user_docs(user) + found
    sources = [d["title"] for d in found]
    context = "\n\n".join(f"{d['title']}{' [unreviewed draft]' if d.get('draft') else ''}\n{d['text']}"
                           for d in hits) or "(no matching passages)"

    if not settings.GROQ_API_KEY:
        top = found[:2]
        text = "\n\n".join(f"**{d['title']}**\n{d['text']}" for d in top) or "I couldn't find anything on that."
        return {"answer": text + "\n\n(The coach needs a GROQ_API_KEY in .env to write full answers.)",
                "sources": [d["title"] for d in top]}

    from openai import OpenAI
    client = OpenAI(base_url=GROQ_BASE_URL, api_key=settings.GROQ_API_KEY, timeout=30)
    guest = not getattr(user, "is_authenticated", False)
    msgs = [{"role": "system", "content": SYSTEM}, *_clean_history(history, guest),
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"}]
    answer, used = _complete(client, msgs, user)
    return {"answer": answer, "sources": sources[:4], "tools": used}


def _complete(client, msgs, user):
    """Chat with tool calling: up to MAX_ROUNDS rounds of tool calls, then a final answer without tools."""
    model = getattr(settings, "GROQ_MODEL", DEFAULT_MODEL)
    tools = coach_tools.specs(user)
    used = []
    for round_no in range(coach_tools.MAX_ROUNDS + 1):
        final = round_no == coach_tools.MAX_ROUNDS
        kwargs = {"tool_choice": "none"} if final else {}
        resp = client.chat.completions.create(model=model, messages=msgs, tools=tools, temperature=0.2,
                                              max_tokens=600, **kwargs)
        msg = resp.choices[0].message
        calls = [] if final else list(msg.tool_calls or [])
        if not calls:
            return (msg.content or "").strip(), used
        msgs.append({"role": "assistant", "content": msg.content or "",
                     "tool_calls": [{"id": c.id, "type": "function",
                                     "function": {"name": c.function.name, "arguments": c.function.arguments}}
                                    for c in calls]})
        for c in calls:
            result = coach_tools.run(c.function.name, c.function.arguments, user)
            used.append(c.function.name)
            msgs.append({"role": "tool", "tool_call_id": c.id, "content": json.dumps(result, default=str)[:6000]})
    return "", used
