# AGENTS.md — «Возражаю», backend

Short brief for coding agents. Read it fully before changing anything. Reply to the maintainer in Russian; code, commits and ADRs in English.

## Project
«Возражаю» explains draft laws in plain language, gives people ready procedural arguments for an objection, and publicly records how agencies respond.
Path: Telegram post → act card → "Возражаю" → choose (anonymous join = counter only, NOT an official appeal) or letter (assembled in the BROWSER, the person signs and sends it themselves) → "after sending" page → public registry.

## Hard rules (never break without asking)
1. The text of a letter never reaches the server and is never stored. No citizen accounts.
2. All servers and databases in Russia (152-FZ art. 18 part 5). No foreign services at run time (no Google/Sentry SaaS/foreign CDN).
3. Minimum personal data. Email (optional reminders) only with a separate, versioned consent, double opt-in, automatic deletion. Feature is OFF by default.
4. We explain, we do not evaluate acts, we do not promise results, we are not a law firm.
5. Prefer ready open-source components; little custom code; security scanners in CI.
6. Never invent data. Empty state = 0 / empty list.
7. Do not write a scraper for third-party sites. Registry data comes from CSV import until the maintainer confirms the source.

## Layout
- `apps/content/workflow.py`: framework-free editorial rules (stages, roles, 8-point checklist, gating). **Tested with stdlib only**: `python -m unittest apps.content.tests.test_workflow`. Change rules here first, tests first.
- `apps/content/`: Act, Argument, AuditLog (append-only), services.transition, admin actions, public read API, join counter throttle, `export_static`.
- `apps/engagement/`: JoinCounter (aggregate only), Reminder + ConsentRecord (models only; endpoint not built).
- `apps/registry/`: Agency, OrvConclusion, rating service + API, `import_orv` CSV command.
- `docs/`: ADRs, data map.

## Status
Done and unit-tested: workflow rules. Written but NEVER RUN (no Django where it was written): everything else. First job: install, migrate, run `pytest`, fix what breaks.

## Next tasks (small steps, tests first)
1. Make `pytest` green; add migrations (`makemigrations`), `seed_roles`, create superuser flow.
2. Admin 2FA (TOTP) and login rate limiting.
3. Reminders endpoints (create, confirm, unsubscribe, delete) behind a feature flag; encrypt `email` at app level (ADR-003).
4. Add `stage_step` (0-5) to Act and the serializer (frontend timeline).
5. Security headers/CSP for admin, OpenAPI schema, structured logs without PII, encrypted backups + restore script.

## Open questions (ask, do not guess)
Russian cloud and email provider; where ОРВ data may be taken from automatically; whether even a salted network-address hash counts as personal data (ADR-002); retention periods; legal entity acting as operator; SSO vs local accounts for the team.

## Working style
Small commits, one concern each. Show a short plan before big changes. Never weaken a rule above to make a test pass.
