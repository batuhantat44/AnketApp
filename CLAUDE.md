# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Source of truth

[docs/CLAUDE.md](docs/CLAUDE.md) is the full project guide for "Kararsızım" (Turkish poll app): data model, URLs/endpoints, allowed packages, and the 7-phase plan. Read it before starting a phase. Work is done **one phase at a time** (only the requested phase, then stop with a summary, test steps and a commit message suggestion). Phases 1-5 are done (the local `.env` points at the real Supabase DB via the session pooler, migrated with RLS enabled — don't write test data there without cleaning up); Phase 6 (Vercel) is next.

## Stack constraints

Django (session auth, no DRF), plain HTML/CSS/JS via Django templates + `static/` (no frontend framework or build step), Supabase used only as managed Postgres (no Supabase Auth/SDK), deployed to Vercel. Only these packages are allowed: `django`, `psycopg2-binary`, `dj-database-url`, `python-dotenv`, `whitenoise` — justify before adding any other.

## Commands

Use the project venv (`.venv`); on Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe manage.py runserver
.\.venv\Scripts\python.exe manage.py check          # must be clean at the end of every phase
.\.venv\Scripts\python.exe manage.py makemigrations
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py test polls.tests.TestClassName.test_name   # single test
```

No linter is configured.

## Architecture notes

- `config/settings.py` reads `.env` via python-dotenv; `DATABASE_URL` empty → local SQLite (`db.sqlite3`), otherwise `dj_database_url` (Supabase pooler in prod, `conn_max_age=0`).
- Apps: `accounts` (custom `AbstractUser` with `username_key` for Turkish-aware uniqueness; login backend accepts username or email) and `polls` (Poll/Option/Vote, views, JSON API). Templates live in the top-level `templates/` (`base.html` + per-app dirs), not inside apps.
- Poll lists use `Count("options")` annotation, which makes Django ignore `Meta.ordering` — keep the explicit `.order_by("-created_at", "-id")` in `polls/views.py:poll_queryset`. The 2–4 option rule is validated server-side in `polls/forms.py:PollForm` (options come from repeated `options` POST fields); `poll_form.js` is only UX.
- Voting is open to guests: dedupe by `user` when logged in, else by `session_key`, enforced with partial DB unique constraints on `Vote` (catch `IntegrityError` → 409). JSON API lives in `polls/api.py` (hand-written, no DRF; CSRF stays on, `vote.js` sends `X-CSRFToken` taken from `data-csrf` on `#poll-vote`). Percents use largest-remainder rounding so they sum to exactly 100. Poll list annotations need `Count(..., distinct=True)` because options and votes joins multiply rows. Only usernames are ever shown publicly, never emails.
- Usernames allow Turkish letters, so case-insensitive uniqueness needs explicit normalization (Turkish `İ/i`, `I/ı`) rather than plain `lower()`.
- Postgres settings (SSL required, `CONN_MAX_AGE=0`, no server-side cursors) are applied automatically in `config/settings.py` when `DATABASE_URL` is set; an empty value falls back to SQLite. `manage.py enable_rls` enables RLS (no policies) on every table and must be re-run after migrations that add tables. Run migrations through the Supabase session pooler (5432), the app uses the transaction pooler (6543); see README.md.
- Decisions already made: RLS enabled on all Supabase tables; commit `staticfiles/` (collectstatic output) for Vercel in Phase 6; `api/index.py` will expose the WSGI `app`.

## Conventions

UI text in Turkish; code, identifiers and filenames in English. Never commit `.env` or real secrets; ask the user for Supabase credentials when needed.

