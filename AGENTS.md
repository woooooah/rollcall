# AGENTS.md

Instructions for coding agents working on **RollCall**, a web app for scheduling educational
programmes, assigning lecturers and confirming delivered lessons. Roles: `ADMIN`, `COORDINATOR`, `LECTURER`.

Stack: React 19 + Vite + TailwindCSS (frontend), Django 5 + DRF on Python 3.12 (backend), PostgreSQL 16.

## Commands

Run everything from the repository root unless a `cd` is shown.

| Task                       | Command                                                                                                             |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| Run the whole app          | `docker compose up --build` (ports 5173, 8000, 5433; demo password `demo12345`)                                     |
| Start only the database    | `docker compose up -d db`                                                                                           |
| Frontend install           | `cd frontend && npm ci`                                                                                             |
| Frontend dev server        | `cd frontend && npm run dev`                                                                                        |
| Frontend lint              | `cd frontend && npm run lint`                                                                                       |
| Frontend tests             | `cd frontend && npm test`                                                                                           |
| Frontend build             | `cd frontend && npm run build`                                                                                      |
| Backend install            | `cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt`                              |
| Backend lint               | `cd backend && .venv/bin/ruff check .`                                                                              |
| Backend tests (needs `db`) | `cd backend && DB_NAME=rollcall DB_USER=rollcall DB_PASSWORD=rollcall DB_PORT=5433 .venv/bin/python manage.py test` |
| New migration              | `cd backend && <db env as above> .venv/bin/python manage.py makemigrations <app>` (ask first, see below)            |
| Demo data                  | `docker compose exec backend python manage.py seed_demo`                                                            |
| MCP server install         | `cd mcp-server && python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt`                           |
| MCP server lint / tests    | `cd mcp-server && .venv/bin/ruff check . && .venv/bin/python -m pytest`                                             |

CI (`.github/workflows/ci-cd.yml`) runs the same `lint`, `build` and `test` jobs on every PR to `main`.

## Project structure

```
backend/
  config/            Django settings and root URLs (/api/auth/ -> accounts, /api/ -> scheduling)
  accounts/          custom User model (email login, role), session auth views, role permissions
  scheduling/        Program, Lesson, LessonAssignment
    models.py          data model; LessonAssignment.Status: ASSIGNED/REPORTED/CONFIRMED/REJECTED
    services.py        business rules (overlap checks, attendance, review); raise Conflict (409) / ValidationError
    views.py           thin DRF ViewSets/APIViews that call services.py
    permissions.py     object-level access (CanAccessScheduleObject)
    serializers.py, urls.py, tests.py, management/commands/seed_demo.py
frontend/src/
  api/client.js      the only place that calls fetch; api(path, {method, body}), errorMessage(err)
  auth/              AuthContext, useAuth, ProtectedRoute, HOME_BY_ROLE
  pages/             one file per route (registered in App.jsx)
  components/        reusable UI (Modal, StatusBadge, forms)
  lib/               pure helpers (calendar.js) with *.test.js next to them
mcp-server/          MCP server for using the app (rollcall_mcp/server.py tools + resources, client.py API client)
docs/                project documentation in Slovene (see below)
.claude/             agent settings, hooks and skills
```

## Documentation: when to read what

| Read this                                                 | When                                                                                  |
| --------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| `docs/05-uporabniske-zgodbe.md`                           | before implementing or changing any feature (user stories US-xx, acceptance criteria) |
| `docs/03-podatkovni-model.md`                             | before touching models or writing a migration                                         |
| `docs/04-arhitektura-in-tehnoloski-sklad.md`, `docs/adr/` | before changing architecture, auth, dependencies or infrastructure                    |
| `docs/06-wireframes.md`, `docs/wireframes/`               | before building or changing a page                                                    |
| `docs/07-pregled-projekta.md`                             | to see what is implemented and what is still missing                                  |
| `docs/specs/NNN-<name>/`                                  | the spec, plan and tasks of the feature you are working on                            |

Note: `docs/04` still mentions JWT; the code and ADR-0004 use session auth with an HttpOnly cookie. Trust the ADR.

## Coding conventions

General

- Code, identifiers, UI strings, API messages and commit messages are in **English**. Documentation in `docs/` is in **Slovene**.
- Keep changes small and focused on the task. Do not reformat unrelated code.

Backend (Python)

- Ruff with line length 120 and rules E, W, F, I (`backend/pyproject.toml`). Imports are sorted by Ruff.
- Business rules live in `services.py`, not in views or serializers. Views only check permissions, parse input and call services.
- Permissions: use the role classes in `accounts/permissions.py` (`IsCoordinator`, `IsAdminOrCoordinator`, `IsLecturer`, ...)
  plus object checks in `scheduling/permissions.py`. Every endpoint must have explicit permissions.
- Errors: `ValidationError({"field": "message"})` for bad input (400), `services.Conflict` for state conflicts (409),
  `PermissionDenied` for ownership (403). Messages are short English sentences ending with a period.
- Naming: snake_case functions, PascalCase classes, `<Model>Serializer`, `<Model>ViewSet`, URL paths in plural kebab/lowercase with trailing slash (`/api/lessons/`).
- Querysets: use `select_related`/`prefetch_related`; coordinators see only their own programs.

Frontend (JavaScript/JSX)

- ESLint config in `frontend/eslint.config.js` (recommended + react-hooks + react-refresh). No TypeScript.
- Function components and hooks only. Components and pages in PascalCase `.jsx` files; helpers in camelCase `.js` files.
- Always call the backend through `api()` from `src/api/client.js` and show errors with `errorMessage(err)`.
- Styling with Tailwind utility classes and the shared classes in `src/index.css` (`card`, `input`, `label`, `btn`, `btn-primary`, `btn-danger`).
- New routes go in `App.jsx`, wrapped with `only([...roles], <Page />)`.

Tests

- Backend: Django `TestCase` in `<app>/tests.py`, use `rest_framework.test.APIClient` for API tests, test names `test_<behaviour>`.
- Frontend: Vitest, `<file>.test.js` next to the tested file, `describe`/`it` with plain-English sentences.
- Every new endpoint or business rule needs at least one test for the happy path and one for a forbidden/invalid case.
- Use the `write-tests` skill for details.

## Before you finish a change

1. Run the lint and tests for every part you touched (frontend and/or backend commands above).
2. If backend tests cannot run because the database is down, start it with `docker compose up -d db` and retry.
3. Fix all lint errors and failing tests. Do not disable rules, skip tests or delete assertions to make them pass.
4. Report which commands you ran and their result.

A PostToolUse hook (`.claude/hooks/lint-changed-file.sh`) runs ESLint / Ruff on every file you edit; read its output and fix the reported problems right away.
The hook runs with `--fix`, which deletes unused imports: add an import in the same edit as the code that uses it.

## Do not change without explicit user confirmation

- `backend/*/migrations/` (existing migrations must never be edited; creating a new one needs approval)
- `.github/workflows/` (CI/CD pipeline must stay green)
- `docker-compose.yaml`, `backend/Dockerfile*`, `frontend/Dockerfile`, `backend/config/settings.py`
- `.env` files, secrets, `.mcp.json`, `.claude/settings.json`, `.claude/hooks/`
- dependency files: `package.json`, `package-lock.json`, `requirements*.txt`
- accepted ADRs in `docs/adr/` (write a new ADR that supersedes the old one instead)
- `docs/05-uporabniske-zgodbe.md` and `docs/wireframes/` (requirements, not progress tracking)

## Safety rules (enforced in `.claude/settings.json` and `.claude/hooks/guard-bash.sh`)

- Reading or editing `.env*` files, `*.pem`, `*.key` and SSH keys is denied.
- Denied commands: `rm -rf`, `git push --force` / `-f`, `git reset --hard`, `git clean -f`, `sudo`, `curl | sh`, dropping the database.
- Asked before running: `git push`, `git commit`, `docker compose down -v`, `npm install <pkg>`, `pip install <pkg>`.
- Never commit directly to `main`. Work on a feature branch and open a pull request.
- Never put tokens or passwords in files. MCP servers read them from environment variables.

## Skills (`.claude/skills/`)

| Skill              | Use when                                                                  |
| ------------------ | ------------------------------------------------------------------------- |
| `feature-spec`     | starting a new feature: write spec.md, plan.md, tasks.md in `docs/specs/` |
| `add-api-endpoint` | adding or changing a backend REST endpoint                                |
| `write-tests`      | writing backend or frontend tests                                         |
| `write-adr`        | recording an architecture decision                                        |

## MCP servers (`.mcp.json`)

- `github`: issues, pull requests and CI status of `woooooah/rollcall`. Needs `GITHUB_PERSONAL_ACCESS_TOKEN` in the environment.
- `playwright`: drive the running app in a browser (http://localhost:5173) to check UI changes end to end.
- `rollcall`: our own server in `mcp-server/`. Lists programmes and lessons and creates lessons in the running app
  as the agent's coordinator account. Needs `ROLLCALL_EMAIL` / `ROLLCALL_PASSWORD` (see `mcp-server/README.md`).
