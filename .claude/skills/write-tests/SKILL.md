---
name: write-tests
description: Conventions for writing tests in RollCall – Django TestCase/APIClient tests for the backend and Vitest tests for the frontend. Use when adding or fixing tests, when a task says "with tests", when covering acceptance criteria from a spec, or when coverage must increase.
---

# Writing tests

Tests must prove behaviour from the acceptance criteria, not implementation details. One behaviour per test.

## Backend (Django + DRF)

Location: `backend/<app>/tests.py`. Runner: Django test runner on PostgreSQL (start it with `docker compose up -d db`).

Reuse the fixtures in `backend/scheduling/tests.py`:

- `SchedulingTestCase` creates `self.coordinator`, `self.lecturer`, `self.program`,
  helpers `self.lesson(title, starts_at, minutes=60)` and `self.assignment(starts_at)`.
- `at(day_offset, hour)` returns a local datetime relative to today – use it instead of fixed dates so tests do not age.

Patterns:

```python
class ExportApiTests(SchedulingTestCase):
    def setUp(self):
        super().setUp()
        self.client = APIClient()

    def test_lecturer_can_export_own_lesson(self):
        assignment = self.assignment(at(1, 9))
        self.client.force_authenticate(self.lecturer)
        response = self.client.get(f"/api/lessons/{assignment.lesson_id}/export/")
        self.assertEqual(response.status_code, 200)

    def test_other_lecturer_cannot_export(self):
        ...
        self.assertEqual(response.status_code, 403)
```

Rules:

- Class names `<Feature>Tests` (service rules) or `<Feature>ApiTests` (HTTP); method names `test_<who>_<can/cannot>_<what>`.
- Service-level tests call `services.<fn>` directly and assert `ValidationError` / `services.Conflict` with `assertRaises`.
- API tests use `APIClient` + `force_authenticate(user)`; assert status code first, then the important body fields.
- For every endpoint cover: happy path, unauthenticated (401), wrong role (403), someone else's object (403/404),
  each validation rule (400) and state conflict (409).
- Create users with `User.objects.create_user(email=..., password="x", full_name=..., role=Role.<ROLE>)`.
- Test data can use Slovene names (existing style); assertions on API messages use the English text.
- No network, no sleeping, no dependence on the current month boundary (use `at()`).
- Do not create modules only to have something to test. If a change has no frontend logic, verify the UI with Playwright MCP instead.

Run:

```bash
cd backend && DB_NAME=rollcall DB_USER=rollcall DB_PASSWORD=rollcall DB_PORT=5433 .venv/bin/python manage.py test
# single class: ... manage.py test scheduling.tests.ExportApiTests
```

## Frontend (Vitest)

Location: next to the file, `src/<dir>/<name>.test.js` (see `src/lib/calendar.test.js`, `src/api/client.test.js`).

- Prefer testing pure helpers in `src/lib/` and `src/api/`. Move logic out of components into `lib/` so it can be tested.
- `import { describe, expect, it } from "vitest";`, `describe("<function name>")`, `it("<does what> in plain English")`.
- Mock `fetch` with `vi.stubGlobal("fetch", vi.fn(...))` and restore with `vi.unstubAllGlobals()` in `afterEach`.
- Do not add new test libraries (e.g. Testing Library, jsdom) without asking – it changes `package.json`.

Run:

```bash
cd frontend && npm test            # or npm run test:coverage
```

## Before finishing

- All tests green locally, lint clean (`npm run lint`, `.venv/bin/ruff check .`).
- Never delete or weaken an existing assertion to make a test pass; if the behaviour changed on purpose, say so.
- In `tasks.md`, map each acceptance criterion to the test that covers it.
