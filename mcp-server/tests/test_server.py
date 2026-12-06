"""Tests for the RollCall MCP server against a fake backend (no running app needed)."""

import json

import httpx2
import pytest
from mcp.server.mcpserver.exceptions import ToolError

from rollcall_mcp import server
from rollcall_mcp.client import RollCallClient, Settings

SETTINGS = Settings(api_url="http://backend.test/api", email="agent@rollcall.test", password="secret")


class FakeBackend:
    """Minimal stand-in for the Django API: session login with CSRF, then canned responses."""

    def __init__(self):
        self.routes = {}
        self.requests: list[httpx2.Request] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        path = request.url.path.removeprefix("/api")
        if path == "/auth/csrf/":
            return httpx2.Response(200, json={}, headers={"set-cookie": "csrftoken=t1; Path=/"})
        if request.method == "POST" and request.headers.get("x-csrftoken") != "t1":
            return httpx2.Response(403, json={"detail": "CSRF Failed"})
        if path == "/auth/login/":
            return httpx2.Response(200, json={}, headers={"set-cookie": "sessionid=s1; Path=/"})
        status, body = self.routes.get((request.method, path), (404, {"detail": "Not found."}))
        return httpx2.Response(status, json=body)

    def calls(self, method: str, path: str) -> list[httpx2.Request]:
        return [r for r in self.requests if r.method == method and r.url.path == f"/api{path}"]


@pytest.fixture
def backend():
    fake = FakeBackend()
    server.set_client(RollCallClient(SETTINGS, transport=httpx2.MockTransport(fake)))
    yield fake
    server.set_client(None)


def result_of(call_result):
    content = call_result.structured_content
    return content.get("result", content)


async def test_tools_and_resource_are_registered():
    assert {t.name for t in await server.mcp.list_tools()} == {"list_programs", "list_lessons", "create_lesson"}
    assert {str(r.uri) for r in await server.mcp.list_resources()} == {"rollcall://business-rules"}


async def test_logs_in_with_agent_credentials_before_first_call(backend):
    backend.routes[("GET", "/programs/")] = (200, [{"id": 3, "title": "Python", "description": ""}])

    result = await server.mcp.call_tool("list_programs", {})

    assert result_of(result) == [{"id": 3, "title": "Python", "description": ""}]
    login = backend.calls("POST", "/auth/login/")[0]
    assert json.loads(login.content) == {"email": "agent@rollcall.test", "password": "secret"}


async def test_create_lesson_sends_lesson_to_backend(backend):
    lesson = {
        "id": 7,
        "title": "Intro",
        "starts_at": "2026-12-15T10:00:00+01:00",
        "ends_at": "2026-12-15T12:00:00+01:00",
    }
    backend.routes[("POST", "/lessons/")] = (201, lesson)

    result = await server.mcp.call_tool(
        "create_lesson",
        {"program_id": 3, "title": "Intro", "starts_at": lesson["starts_at"], "ends_at": lesson["ends_at"]},
    )

    assert result_of(result)["id"] == 7
    sent = json.loads(backend.calls("POST", "/lessons/")[0].content)
    assert sent == {"program": 3, "title": "Intro", "starts_at": lesson["starts_at"], "ends_at": lesson["ends_at"]}


@pytest.mark.parametrize(
    ("tool", "arguments"),
    [
        ("list_lessons", {"program_id": 0}),
        (
            "create_lesson",
            {"program_id": 3, "title": "", "starts_at": "2026-12-15T10:00", "ends_at": "2026-12-15T11:00"},
        ),
        ("create_lesson", {"program_id": 3, "title": "A", "starts_at": "tomorrow", "ends_at": "2026-12-15T11:00"}),
        (
            "create_lesson",
            {"program_id": 3, "title": "A", "starts_at": "2026-12-15T12:00", "ends_at": "2026-12-15T10:00"},
        ),
    ],
)
async def test_invalid_arguments_are_rejected_without_calling_backend(backend, tool, arguments):
    with pytest.raises(ToolError):
        await server.mcp.call_tool(tool, arguments)
    assert backend.requests == []


async def test_backend_error_is_returned_to_the_agent(backend):
    backend.routes[("GET", "/lessons/")] = (403, {"detail": "You do not have permission."})

    with pytest.raises(ToolError, match="403.*permission"):
        await server.mcp.call_tool("list_lessons", {"program_id": 99})


async def test_missing_credentials_give_a_clear_error(monkeypatch):
    monkeypatch.delenv("ROLLCALL_EMAIL", raising=False)
    monkeypatch.delenv("ROLLCALL_PASSWORD", raising=False)
    server.set_client(None)

    with pytest.raises(ToolError, match="ROLLCALL_EMAIL and ROLLCALL_PASSWORD"):
        await server.mcp.call_tool("list_programs", {})
