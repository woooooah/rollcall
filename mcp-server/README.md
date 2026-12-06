# RollCall MCP server

An [MCP](https://modelcontextprotocol.io) server that lets a coding agent use RollCall through the existing
backend REST API. It is built with the official Python SDK ([`mcp`](https://pypi.org/project/mcp/) 2.x) and
runs locally over stdio.

```
Claude Code ──stdio──> mcp-server/main.py ──HTTP (session + CSRF)──> Django backend /api
```

## Credentials

The server logs in through `POST /api/auth/login/` with its **own coordinator account**, not with a person's
account. It only sees that account's programmes. The credentials come only from environment variables and
are never written to the repository:

| Variable            | Required | Default                     |
| ------------------- | -------- | --------------------------- |
| `ROLLCALL_EMAIL`    | yes      | –                           |
| `ROLLCALL_PASSWORD` | yes      | –                           |
| `ROLLCALL_API_URL`  | no       | `http://localhost:8000/api` |

## Setup

1. Start the app from the repository root: `docker compose up --build`.
2. Create the agent account: open http://localhost:8000/admin/ as `admin@rollcall.test`, add a user
   (e-mail e.g. `agent@rollcall.test`, name `RollCall Agent`, role `COORDINATOR`, your own password) and
   create a programme for it in the app or in the admin.
3. Set the credentials in your shell, e.g. in `~/.zshrc`:
   ```zsh
   export ROLLCALL_EMAIL=agent@rollcall.test
   export ROLLCALL_PASSWORD='<password>'
   ```
4. Install the server:
   ```zsh
   cd mcp-server && python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
   ```
5. Start Claude Code in the repository root from a shell that has the variables, approve the `rollcall`
   server from `.mcp.json` and check it with `/mcp`.

The server is started with `mcp-server/main.py` and is not installed as a package: on macOS, Python 3.13+
skips hidden `.pth` files, which breaks editable installs in iCloud Drive.

## Tools

Every tool has a description and a JSON schema for its arguments (types, ids > 0, title length, ISO 8601
times). `create_lesson` also checks that the end is after the start before calling the backend.
Backend errors are returned to the agent with the HTTP status and message.

| Tool            | Type  | Arguments                                       | Backend call             |
| --------------- | ----- | ----------------------------------------------- | ------------------------ |
| `list_programs` | read  | –                                               | `GET /programs/`         |
| `list_lessons`  | read  | `program_id`                                    | `GET /lessons/?program=` |
| `create_lesson` | write | `program_id`, `title`, `starts_at`, `ends_at`   | `POST /lessons/`         |

## Resources

| URI                         | Content                                                  |
| --------------------------- | -------------------------------------------------------- |
| `rollcall://business-rules` | rules the backend enforces and what its error codes mean |

## Example use with an agent

Prompt in Claude Code:

> Using the rollcall MCP server, first read the rollcall://business-rules resource. Then find my programmes and
> add a lesson "Variables and types" to the programme "MCP smoke test" next Tuesday from 10:00 to 12:00.
> Finally list all lessons of that programme.

What the agent did in a real run (December 2026):

1. Read `rollcall://business-rules`.
2. `list_programs()` → `[{"id": 3, "title": "MCP smoke test", ...}]`
3. `create_lesson(program_id=3, title="Variables and types", starts_at="2026-12-08T10:00:00+01:00", ends_at="2026-12-08T12:00:00+01:00")`
   → `{"id": 21, "title": "Variables and types", ...}`
4. `list_lessons(program_id=3)` →

   | id | Title               | Start            | End   |
   | -- | ------------------- | ---------------- | ----- |
   | 21 | Variables and types | 8 Dec 2026 10:00 | 12:00 |
   | 19 | Smoke lesson        | 12 Jan 2027 10:00 | 12:00 |
   | 20 | Overlapping lesson  | 12 Jan 2027 11:00 | 13:00 |

The lesson was created in the app at the requested local time (stored as 09:00–11:00 UTC).

## Development

```zsh
cd mcp-server
.venv/bin/ruff check .
.venv/bin/python -m pytest      # fake backend, no running app needed
```
