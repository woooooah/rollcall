---
name: add-api-endpoint
description: Step-by-step recipe for adding or changing a REST endpoint in the RollCall Django/DRF backend (service function, permissions, serializer, view or @action, URL, tests, frontend api() call). Use whenever a task needs a new /api/... route, a new action on an existing ViewSet, or changes to request/response shape or permissions of an endpoint.
---

# Add an API endpoint

Follow the existing layering: **service (rules) -> serializer (shape) -> view (permissions + wiring) -> url -> tests**.
Look at `backend/scheduling/` as the reference implementation.

## 1. Decide the shape

Write down before coding (or take it from `plan.md`):
- method + path (plural nouns, trailing slash: `/api/lessons/<id>/export/`),
- who may call it (role) and which objects they may touch (ownership),
- request body, response body, status codes (200/201/204, 400, 401, 403, 404, 409).

Prefer an `@action(detail=True, methods=[...])` on an existing ViewSet when the endpoint acts on one existing object
(see `LessonViewSet.assignments`). Use a separate `APIView`/`ListAPIView` only for things that are not a resource of a ViewSet.

## 2. Business rules in `services.py`

- Put every rule (state transitions, overlap checks, time checks) in a function in `<app>/services.py`.
- Raise `ValidationError({"field": "Message."})` for invalid input, `Conflict("Message.")` (409) for invalid state.
- Wrap multi-step writes in `@transaction.atomic`.
- The service takes model instances, not `request`.

## 3. Serializer

- `<Model>Serializer` in `<app>/serializers.py`, explicit `fields` list, `read_only_fields` for server-set fields.
- Never expose password hashes or other users' private data. Reuse `accounts.serializers.UserSerializer` for user info.

## 4. View and permissions

- Always set permissions explicitly. Role check: classes from `accounts/permissions.py`
  (`IsAdmin`, `IsCoordinator`, `IsLecturer`, `IsAdminOrCoordinator`). Object check: `CanAccessScheduleObject` or
  a filtered queryset (`get_queryset` returns only what the user may see -> others get 404).
- In ViewSets use `get_permissions()` per `self.action`, as in `ProgramViewSet`.
- Use `select_related` / `prefetch_related` for related data used by the serializer.
- Keep the view thin: parse input, `get_object()`, call the service, return `Response(serializer.data, status=...)`.

## 5. URL

- ViewSet: `router.register("<plural>", views.<Model>ViewSet, basename="<singular>")` in `<app>/urls.py`.
- APIView: `path("<plural>/", views.<Name>View.as_view())` before `*router.urls`.
- New app routes are included in `config/urls.py` (ask before editing `config/settings.py` to add an app).

## 6. Tests (required)

In `<app>/tests.py`, using `APIClient` and `force_authenticate` (see the `write-tests` skill):
- happy path (status + key fields of the body),
- unauthenticated -> 401 (`SessionAuthentication401`), wrong role -> 403, other user's object -> 403/404,
- each validation/conflict rule -> 400/409.
- endpoints that return something other than JSON (files, `text/calendar`, CSV): the default renderer is only
  `JSONRenderer`, so DRF content negotiation may answer 406. Add a test that sends exactly the `Accept` header the
  frontend sends (`self.client.get(url, HTTP_ACCEPT="...")`) and asserts the status and `Content-Type`.
  Do not assume the behaviour from reading DRF code; prove it with the test.

## 7. Frontend call (if the UI uses it)

- Call through `api("/path/", { method, body })` from `frontend/src/api/client.js`; never use `fetch` directly.
- Show errors with `errorMessage(err)`.

## 8. Finish

```bash
cd backend && .venv/bin/ruff check .
cd backend && DB_NAME=rollcall DB_USER=rollcall DB_PASSWORD=rollcall DB_PORT=5433 .venv/bin/python manage.py test
cd frontend && npm run lint && npm test     # if frontend changed
```

If the endpoint needs a model change, stop and ask the user before running `makemigrations`.
