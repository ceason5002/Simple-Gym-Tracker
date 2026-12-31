"""Which database to use, and locking down Supabase's public API."""
from urllib.parse import parse_qsl, unquote, urlsplit


# Never repeats the address: this ends up in build logs
BAD_URL = ("DATABASE_URL must look like postgresql://user:password@host:port/name, with no quotes or [ ] brackets around "
           "the password. Symbols in the password must be percent-encoded.")


def from_url(url):
    """Turn postgresql://user:password@host:port/name into a Django DATABASES entry."""
    try:
        u = urlsplit(url.strip())
        port = u.port or 5432
        usable = u.scheme in ("postgres", "postgresql") and u.hostname and u.path.strip("/")
    except ValueError:           # Python's own message can repeat part of the password, so it is dropped
        usable = False
    if not usable:
        raise ValueError(BAD_URL)
    options = {k: v for k, v in parse_qsl(u.query) if k == "sslmode"}
    if u.hostname not in ("localhost", "127.0.0.1"):
        options.setdefault("sslmode", "require")
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": unquote(u.path.strip("/")), "USER": unquote(u.username or ""), "PASSWORD": unquote(u.password or ""),
        "HOST": u.hostname, "PORT": str(port), "OPTIONS": options,
        # Supabase's transaction pooler gives each transaction a different connection, so nothing may outlive one
        "CONN_MAX_AGE": 0, "DISABLE_SERVER_SIDE_CURSORS": True,
    }


def enable_rls(connection):
    """Turn on row-level security for every table, with no policies: Supabase's public Data API then sees nothing.

    Django is unaffected, because it connects as the tables' owner. Safe to repeat. Does nothing on SQLite.
    """
    if connection.vendor != "postgresql":
        return
    with connection.cursor() as c:
        c.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND NOT rowsecurity "
                  "AND tableowner = current_user")
        for (table,) in c.fetchall():
            c.execute(f"ALTER TABLE public.{connection.ops.quote_name(table)} ENABLE ROW LEVEL SECURITY")
