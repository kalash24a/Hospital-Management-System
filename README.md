# MediCare — Hospital Management System

A small hospital management system with **two interfaces that share one
database**: a styled Flask web dashboard and a menu-driven console program.
It tracks patients, doctors, appointments, billing and staff.

Built with Python + Flask + SQLite. No database server to install — the data
lives in a single `hospital.db` file created automatically on first run.

---

## Features

- **Authentication** — login / signup with hashed passwords (Werkzeug). A
  default `admin` account is seeded on first run.
- **Dashboard** — live counts for patients, doctors, appointments and revenue,
  plus recent activity.
- **Patients** — add, edit, delete, search by name or ID, assign a doctor,
  track status (Admitted / Outpatient / Discharged).
- **Doctors** — full CRUD with specialization, fees and salary.
- **Appointments** — book against a patient + doctor, set status
  (Scheduled / Completed / Cancelled).
- **Billing** — create bills, mark them paid, track outstanding revenue.
- **Staff** — manage nurses and support workers (consolidated into one table).
- **Console app** — the same operations from the terminal, on the same data.

---

## Tech stack

| Layer     | Choice                                             |
|-----------|----------------------------------------------------|
| Language  | Python 3.9+                                         |
| Web       | Flask (Jinja2 templates)                            |
| Database  | SQLite via the built-in `sqlite3` module           |
| Security  | Werkzeug password hashing, parameterised SQL       |
| Server    | gunicorn (production / Render)                      |

All SQL uses parameterised queries, so the app is not vulnerable to SQL
injection. Passwords are never stored in plain text.

---

## Project structure

```
hospital-website/
├── app.py            # Flask web app (routes + dashboard)
├── console.py        # Terminal menu program
├── db.py             # Shared SQLite data layer (used by both)
├── seed_demo.py      # Optional sample data
├── test_app.py       # 46-check test suite (data layer + every route)
├── schema.sql        # Reference copy of the database schema
├── requirements.txt
├── Procfile          # Process definition for deployment
├── render.yaml       # One-click Render blueprint
├── templates/        # Jinja2 HTML templates
└── static/style.css
```

---

## Run locally

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
python app.py
```

Open <http://127.0.0.1:5000> and log in.

**Default login:** `admin` / `admin123`

Run the console version with `python console.py` (same login, same database).
Run `python seed_demo.py` once to fill the database with sample records.

---

## Deploy (Render — free tier)

GitHub Pages **cannot** host this app (Pages serves static files only and
can't run Python). Use a host that runs Flask. The repo includes a
`render.yaml` blueprint:

1. Push the repo to GitHub (see below).
2. Go to <https://dashboard.render.com> → **New +** → **Blueprint**.
3. Connect this repository. Render reads `render.yaml` and configures
   everything (build, gunicorn start command, secret key, demo seed).
4. Click **Apply**. After the build you get a live URL.

The same blueprint works on any host that reads a `Procfile`. Note: the free
tier uses an ephemeral disk, so `hospital.db` resets on redeploy — fine for a
demo. For persistent data, attach a Render Disk or switch the database to
managed PostgreSQL.

Environment variables (set automatically by `render.yaml`):

| Variable          | Purpose                                   |
|-------------------|-------------------------------------------|
| `HMS_SECRET_KEY`  | Stable Flask session key                  |
| `HMS_SEED_DEMO`   | `1` = load sample data on first boot      |

---

## Push to GitHub

From the project folder, in your own terminal (where you're signed in to Git):

```bash
git init
git add .
git commit -m "Hospital Management System"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

`.venv/` and `hospital.db` are git-ignored, so they won't be uploaded.

---

## Tests

```bash
python test_app.py
```

Runs 46 checks across the data layer (CRUD, foreign-key cascades, password
hashing, dashboard stats) and every web route. All should pass.
