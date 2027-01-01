"""Settings for check.py: the real settings, made quick and unable to reach anything outside this computer."""
from .settings import *  # noqa: F401,F403
from .settings import DATABASES

if DATABASES["default"].get("HOST", "") not in ("", "localhost", "127.0.0.1"):
    raise RuntimeError("DATABASE_URL points at a remote database. Tests only run on a local one.")

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]      # quick on purpose; tests only
STORAGES = {"staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}}
GROQ_API_KEY = USDA_API_KEY = YOUTUBE_API_KEY = ""
