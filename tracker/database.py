"""Which database to use, and locking down Supabase's public API."""
from urllib.parse import parse_qsl, unquote, urlsplit


def from_url(url):
    """Turn postgresql://user:password@host:port/name into a Django DATABASES entry."""
    u = urlsplit(url.strip())
    if u.scheme not in ("postgres", "postgresql") or not u.hostname or not u.path.strip("/"):
        raise ValueError("DATABASE_URL must look like postgresql://user:password@host:port/name")   # never echo it
    options = {k: v for k, v in parse_qsl(u.query) if k == "sslmode"}
    if u.hostname not in ("localhost", "127.0.0.1"):
        options.setdefault("sslmode", "require")
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": unquote(u.path.strip("/")), "USER": unquote(u.username or ""), "PASSWORD": unquote(u.password or ""),
        "HOST": u.hostname, "PORT": str(u.port or 5432), "OPTIONS": options,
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
