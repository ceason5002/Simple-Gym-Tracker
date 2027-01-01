from . import drafts, patch_notes
from .theme import THEMES, build_custom


def theme_vars(request):
    key = "dark_gray"
    profile = getattr(request.user, "profile", None) if request.user.is_authenticated else None
    if profile:
        key = profile.theme or "dark_gray"
    if key == "custom" and profile:
        return {"theme_vars": build_custom(profile.custom_theme), "theme_key": key}
    return {"theme_vars": THEMES.get(key, THEMES["dark_gray"]), "theme_key": key}


def drafts_shown(request):
    """Which reviewed (or, on a development computer, draft) sections to link to."""
    return {"show": {name: drafts.shown(name) for name in drafts.REVIEWED}}


def release(request):
    """The newest version for the footer, and whether its patch notes should open by themselves."""
    user = request.user
    return {"release": patch_notes.current(), "release_is_news": user.is_authenticated and patch_notes.is_news_for(user)}
