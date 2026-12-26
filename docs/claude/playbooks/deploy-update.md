# Playbook: ship an update to PythonAnywhere

Full first-time setup is in `DEPLOY_PYTHONANYWHERE.md`. This is the routine update. Claude Code
cannot run these on the server. Prepare the change locally, then give Chris the exact steps.

## Before pushing (local)

- [ ] `python manage.py test tracker` passes
- [ ] `python manage.py makemigrations --check --dry-run` reports no missing migrations
- [ ] `requirements.txt` updated if a package was added (`pip freeze` only the new package, don't
      churn every pin)
- [ ] New env vars listed for Chris with where to get each key
- [ ] `DJANGO_DEBUG=0 python manage.py check --deploy` reviewed for new warnings

## On PythonAnywhere (Bash console)

```bash
cd ~/Simple-Gym-Tracker
source .venv/bin/activate
cp db.sqlite3 ~/db-backup-$(date +%F).sqlite3    # before any migration
git pull
pip install -r requirements.txt
python manage.py migrate
python manage.py createcachetable
python manage.py ingest_knowledge
python manage.py collectstatic --noinput
```

Then add any new keys to `~/Simple-Gym-Tracker/.env` and click **Reload** on the Web tab.

## After reload

- Open the site and the pages touched by the change.
- If something breaks, the **Error log** on the Web tab has the traceback.
- New outside service? Confirm it is reachable from the free plan's allowlist (see
  external-api-integration playbook).

## Reminders

- Free sites must be renewed monthly ("Run until 1 month from today").
- Render (`build.sh`) is the secondary host. Its free tier wipes SQLite on each deploy,
  so don't treat it as the real data host.

## What to tell Chris at the end

A short list: commits included, migrations to run (yes/no), new env vars (name + where to get it),
and anything to check by hand after reload.
