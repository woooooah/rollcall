"""HTTP client for the RollCall backend API.

Logs in through the existing session login (/api/auth/login/) with the agent's own account,
keeps the session cookie and sends the CSRF token with every request.
"""

import os
from dataclasses import dataclass
from typing import Any

import httpx2
from mcp.server.mcpserver.exceptions import ToolError


@dataclass(frozen=True)
class Settings:
    api_url: str
    email: str
    password: str

    @classmethod
    def from_env(cls) -> "Settings":
        email = os.environ.get("ROLLCALL_EMAIL", "")
        password = os.environ.get("ROLLCALL_PASSWORD", "")
        if not email or not password:
            raise ToolError("Set ROLLCALL_EMAIL and ROLLCALL_PASSWORD in the environment (see mcp-server/README.md).")
        api_url = os.environ.get("ROLLCALL_API_URL", "http://localhost:8000/api").rstrip("/")
        return cls(api_url=api_url, email=email, password=password)


class RollCallClient:
    def __init__(self, settings: Settings, transport: httpx2.AsyncBaseTransport | None = None):
        self.settings = settings
        self._http = httpx2.AsyncClient(base_url=settings.api_url, transport=transport, timeout=30.0)
        self._logged_in = False

    async def get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        return await self._request("GET", path, params=params)

    async def post(self, path: str, body: dict[str, Any]) -> Any:
        return await self._request("POST", path, json=body)

    async def _login(self) -> None:
        await self._send("GET", "/auth/csrf/")
        credentials = {"email": self.settings.email, "password": self.settings.password}
        await self._send("POST", "/auth/login/", json=credentials)
        self._logged_in = True

    async def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        if not self._logged_in:
            await self._login()
        return (await self._send(method, path, **kwargs)).json()

    async def _send(self, method: str, path: str, **kwargs: Any) -> httpx2.Response:
        token = self._http.cookies.get("csrftoken")
        headers = {"X-CSRFToken": token} if token else {}
        try:
            response = await self._http.request(method, path, headers=headers, **kwargs)
        except httpx2.RequestError as exc:
            raise ToolError(
                f"Cannot reach the RollCall backend at {self.settings.api_url}. Is the app running?"
            ) from exc
        if response.status_code >= 400:
            raise ToolError(f"RollCall API error {response.status_code}: {response.text[:500]}")
        return response
