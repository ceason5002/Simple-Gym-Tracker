"""Shared by the JSON endpoints: reading a request's body and sending errors back."""
import json

from django.http import JsonResponse


def read_body(request):
    """The request's JSON object. Raises ValueError (send it back as a 400) for anything else."""
    try:
        data = json.loads(request.body or b"{}")
        json.dumps(data, ensure_ascii=False).encode()    # rejects broken Unicode the database can't store
        if "\\u0000" in json.dumps(data):                # nor can Postgres store a null character
            raise ValueError
    except (ValueError, RecursionError):
        raise ValueError("Bad request.")
    if not isinstance(data, dict):
        raise ValueError("Bad request.")
    return data


def error(message, status=400):
    return JsonResponse({"error": message}, status=status)
