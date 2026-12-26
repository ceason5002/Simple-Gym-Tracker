# Deploying to Vercel with Supabase

Vercel runs the Django app; Supabase holds the data in Postgres. PythonAnywhere can keep running until this works.
Vercel finds `manage.py` and collects static files by itself, so there is no build command to set.

Only Chris enters keys and passwords. Never commit them or paste them into a chat.

## 1. Get the database address

In the Supabase project, click **Connect** and copy the **Transaction pooler** string (port 6543). Replace
`[YOUR-PASSWORD]` with the database password. If it is lost, reset it under **Database > Settings**.

## 2. Load the data

Download the live `db.sqlite3` from PythonAnywhere's **Files** tab (free accounts can't connect to Postgres from there).
Then, in the project folder on the Mac:

```bash
source .venv/bin/activate
read -rs "DATABASE_URL?Paste the address, then Enter: " && export DATABASE_URL
python manage.py import_sqlite ~/Downloads/db.sqlite3
unset DATABASE_URL
```

It creates the tables, copies everything, compares every row, and keeps nothing if anything differs. The SQLite file
is not changed. Don't put `DATABASE_URL` in the local `.env`, or `runserver` would edit the live data.
Anything logged on the old site after the download is not included.

## 3. Create the Vercel project

Import the GitHub repository. Before the first deploy, add these environment variables:

| Name | Value |
|---|---|
| `DATABASE_URL` | the address from step 1 |
| `DJANGO_SECRET_KEY` | a new long random string |
| `GROQ_API_KEY`, `USDA_API_KEY`, `YOUTUBE_API_KEY` | the same as on PythonAnywhere (optional) |

## 4. Later updates

The live site is published from the `v2` branch. Make a backup before every update (see Backups).

A push deploys the code but does not migrate the database. When a change has migrations, run them first from the Mac:
repeat step 2 with `python manage.py migrate` (and `ingest_knowledge` after editing the coach docs) instead of
`import_sqlite`.

## Backups

```bash
python manage.py backup_data
```

Paste the **Transaction pooler** address from Supabase as it is shown, then type the database password. Both stay hidden.
It saves a dated file in `~/Vitality backups` after checking every row, and only reads from the live database. Run it
weekly and before each update. The files contain every account, so keep them private. To restore one, load it into an
empty database with `import_sqlite` (step 2).

## Safety

Row-level security is switched on for every table after each migration, so Supabase's public Data API can't read them.
Turning the Data API off in the Supabase project settings as well is a good second lock; the app doesn't use it.
