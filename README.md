# Возражаю: backend

Django + DRF + PostgreSQL + Redis. Editorial workflow for act analyses, public read API, anonymous join counter, ОРВ rating registry, static export for the public site.

```bash
cp .env.example .env     # set real secrets
make up                  # docker compose up --build
make migrate && make roles
make superuser
```
Without Docker: `python -m unittest apps.content.tests.test_workflow -v` runs the workflow rules (no dependencies).
With dependencies installed: `pytest`.

API (all public, anonymous, JSON): `GET /api/v1/acts/`, `GET /api/v1/acts/<slug>/`, `POST /api/v1/acts/<slug>/join/`,
`GET /api/v1/registry/rating/`. Admin: `/admin/`. Static export: `python manage.py export_static` → `EXPORT_DIR`.
The export contains published acts only, removes stale exported act JSON, and writes the real registry rating (including
registered agencies with zero conclusions, marked as having little data).

See `AGENTS.md` for rules and the task list, `docs/` for decisions.

## Editorial admin

The admin panel is served by Django at `/admin/`. PostgreSQL stores acts, arguments, workflow state, and the append-only
transition history. The letter template text in an `Argument` is editorial content; a citizen's completed letter is
assembled in the browser and must never be submitted to this backend.

For a local Docker setup:

1. Copy `.env.example` to `.env` and set a unique `DJANGO_SECRET_KEY` and `POSTGRES_PASSWORD`.
2. Start the database and application: `docker compose up --build -d`.
3. Apply the database schema and create editorial role groups: `make migrate && make roles`.
4. Create the first administrator: `make superuser`. Enter the username, optional email, and a strong password when
   prompted; no default admin credentials are created.
5. Open `http://localhost:8000/admin/` and sign in. Use **Acts → Add act** to create a draft. The form is divided into
   content sections; add arguments in the inline **Arguments** section. Save the draft, then use the workflow actions
   to send it for review. A discussed act needs 3–7 arguments and a destination before it can reach the ready stage.

To grant a team member access, create a staff account in the Django admin and assign only the required editorial group
(`author`, `tone_editor`, `lawyer`, or `publisher`). Groups are created by `make roles`. Keep `admin` access restricted
to trusted administrators. Deploy the application and its PostgreSQL database only in the Russian Federation.
