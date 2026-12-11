import json
import logging

from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from . import assistant

log = logging.getLogger(__name__)
LIMIT_PER_HOUR = 60


@login_required
@require_POST
def api_ask(request):
    try:
        body = json.loads(request.body or b"{}")
    except ValueError:
        return JsonResponse({"error": "Bad request."}, status=400)
    question = (body.get("question") or "").strip()
    if not question:
        return JsonResponse({"error": "Ask a question first."}, status=400)

    key = f"coach-rate:{request.user.pk}"
    used = cache.get_or_set(key, 0, 3600)
    if used >= LIMIT_PER_HOUR:
        return JsonResponse({"error": "That's a lot of questions. Try again in a bit."}, status=429)
    cache.incr(key)

    try:
        return JsonResponse(assistant.ask(request.user, question, body.get("history")))
    except Exception:
        log.exception("coach chat failed")
        return JsonResponse({"error": "The coach couldn't answer right now. Try again in a moment."}, status=502)
