"""Login rate limit: slows down password guessing.

Works as an authentication backend plus two signals, so it covers every password login (the site's own page
and /admin/). Failures are counted per username + IP address, and per IP address across all usernames. There is
no limit on a username alone, because then a stranger could lock someone else out of their account.
"""
import hashlib
import logging

from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.db import DatabaseError
from django.dispatch import receiver

from .assistant_views import client_ip

log = logging.getLogger(__name__)

WINDOW = 15 * 60          # seconds, counted from the latest failure
MAX_PER_USER_IP = 5
MAX_PER_IP = 30


def _keys(request, username):
    ip = client_ip(request)
    # Hashed so any username is a safe cache key
    who = hashlib.sha256(f"{str(username).strip().lower()}|{ip}".encode("utf-8", "replace")).hexdigest()
    return f"login-fail:user:{who}", f"login-fail:ip:{ip}"


def is_blocked(request, username):
    user_key, ip_key = _keys(request, username)
    try:
        counts = cache.get_many([user_key, ip_key])
    except DatabaseError:     # cache table missing: let people log in rather than lock everyone out
        log.exception("login limit unavailable (run createcachetable)")
        return False
    return counts.get(user_key, 0) >= MAX_PER_USER_IP or counts.get(ip_key, 0) >= MAX_PER_IP


class LoginLimitBackend:
    """Listed first in AUTHENTICATION_BACKENDS. Stops the login before the password is checked."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        if request is not None and username and is_blocked(request, username):
            raise PermissionDenied
        return None           # not blocked: the next backend checks the password


@receiver(user_login_failed)
def count_failure(sender, credentials, request=None, **kwargs):
    username = credentials.get("username")
    # Tries made while blocked don't count, so the block always ends
    if request is None or not username or is_blocked(request, username):
        return
    try:
        for key in _keys(request, username):
            # set() rather than incr(): incr() resets the expiry to the cache default of 5 minutes
            cache.set(key, cache.get(key, 0) + 1, WINDOW)
    except DatabaseError:
        log.exception("login limit unavailable (run createcachetable)")


@receiver(user_logged_in)
def clear_failures(sender, request, user, **kwargs):
    if request is None:
        return
    try:
        cache.delete(_keys(request, user.get_username())[0])
    except DatabaseError:
        log.exception("login limit unavailable (run createcachetable)")
