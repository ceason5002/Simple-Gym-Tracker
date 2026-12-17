"""Coach chat endpoint. Open to everyone: guests get the shared tools only and tighter limits.

Which tools a guest may use is decided in coach_tools.allowed_tools() from request.user, so a crafted request
can't reach the user tools. Rate limits live in the cache (the database cache in settings), counted per hour.
"""
import json
import logging
import time

from django.core.cache import cache
from django.http import JsonResponse
from django.urls import reverse
from django.views.decorators.http import require_POST

from . import assistant

log = logging.getLogger(__name__)

USER_PER_HOUR = 60
GUEST_PER_HOUR_IP = 10
GUEST_PER_HOUR_SESSION = 10
GUEST_PER_HOUR_SITE = 200     # all guests together, so guests can't use up the Groq free tier
GUEST_MAX_QUESTION = 300


def client_ip(request):
    # PythonAnywhere's front end puts the visitor's address in X-Real-IP; REMOTE_ADDR is the fallback locally.
    return (request.META.get("HTTP_X_REAL_IP") or request.META.get("REMOTE_ADDR") or "unknown").strip()[:64]


def _bucket():
    return int(time.time() // 3600)


def _count(key):
    return cache.get(f"{key}:{_bucket()}", 0)


def _bump(key):
    k = f"{key}:{_bucket()}"
    cache.add(k, 0, 3700)
    try:
        cache.incr(k)
    except ValueError:          # expired between add and incr
        cache.set(k, 1, 3700)


def _session_count(request):
    data = request.session.get("coach_guest") or {}
    return data.get("n", 0) if data.get("bucket") == _bucket() else 0


def _bump_session(request):
    request.session["coach_guest"] = {"bucket": _bucket(), "n": _session_count(request) + 1}


def _limited(message, signup=False):
    body = {"error": message}
    if signup:
        body["signup_url"] = reverse("signup")
    return JsonResponse(body, status=429)


@require_POST
def api_ask(request):
    try:
        body = json.loads(request.body or b"{}")
    except ValueError:
        return JsonResponse({"error": "Bad request."}, status=400)
    if not isinstance(body, dict):
        return JsonResponse({"error": "Bad request."}, status=400)
    question = body.get("question")
    question = question.strip() if isinstance(question, str) else ""
    if not question:
        return JsonResponse({"error": "Ask a question first."}, status=400)

    user = request.user
    if user.is_authenticated:
        key = f"coach-rate:user:{user.pk}"
        if _count(key) >= USER_PER_HOUR:
            return _limited("That's a lot of questions. Try again in a bit.")
        _bump(key)
    else:
        if len(question) > GUEST_MAX_QUESTION:
            return JsonResponse({"error": f"Keep it under {GUEST_MAX_QUESTION} characters."}, status=400)
        ip_key, site_key = f"coach-rate:ip:{client_ip(request)}", "coach-rate:guests"
        if _count(ip_key) >= GUEST_PER_HOUR_IP or _session_count(request) >= GUEST_PER_HOUR_SESSION:
            return _limited("You've used your free questions for this hour. Sign up to keep chatting.", signup=True)
        if _count(site_key) >= GUEST_PER_HOUR_SITE:
            return _limited("The coach is busy right now. Sign up to keep chatting, or try again later.", signup=True)
        _bump(ip_key)
        _bump(site_key)
        _bump_session(request)

    try:
        return JsonResponse(assistant.ask(user, question, body.get("history")))
    except Exception:
        log.exception("coach chat failed")
        return JsonResponse({"error": "The coach couldn't answer right now. Try again in a moment."}, status=502)
