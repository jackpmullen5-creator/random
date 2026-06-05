# Loan Portfolio Management Tool

An internal web application for managing a bank's loan portfolio: borrower
profiles, loans, guarantors, past financials, and recurring document/review
collection tracking.

**Design principles (Phase 1):**

- **Self-contained.** Runs entirely on your own server. The app makes **no
  outbound network calls** — there is no external API, no CDN, no telemetry.
- **Human-driven data flow.** Data only enters or leaves through deliberate
  human action: typing in the app, a one-time CSV import, or a CSV export.
- **Single dependency.** Only Django. Everything else is the Python standard
  library, so deployment is simple.
- **Built-in database.** Uses SQLite (a single file on the server) out of the
  box. Can be pointed at PostgreSQL/MySQL later with no code changes.

---

## What's included (Phase 1)

| Module | Status |
|---|---|
| Borrower profiles (6-digit customer ID, high-level credit view) | ✅ |
| Multiple loans per borrower | ✅ |
| Guarantors (shared across borrowers) | ✅ |
| Past financials page | ✅ |
| Document / financial / review tracking with per-item intervals | ✅ |
| Approve action that rolls the due date to the next interval | ✅ |
| Dashboard of overdue + due-within-2-months items | ✅ |
| CSV export (by borrower or whole database) | ✅ |
| One-time CSV borrower import | ✅ |
| Admin-managed logins & roles (Django admin) | ✅ |

**Deferred to later phases (by design):** email-template generation, the
AI-assisted underwriting module + one-page summarizer (intended to live
separately under a Claude enterprise plan, pending compliance review), and the
borrowing-base module for asset-based loans.

---

## Running it locally (for development/demo)

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_data          # optional: load realistic sample data
python manage.py createsuperuser    # create the first admin login
python manage.py runserver
```

Then open http://127.0.0.1:8000/ and sign in.

- Main app: `/`
- Admin (create employee logins here): `/admin/`

---

## Notes for IT — deploying on the internal server

This is a standard Django app. The high-level steps:

1. **Get the code** onto the server (clone this repo or copy the folder).
2. **Create a virtual environment** and `pip install -r requirements.txt`.
3. **Set environment variables** (do *not* use the development defaults in
   production):
   - `DJANGO_SECRET_KEY` — a long random string.
   - `DJANGO_DEBUG=0`
   - `DJANGO_ALLOWED_HOSTS` — the server's hostname/IP (comma-separated).
4. **Initialize the database:** `python manage.py migrate`
5. **Collect static files:** `python manage.py collectstatic`
6. **Create the first admin:** `python manage.py createsuperuser`
7. **Serve it** behind a production WSGI server (e.g. gunicorn or uWSGI) with a
   reverse proxy (nginx/IIS), reachable only on the internal network.

### Database & backups
- Default storage is `db.sqlite3` in the project folder — a single file. Your
  normal server backup routine can simply include this file.
- For heavier multi-user load, switch `DATABASES` in `config/settings.py` to
  PostgreSQL; no application code changes are required.

### Daily export / "multiple sources of truth"
Users can download a CSV at any time (**Export All**). If you want an automatic
nightly copy, schedule a job on the server (cron / Task Scheduler) — this stays
fully internal (the server writing a file to itself); it is not an external
call.

### Access control
- Logins are created by an administrator in `/admin/`.
- Passwords are stored hashed (Django default).
- "Staff" users can reach the admin/back-office; regular users get the main app
  only. Finer-grained roles can be added in a later phase.

---

## Project layout

```
loanportfolio/
├── config/            # Django project settings & root URLs
├── portfolio/         # The application
│   ├── models.py      # Borrower, Loan, Guarantor, FinancialStatement, TrackedItem
│   ├── views.py       # All screens; CSV import/export
│   ├── forms.py
│   ├── urls.py
│   ├── admin.py       # Back-office + user management
│   ├── utils.py       # add_months() helper (no third-party deps)
│   ├── tests.py
│   └── management/commands/seed_data.py   # sample database generator
├── templates/         # Server-rendered HTML (no external assets)
├── static/css/        # Self-contained styling
└── requirements.txt
```

## Tests

```bash
python manage.py test
```
