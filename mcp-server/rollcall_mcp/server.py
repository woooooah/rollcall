"""RollCall MCP server: lets a coding agent use the RollCall app through its REST API.

The server logs in as a separate agent account with the COORDINATOR role, so it only sees that
account's own programmes.
"""

from datetime import datetime
from pathlib import Path
from typing import Annotated, Any

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from .client import RollCallClient, Settings

mcp = MCPServer(
    name="rollcall",
    instructions=(
        "Tools for the RollCall scheduling app. You act as a coordinator account and only see its own "
        "programmes. Read rollcall://business-rules before creating data."
    ),
)

_client: RollCallClient | None = None


def get_client() -> RollCallClient:
    global _client
    if _client is None:
        _client = RollCallClient(Settings.from_env())
    return _client


def set_client(client: RollCallClient | None) -> None:
    """Replace the backend client (used by tests)."""
    global _client
    _client = client


@mcp.tool()
async def list_programs() -> list[dict[str, Any]]:
    """List the programmes of the agent account (id, title, description). Use the id with the other tools."""
    programs = await get_client().get("/programs/")
    return [{"id": p["id"], "title": p["title"], "description": p["description"]} for p in programs]


@mcp.tool()
async def list_lessons(
    program_id: Annotated[int, Field(gt=0, description="Programme id from list_programs.")],
) -> list[dict[str, Any]]:
    """List the lessons of one programme, ordered by start time."""
    lessons = await get_client().get("/lessons/", params={"program": program_id})
    return [{"id": x["id"], "title": x["title"], "starts_at": x["starts_at"], "ends_at": x["ends_at"]} for x in lessons]


@mcp.tool()
async def create_lesson(
    program_id: Annotated[int, Field(gt=0, description="Programme id from list_programs.")],
    title: Annotated[str, Field(min_length=1, max_length=255, description="Lesson title.")],
    starts_at: Annotated[datetime, Field(description="Start, ISO 8601, e.g. '2026-12-15T10:00:00+01:00'.")],
    ends_at: Annotated[datetime, Field(description="End, ISO 8601. Must be later than starts_at.")],
) -> dict[str, Any]:
    """Create a lesson in one of the agent's programmes. Returns the created lesson with its id."""
    if not title.strip():
        raise ToolError("title must not be blank.")
    if (starts_at.tzinfo is None) != (ends_at.tzinfo is None):
        raise ToolError("Give both times with an offset or both without one.")
    if ends_at <= starts_at:
        raise ToolError("ends_at must be later than starts_at.")
    lesson = await get_client().post(
        "/lessons/",
        {
            "program": program_id,
            "title": title.strip(),
            "starts_at": starts_at.isoformat(),
            "ends_at": ends_at.isoformat(),
        },
    )
    return {
        "id": lesson["id"],
        "title": lesson["title"],
        "starts_at": lesson["starts_at"],
        "ends_at": lesson["ends_at"],
    }


@mcp.resource(
    "rollcall://business-rules",
    name="business-rules",
    description="Rules the RollCall backend enforces and what its error codes mean.",
    mime_type="text/markdown",
)
def business_rules() -> str:
    return (Path(__file__).parent / "resources" / "business-rules.md").read_text(encoding="utf-8")


def main() -> None:
    mcp.run("stdio")
